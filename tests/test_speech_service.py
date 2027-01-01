import io
import math
import os
import wave
from types import SimpleNamespace

import pytest
from fastapi.testclient import TestClient

from backend.app.main import app, get_speech_service, get_store
from backend.app.services import intent_classifier
from backend.app.services import speech_service as ss
from backend.app.sessions import SessionStore


def _make_wav_bytes(duration_s: float = 0.5, sample_rate: int = 16000) -> bytes:
    """Crée un WAV PCM 16-bit mono minimal valide pour les tests."""
    buf = io.BytesIO()
    n_frames = int(duration_s * sample_rate)
    with wave.open(buf, "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(sample_rate)
        wf.writeframes(b"\x00\x00" * n_frames)
    return buf.getvalue()


class FakeWhisperModel:
    def __init__(self, segments, language="fr", duration=1.5):
        self.segments = segments
        self.language = language
        self.duration = duration
        self.last_call = None

    def transcribe(self, audio_input, **kwargs):
        # Si c'est un chemin de fichier, il doit exister pendant l'appel (et être supprimé après).
        if isinstance(audio_input, (str, os.PathLike)):
            assert os.path.exists(audio_input)
        self.last_call = {"audio_input": audio_input, "kwargs": kwargs}
        info = SimpleNamespace(language=self.language, duration=self.duration)
        return iter(self.segments), info


class FakePiperVoiceV13:
    def synthesize_wav(self, text, wf):
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(22050)
        wf.writeframes(b"\x00\x00" * 1000)


class FakePiperVoiceV12:
    def synthesize(self, text, wf):
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(22050)
        wf.writeframes(b"\x00\x00" * 500)


# ---------- Validation audio ----------

def test_validate_audio_extension_et_mime():
    wav = _make_wav_bytes()
    assert ss.validate_audio_upload(wav, filename="msg.WAV", content_type="audio/wav") == ".wav"
    assert ss.validate_audio_upload(wav, filename=None, content_type="audio/webm;codecs=opus") == ".webm"
    assert ss.validate_audio_upload(wav, filename=None, content_type="video/webm") == ".webm"


def test_validate_audio_refuse_vide_et_trop_grand():
    with pytest.raises(ss.InvalidAudioError):
        ss.validate_audio_upload(b"", filename="a.wav")
    with pytest.raises(ss.AudioTooLargeError):
        ss.validate_audio_upload(b"x" * (ss.MAX_AUDIO_BYTES + 1), filename="a.wav")


def test_validate_audio_refuse_format_inconnu():
    wav = _make_wav_bytes()
    with pytest.raises(ss.UnsupportedAudioFormatError):
        ss.validate_audio_upload(wav, filename="script.exe")
    with pytest.raises(ss.UnsupportedAudioFormatError):
        ss.validate_audio_upload(wav, filename=None, content_type="text/plain")


# ---------- Normalisation des réponses courtes (FR / AR / Darija) ----------

@pytest.mark.parametrize("texte,attendu", [
    ("oui", "oui"),
    ("Oui, elle respire.", "oui"),
    ("non", "non"),
    ("Non, pas ok", "non"),
    ("ok c'est fait", "ok"),
    ("c'est fait", "ok"),
    ("D'accord", "ok"),
    ("il n'y a pas", "non"),
    ("نعم", "oui"),
    ("أه", "oui"),
    ("لا", "non"),
    ("لا ماشي", "non"),
    ("واخا", "ok"),
    ("صافي", "ok"),
    ("iyeh", "oui"),
    ("wakha", "ok"),
    ("lala", "non"),
    ("il parle bizarrement", "incertain"),
    ("", "incertain"),
])
def test_parse_spoken_answer(texte, attendu):
    assert ss.parse_spoken_answer(texte) == attendu


# ---------- Nettoyage des segments Whisper ----------

def test_clean_segments_filtre_le_bruit():
    segs = [
        SimpleNamespace(text="sous-titres par ...", no_speech_prob=0.92, avg_logprob=-1.8),
        SimpleNamespace(text="Il ne respire plus", no_speech_prob=0.05, avg_logprob=-0.2),
    ]
    texte, conf = ss._clean_segments(segs)
    assert texte == "Il ne respire plus"
    assert conf == round(math.exp(-0.2), 3)


# ---------- SpeechService ----------

def test_transcribe_wav_en_memoire_sans_pyav_ni_fichier_temp():
    import numpy as np

    fake = FakeWhisperModel(
        [SimpleNamespace(text="Oui", no_speech_prob=0.02, avg_logprob=-0.1)],
        language="fr",
        duration=1.2,
    )
    service = ss.SpeechService(whisper_model=fake)
    res = service.transcribe(_make_wav_bytes(), filename="rep.wav", language="fr")

    assert res.text == "Oui"
    assert res.language == "fr"
    assert res.no_speech is False
    assert res.parsed_answer == "oui"
    assert res.duration == 1.2
    assert fake.last_call["kwargs"]["vad_filter"] is True
    assert "min_silence_duration_ms" in fake.last_call["kwargs"]["vad_parameters"]
    # WAV décodé directement en numpy float32 (contourne PyAV et n'écrit rien sur disque)
    audio_in = fake.last_call["audio_input"]
    assert isinstance(audio_in, np.ndarray)
    assert audio_in.dtype == np.float32


def test_transcribe_non_wav_supprime_fichier_temp():
    fake = FakeWhisperModel(
        [SimpleNamespace(text="ok", no_speech_prob=0.02, avg_logprob=-0.1)],
        language="fr",
        duration=1.0,
    )
    service = ss.SpeechService(whisper_model=fake)
    service.transcribe(b"\x00" * 200, filename="msg.webm", content_type="audio/webm")
    path = fake.last_call["audio_input"]
    assert isinstance(path, str)
    assert not os.path.exists(path)


def test_transcribe_silence_donne_no_speech():
    fake = FakeWhisperModel([], language="fr", duration=0.5)
    service = ss.SpeechService(whisper_model=fake)
    res = service.transcribe(_make_wav_bytes(), filename="silence.wav")

    assert res.text == ""
    assert res.no_speech is True
    assert res.parsed_answer is None


def test_transcribe_darija_utilise_hint_arabe():
    fake = FakeWhisperModel(
        [SimpleNamespace(text="واخا", no_speech_prob=0.01, avg_logprob=-0.15)],
        language="ar",
    )
    service = ss.SpeechService(whisper_model=fake)
    res = service.transcribe(_make_wav_bytes(), filename="darija.wav", language="darija")

    assert fake.last_call["kwargs"]["language"] == "ar"
    assert res.parsed_answer == "ok"


def test_tts_piper_v13_et_v12():
    s13 = ss.SpeechService(piper_voices={"fr": FakePiperVoiceV13()})
    wav13 = s13.synthesize("Vérifiez que la zone est sûre.", language="fr")
    assert wav13[:4] == b"RIFF"

    s12 = ss.SpeechService(piper_voices={"ar": FakePiperVoiceV12()})
    wav12 = s12.synthesize("تحقق من سلامة المكان", language="ar")
    assert wav12[:4] == b"RIFF"


def test_tts_choisit_la_voix_selon_le_texte():
    class TaggedVoice:
        def __init__(self, rate):
            self.rate = rate

        def synthesize_wav(self, text, wf):
            wf.setnchannels(1)
            wf.setsampwidth(2)
            wf.setframerate(self.rate)
            wf.writeframes(b"\x00\x00" * 100)

    def wav_rate(data):
        with wave.open(io.BytesIO(data), "rb") as wf:
            return wf.getframerate()

    service = ss.SpeechService(piper_voices={"fr": TaggedVoice(16000), "ar": TaggedVoice(22050)})
    # Texte français demandé en darija -> lit avec la voix française (16000 Hz)
    assert wav_rate(service.synthesize("Appelez le 141 dès maintenant.", language="darija")) == 16000
    # Texte arabe demandé en français -> lit avec la voix arabe (22050 Hz)
    assert wav_rate(service.synthesize("تحقق من سلامة المكان", language="fr")) == 22050


def test_tts_indisponible_sans_modele(tmp_path):
    service = ss.SpeechService(
        tts_engine="piper",
        piper_models={"fr": str(tmp_path / "absent.onnx"), "ar": str(tmp_path / "absent_ar.onnx")},
    )
    with pytest.raises(ss.TTSUnavailableError):
        service.synthesize("Bonjour", language="fr")


# ---------- Routes FastAPI /api/voice/* ----------

@pytest.fixture
def voice_client(retriever, clock):
    fake_whisper = FakeWhisperModel(
        [SimpleNamespace(text="ok c'est fait", no_speech_prob=0.02, avg_logprob=-0.1)],
        language="fr",
        duration=1.1,
    )
    service = ss.SpeechService(
        whisper_model=fake_whisper,
        piper_voices={"fr": FakePiperVoiceV13()},
        piper_models={"fr": "/models/piper/absent.onnx", "ar": "/models/piper/absent_ar.onnx"},
    )
    store = SessionStore(retriever=retriever, clock=clock)
    app.dependency_overrides[get_speech_service] = lambda: service
    app.dependency_overrides[get_store] = lambda: store
    yield TestClient(app), service, fake_whisper
    app.dependency_overrides.clear()


def test_api_voice_status(voice_client):
    client, _, _ = voice_client
    rep = client.get("/api/voice/status")
    assert rep.status_code == 200
    data = rep.json()
    assert data["stt"]["vad_filter"] is True
    assert data["stt"]["loaded"] is True
    assert data["tts"]["available"] is True


def test_api_voice_process_transcription_et_intention(voice_client, monkeypatch):
    client, _, _ = voice_client
    monkeypatch.setattr(
        intent_classifier,
        "classify",
        lambda msg: {"urgence": "arret_cardiaque", "langue": "fr"},
    )
    rep = client.post(
        "/api/voice/process",
        files={"audio": ("msg.wav", _make_wav_bytes(), "audio/wav")},
        data={"classify_intent": "true"},
    )
    assert rep.status_code == 200
    body = rep.json()
    assert body["text"] == "ok c'est fait"
    assert body["parsed_answer"] == "ok"
    assert body["intent"] == "arret_cardiaque"
    assert body["step"] is None


def test_api_voice_process_avance_la_session(voice_client):
    client, _, _ = voice_client
    session_id = client.post("/api/session/start", json={}).json()["session_id"]

    rep = client.post(
        "/api/voice/process",
        files={"audio": ("msg.wav", _make_wav_bytes(), "audio/wav")},
        data={"session_id": session_id, "advance_session": "true"},
    )
    assert rep.status_code == 200
    body = rep.json()
    assert body["step"] is not None
    assert body["step"]["step_kind"] == "question"
    assert "répond-elle" in body["step"]["step_text"].lower()


def test_api_voice_process_silence_n_avance_pas_la_session(voice_client):
    client, _, fake_whisper = voice_client
    fake_whisper.segments = []
    session = client.post("/api/session/start", json={}).json()

    rep = client.post(
        "/api/voice/process",
        files={"audio": ("silence.wav", _make_wav_bytes(), "audio/wav")},
        data={"session_id": session["session_id"], "advance_session": "true"},
    )
    assert rep.status_code == 200
    assert rep.json()["no_speech"] is True
    assert rep.json()["step"] is None


def test_api_voice_process_erreurs(voice_client):
    client, _, _ = voice_client

    r_empty = client.post(
        "/api/voice/process",
        files={"audio": ("vide.wav", b"", "audio/wav")},
    )
    assert r_empty.status_code == 400

    r_fmt = client.post(
        "/api/voice/process",
        files={"audio": ("note.txt", b"x" * 200, "text/plain")},
    )
    assert r_fmt.status_code == 415


def test_api_voice_intent_en_un_seul_appel(voice_client, monkeypatch):
    client, _, fake_whisper = voice_client
    fake_whisper.segments = [
        SimpleNamespace(text="mon pere ne respire plus", no_speech_prob=0.02, avg_logprob=-0.1)
    ]
    monkeypatch.setattr(
        intent_classifier,
        "classify",
        lambda msg: {"urgence": "arret_cardiaque", "langue": "fr"},
    )
    rep = client.post(
        "/api/voice/intent",
        files={"audio": ("urgence.wav", _make_wav_bytes(), "audio/wav")},
    )
    assert rep.status_code == 200
    body = rep.json()
    assert body["text"] == "mon pere ne respire plus"
    assert body["intent"] == "arret_cardiaque"
    assert body["urgence"] == "arret_cardiaque"
    assert body["language"] == "fr"
    assert body["no_speech"] is False


def test_api_voice_intent_silence_sans_appel_classifieur(voice_client, monkeypatch):
    client, _, fake_whisper = voice_client
    fake_whisper.segments = []

    def interdit(msg):
        raise AssertionError("classify ne doit pas être appelé sur un silence")

    monkeypatch.setattr(intent_classifier, "classify", interdit)
    rep = client.post(
        "/api/voice/intent",
        files={"audio": ("silence.wav", _make_wav_bytes(), "audio/wav")},
    )
    assert rep.status_code == 200
    body = rep.json()
    assert body["no_speech"] is True
    assert body["text"] == ""
    assert body["intent"] == "inconnu"
    assert body["urgence"] == "inconnu"


def test_api_voice_intent_context_reponse_sans_ollama(voice_client, monkeypatch):
    client, _, fake_whisper = voice_client
    fake_whisper.segments = [
        SimpleNamespace(text="ok c'est fait", no_speech_prob=0.02, avg_logprob=-0.1)
    ]

    def interdit(msg):
        raise AssertionError("Ollama ne doit pas être appelé quand context=reponse")

    monkeypatch.setattr(intent_classifier, "classify", interdit)
    rep = client.post(
        "/api/voice/intent",
        files={"audio": ("voix.webm", _make_wav_bytes(), "audio/webm")},
        data={"locale": "fr", "context": "reponse", "session_id": "abc"},
    )
    assert rep.status_code == 200
    body = rep.json()
    assert body["transcript"] == "ok c'est fait"
    assert body["text"] == "ok c'est fait"
    assert body["intent"] == "ok"
    assert body["urgence"] == "ok"
    assert body["confidence"] >= 0.7
    assert body["no_speech"] is False


def test_api_voice_intent_erreurs(voice_client):
    client, _, _ = voice_client
    r_empty = client.post("/api/voice/intent", files={"audio": ("vide.wav", b"", "audio/wav")})
    assert r_empty.status_code == 400
    r_fmt = client.post("/api/voice/intent", files={"audio": ("doc.txt", b"x" * 200, "text/plain")})
    assert r_fmt.status_code == 415


def test_api_voice_tts_ok_et_validation(voice_client):
    client, _, _ = voice_client

    r_ok = client.post("/api/voice/tts", json={"text": "Appelez le 141.", "language": "fr"})
    assert r_ok.status_code == 200
    assert r_ok.headers["content-type"] == "audio/wav"
    assert r_ok.content[:4] == b"RIFF"

    r_empty = client.post("/api/voice/tts", json={"text": "", "language": "fr"})
    assert r_empty.status_code == 422


def test_api_voice_tts_503_si_voix_absente(retriever, clock):
    service = ss.SpeechService(
        piper_models={"fr": "/models/piper/absent.onnx", "ar": "/models/piper/absent_ar.onnx"},
    )
    app.dependency_overrides[get_speech_service] = lambda: service
    app.dependency_overrides[get_store] = lambda: SessionStore(retriever=retriever, clock=clock)
    try:
        client = TestClient(app)
        rep = client.post("/api/voice/tts", json={"text": "Test", "language": "fr"})
        assert rep.status_code == 503
    finally:
        app.dependency_overrides.clear()
