"""J4 - Pipeline vocal local : Faster-Whisper + Silero VAD (STT) et Piper / MMS-TTS (TTS).

Tout s'exécute en local sans aucun appel cloud (conforme BNF05 / réseau Docker internal: true).
Les fichiers audio reçus ne sont jamais conservés sur disque après transcription.
"""
from __future__ import annotations

import io
import math
import os
import re
import sys
import tempfile
import threading
import wave
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Literal, Optional

from ..schemas import Answer

# Limite alignée sur client_max_body_size 10m de proxy/nginx.conf
MAX_AUDIO_BYTES = int(os.getenv("MAX_AUDIO_BYTES", str(10 * 1024 * 1024)))

ALLOWED_AUDIO_EXTENSIONS = {".wav", ".webm", ".ogg", ".opus", ".mp3", ".m4a", ".flac"}
ALLOWED_CONTENT_TYPES = {
    "audio/wav",
    "audio/x-wav",
    "audio/wave",
    "audio/webm",
    "audio/ogg",
    "audio/opus",
    "audio/mpeg",
    "audio/mp3",
    "audio/mp4",
    "audio/x-m4a",
    "audio/flac",
    "application/octet-stream",
    "video/webm",  # MediaRecorder sur certains navigateurs renvoie video/webm
}

# Vocabulaire d'urgence (FR / AR / Darija) pour guider Whisper sans inventer de texte.
DEFAULT_INITIAL_PROMPTS: dict[str, str] = {
    "fr": "Urgence médicale, premiers secours : oui, non, ok, il ne respire plus, inconscient, étouffement, hémorragie, brûlure.",
    "ar": "طوارئ طبية، إسعافات أولية: نعم، لا، واخا، ما كيتنفسش، فاقد الوعي، كيتخنق، نزيف، حرق.",
}

# Prompt court dédié aux réponses oui/non/ok (améliore précision et confiance sur 1 mot).
SHORT_ANSWER_PROMPTS: dict[str, str] = {
    "fr": "oui, non, ok, d'accord, c'est fait.",
    "ar": "نعم، لا، واخا، صافي، إيه.",
}

# Paramètres Silero VAD (activé dans Faster-Whisper via vad_filter=True)
DEFAULT_VAD_PARAMETERS = {
    "threshold": float(os.getenv("VAD_THRESHOLD", "0.5")),
    "min_speech_duration_ms": int(os.getenv("VAD_MIN_SPEECH_MS", "200")),
    "min_silence_duration_ms": int(os.getenv("VAD_MIN_SILENCE_MS", "500")),
    "speech_pad_ms": int(os.getenv("VAD_SPEECH_PAD_MS", "200")),
}


class SpeechError(Exception):
    """Erreur générique du pipeline vocal."""


class InvalidAudioError(SpeechError):
    """Audio vide ou illisible."""


class AudioTooLargeError(SpeechError):
    """Audio dépassant MAX_AUDIO_BYTES."""


class UnsupportedAudioFormatError(SpeechError):
    """Extension ou type MIME non supporté."""


class STTUnavailableError(SpeechError):
    """Moteur Faster-Whisper ou modèle introuvable."""


class TTSUnavailableError(SpeechError):
    """Moteur Piper/MMS-TTS ou fichier de voix introuvable."""


@dataclass(frozen=True)
class TranscriptionResult:
    text: str
    language: str
    duration: float
    confidence: Optional[float]
    no_speech: bool
    parsed_answer: Optional[Answer] = None


# ---------- Normalisation des réponses courtes parlées (FR / AR / Darija) ----------

_NON_PATTERNS = (
    # Français
    "non", "pas du tout", "impossible", "n y a pas", "il n y a pas", "aucun",
    # Arabe / Darija (arabe)
    "لا", "ماشي", "ما كاينش", "ماكاينش", "والو", "مستحيل", "لا لا", "ما بغيتش",
    # Darija (latin)
    "la", "lala", "la la", "machi", "ma kaynch", "makaynch", "walo", "walou",
)

_OUI_PATTERNS = (
    # Français
    "oui", "ouais", "si", "affirmatif", "exact", "tout a fait", "tout à fait",
    # Arabe / Darija (arabe)
    "نعم", "أجل", "أه", "اه", "إيه", "ايه", "آه", "أيوا", "ايوا",
    # Darija (latin)
    "iyeh", "iyeeh", "ah", "aah", "aywa", "na3am",
)

_OK_PATTERNS = (
    # Français
    "ok", "okay", "d accord", "daccord", "c est fait", "fait", "fini", "compris", "pret", "prêt",
    # Arabe / Darija (arabe)
    "واخا", "تمام", "صافي", "مزيان", "درتها", "ساليت", "حسنا",
    # Darija (latin)
    "wakha", "safi", "mzyan", "mezian", "derta", "salit", "tamam",
)


def _normalize_text(text: str) -> str:
    cleaned = text.lower().strip()
    cleaned = re.sub(r"[.,!?;:«»\"'()\[\]،؟!]+", " ", cleaned)
    return " ".join(cleaned.split())


def _contains_token_or_phrase(normalized: str, patterns: tuple[str, ...]) -> bool:
    padded = f" {normalized} "
    return any(f" {p} " in padded for p in patterns)


def parse_spoken_answer(text: str) -> Answer:
    """Convertit une transcription courte en réponse stricte du graphe LangGraph.

    Ordre : négation d'abord (« non », « لا », « ماشي ») pour éviter qu'un
    « non, pas ok » ne soit classé « ok » ; puis oui ; puis ok ; sinon « incertain ».
    """
    normalized = _normalize_text(text)
    if not normalized:
        return "incertain"
    if _contains_token_or_phrase(normalized, _NON_PATTERNS):
        return "non"
    if _contains_token_or_phrase(normalized, _OUI_PATTERNS):
        return "oui"
    if _contains_token_or_phrase(normalized, _OK_PATTERNS):
        return "ok"
    return "incertain"


# ---------- Validation des fichiers audio ----------

def validate_audio_upload(
    audio_bytes: bytes,
    filename: Optional[str] = None,
    content_type: Optional[str] = None,
) -> str:
    """Valide taille, contenu non vide et format. Renvoie l'extension normalisée (ex. '.wav')."""
    if len(audio_bytes) > MAX_AUDIO_BYTES:
        raise AudioTooLargeError(
            f"Fichier audio trop volumineux ({len(audio_bytes)} octets, max {MAX_AUDIO_BYTES})."
        )
    if not audio_bytes or len(audio_bytes) < 64:
        raise InvalidAudioError("Fichier audio vide ou trop court.")

    ext = Path(filename).suffix.lower() if filename else ""
    base_mime = (content_type or "").split(";", 1)[0].strip().lower()

    if ext and ext not in ALLOWED_AUDIO_EXTENSIONS:
        raise UnsupportedAudioFormatError(f"Extension audio non supportée : {ext}")

    if not ext:
        mime_to_ext = {
            "audio/wav": ".wav",
            "audio/x-wav": ".wav",
            "audio/wave": ".wav",
            "audio/webm": ".webm",
            "video/webm": ".webm",
            "audio/ogg": ".ogg",
            "audio/opus": ".opus",
            "audio/mpeg": ".mp3",
            "audio/mp3": ".mp3",
            "audio/mp4": ".m4a",
            "audio/x-m4a": ".m4a",
            "audio/flac": ".flac",
        }
        if base_mime in mime_to_ext:
            ext = mime_to_ext[base_mime]
        elif base_mime and base_mime not in ALLOWED_CONTENT_TYPES:
            raise UnsupportedAudioFormatError(f"Type MIME audio non supporté : {base_mime}")
        else:
            ext = ".webm"

    return ext


# ---------- Helpers segments Whisper ----------

def _clean_segments(segments: Any) -> tuple[str, Optional[float]]:
    """Filtre les segments bruités/hallucinés et calcule une confiance moyenne [0, 1]."""
    kept_texts: list[str] = []
    logprobs: list[float] = []

    for seg in segments:
        txt = (getattr(seg, "text", "") or "").strip()
        if not txt:
            continue
        no_speech_prob = getattr(seg, "no_speech_prob", 0.0) or 0.0
        avg_logprob = getattr(seg, "avg_logprob", None)
        # Rejette les segments très probablement silencieux ou inaudibles
        if no_speech_prob > 0.6 and (avg_logprob is not None and avg_logprob < -1.0):
            continue
        kept_texts.append(txt)
        if avg_logprob is not None:
            logprobs.append(float(avg_logprob))

    text = " ".join(kept_texts).strip()
    if not logprobs:
        return text, None
    mean_logprob = sum(logprobs) / len(logprobs)
    confidence = round(max(0.0, min(1.0, math.exp(mean_logprob))), 3)
    return text, confidence


def _decode_wav_to_float32_16k(audio_bytes: bytes) -> Any:
    """Décode un WAV PCM en tableau numpy float32 mono 16 kHz (sans PyAV / sans fichier temp)."""
    import numpy as np

    with wave.open(io.BytesIO(audio_bytes), "rb") as wf:
        channels = wf.getnchannels()
        sample_width = wf.getsampwidth()
        sample_rate = wf.getframerate()
        raw = wf.readframes(wf.getnframes())

    if sample_width == 1:
        data = (np.frombuffer(raw, dtype=np.uint8).astype(np.float32) - 128.0) / 128.0
    elif sample_width == 2:
        data = np.frombuffer(raw, dtype=np.int16).astype(np.float32) / 32768.0
    elif sample_width == 4:
        data = np.frombuffer(raw, dtype=np.int32).astype(np.float32) / 2147483648.0
    else:
        raise wave.Error(f"Profondeur PCM non gérée : {sample_width * 8} bits")

    if channels > 1:
        usable = (data.size // channels) * channels
        data = data[:usable].reshape(-1, channels).mean(axis=1)

    if sample_rate != 16000 and data.size > 0:
        target_len = max(1, int(round(data.size * 16000 / sample_rate)))
        old_idx = np.linspace(0.0, 1.0, num=data.size, endpoint=False)
        new_idx = np.linspace(0.0, 1.0, num=target_len, endpoint=False)
        data = np.interp(new_idx, old_idx, data).astype(np.float32)

    return np.ascontiguousarray(data, dtype=np.float32)


# ---------- Moteur TTS : Piper (principal) & MMS-TTS (optionnel) ----------

def _pcm_float_to_wav_bytes(samples: Any, sample_rate: int) -> bytes:
    """Convertit un tableau float32 [-1, 1] (numpy/list) en WAV PCM 16-bit mono."""
    import numpy as np

    arr = np.asarray(samples, dtype=np.float32).squeeze()
    arr = np.clip(arr, -1.0, 1.0)
    pcm16 = (arr * 32767.0).astype(np.int16)

    buf = io.BytesIO()
    with wave.open(buf, "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(sample_rate)
        wf.writeframes(pcm16.tobytes())
    return buf.getvalue()


def _piper_synthesize_to_wav(voice: Any, text: str) -> bytes:
    """Compatible piper-tts 1.2.x (synthesize) et 1.3.x (synthesize_wav)."""
    buf = io.BytesIO()
    with wave.open(buf, "wb") as wf:
        if hasattr(voice, "synthesize_wav"):
            voice.synthesize_wav(text, wf)
        else:
            voice.synthesize(text, wf)
    return buf.getvalue()


# ---------- Service vocal principal ----------

class SpeechService:
    """Façade unique STT (Faster-Whisper + Silero VAD) et TTS (Piper / MMS-TTS)."""

    def __init__(
        self,
        whisper_model_name: Optional[str] = None,
        whisper_device: Optional[str] = None,
        whisper_compute_type: Optional[str] = None,
        whisper_model_dir: Optional[str] = None,
        tts_engine: Optional[str] = None,
        piper_models: Optional[dict[str, str]] = None,
        mms_models: Optional[dict[str, str]] = None,
        whisper_model: Any = None,
        piper_voices: Optional[dict[str, Any]] = None,
    ):
        self.whisper_model_name = whisper_model_name or os.getenv("WHISPER_MODEL", "small")
        self.whisper_device = whisper_device or os.getenv("WHISPER_DEVICE", "cpu")
        self.whisper_compute_type = whisper_compute_type or os.getenv("WHISPER_COMPUTE_TYPE", "int8")
        self.whisper_model_dir = whisper_model_dir or os.getenv("WHISPER_MODEL_DIR") or None

        self.tts_engine = (tts_engine or os.getenv("TTS_ENGINE", "piper")).lower()
        self.piper_models = piper_models or {
            "fr": os.getenv("PIPER_MODEL_FR", "/models/piper/fr_FR-siwis-medium.onnx"),
            "ar": os.getenv("PIPER_MODEL_AR", "/models/piper/ar_JO-kareem-medium.onnx"),
        }
        self.mms_models = mms_models or {
            "fr": os.getenv("MMS_TTS_MODEL_FR", "facebook/mms-tts-fra"),
            "ar": os.getenv("MMS_TTS_MODEL_AR", "facebook/mms-tts-ara"),
        }

        self._whisper_model = whisper_model
        self._piper_voices: dict[str, Any] = dict(piper_voices) if piper_voices else {}
        self._mms_cache: dict[str, tuple[Any, Any]] = {}
        self._stt_lock = threading.Lock()
        self._tts_lock = threading.Lock()

    # ----- STT -----

    def _get_whisper(self) -> Any:
        with self._stt_lock:
            if self._whisper_model is not None:
                return self._whisper_model
            try:
                from faster_whisper import WhisperModel
            except ImportError as exc:
                raise STTUnavailableError(
                    "faster-whisper n'est pas installé dans cet environnement."
                ) from exc

            local_only = os.getenv("HF_HUB_OFFLINE", "").lower() in {"1", "true", "yes"}
            kwargs: dict[str, Any] = {
                "device": self.whisper_device,
                "compute_type": self.whisper_compute_type,
                "local_files_only": local_only,
            }
            if self.whisper_model_dir:
                kwargs["download_root"] = self.whisper_model_dir

            try:
                self._whisper_model = WhisperModel(self.whisper_model_name, **kwargs)
            except Exception as exc:
                raise STTUnavailableError(
                    f"Impossible de charger le modèle Whisper '{self.whisper_model_name}': {exc}"
                ) from exc
            return self._whisper_model

    def transcribe(
        self,
        audio_bytes: bytes,
        filename: Optional[str] = None,
        content_type: Optional[str] = None,
        language: Optional[str] = None,
        short_answer: bool = False,
    ) -> TranscriptionResult:
        """Transcrit un buffer audio avec Silero VAD activé et suppression immédiate du fichier temporaire."""
        ext = validate_audio_upload(audio_bytes, filename=filename, content_type=content_type)
        lang_hint = self._normalize_lang_hint(language)
        prompts = SHORT_ANSWER_PROMPTS if short_answer else DEFAULT_INITIAL_PROMPTS
        initial_prompt = prompts.get(lang_hint or "fr")

        model = self._get_whisper()

        tmp_path: Optional[str] = None
        try:
            audio_input: Any
            if ext == ".wav":
                try:
                    # Chemin rapide en mémoire : contourne PyAV (évite l'erreur metadata_errors).
                    audio_input = _decode_wav_to_float32_16k(audio_bytes)
                except (wave.Error, EOFError, ValueError):
                    with tempfile.NamedTemporaryFile(suffix=ext, delete=False) as tmp:
                        tmp.write(audio_bytes)
                        tmp_path = tmp.name
                    audio_input = tmp_path
            else:
                with tempfile.NamedTemporaryFile(suffix=ext, delete=False) as tmp:
                    tmp.write(audio_bytes)
                    tmp_path = tmp.name
                audio_input = tmp_path

            segments, info = model.transcribe(
                audio_input,
                language=lang_hint,
                vad_filter=True,
                vad_parameters=DEFAULT_VAD_PARAMETERS,
                beam_size=5,
                condition_on_previous_text=False,
                initial_prompt=initial_prompt,
            )
            text, confidence = _clean_segments(segments)
        except SpeechError:
            raise
        except Exception as exc:
            print(
                f"speech_service transcribe erreur ({ext}, {len(audio_bytes)}o) : {exc!r}",
                file=sys.stderr,
                flush=True,
            )
            raise InvalidAudioError(f"Échec de lecture/transcription audio : {exc}") from exc
        finally:
            if tmp_path and os.path.exists(tmp_path):
                try:
                    os.unlink(tmp_path)
                except OSError:
                    pass

        detected_lang = getattr(info, "language", None) or lang_hint or "fr"
        duration = float(getattr(info, "duration", 0.0) or 0.0)
        no_speech = not bool(text)
        parsed = parse_spoken_answer(text) if text else None

        return TranscriptionResult(
            text=text,
            language=detected_lang,
            duration=round(duration, 2),
            confidence=confidence,
            no_speech=no_speech,
            parsed_answer=parsed,
        )

    @staticmethod
    def _normalize_lang_hint(language: Optional[str]) -> Optional[str]:
        if not language:
            return None
        lang = language.strip().lower()
        if lang in {"", "auto"}:
            return None
        if lang == "darija":
            return "ar"
        if lang in {"fr", "ar"}:
            return lang
        return None

    # ----- TTS -----

    def _get_piper_voice(self, lang: str) -> Any:
        with self._tts_lock:
            if lang in self._piper_voices:
                return self._piper_voices[lang]

            model_path = self.piper_models.get(lang) or self.piper_models.get("fr")
            if not model_path or not Path(model_path).is_file():
                raise TTSUnavailableError(
                    f"Modèle vocal Piper introuvable pour '{lang}' ({model_path})."
                )
            try:
                from piper import PiperVoice
            except ImportError as exc:
                raise TTSUnavailableError(
                    "piper-tts n'est pas installé dans cet environnement."
                ) from exc

            try:
                voice = PiperVoice.load(model_path)
            except Exception as exc:
                raise TTSUnavailableError(
                    f"Impossible de charger la voix Piper '{model_path}': {exc}"
                ) from exc

            self._piper_voices[lang] = voice
            return voice

    def _synthesize_mms(self, text: str, lang: str) -> bytes:
        with self._tts_lock:
            model_id = self.mms_models.get(lang) or self.mms_models["fr"]
            if lang not in self._mms_cache:
                try:
                    import torch
                    from transformers import AutoTokenizer, VitsModel
                except ImportError as exc:
                    raise TTSUnavailableError(
                        "transformers/torch ne sont pas installés pour MMS-TTS."
                    ) from exc
                local_only = os.getenv("HF_HUB_OFFLINE", "").lower() in {"1", "true", "yes"}
                try:
                    tokenizer = AutoTokenizer.from_pretrained(model_id, local_files_only=local_only)
                    model = VitsModel.from_pretrained(model_id, local_files_only=local_only)
                except Exception as exc:
                    raise TTSUnavailableError(
                        f"Impossible de charger le modèle MMS-TTS '{model_id}': {exc}"
                    ) from exc
                self._mms_cache[lang] = (tokenizer, model)
            else:
                import torch

            tokenizer, model = self._mms_cache[lang]
            inputs = tokenizer(text, return_tensors="pt")
            with torch.no_grad():
                waveform = model(**inputs).waveform
            sample_rate = int(getattr(model.config, "sampling_rate", 16000))
            return _pcm_float_to_wav_bytes(waveform[0].cpu().numpy(), sample_rate)

    @staticmethod
    def _detect_tts_language(text: str, requested: str) -> Literal["fr", "ar"]:
        """Choisit la voix Piper adaptée à l'écriture réelle du texte.

        Évite qu'une consigne en français (quand l'interface est en arabe/darija)
        soit lue par la voix arabe, et inversement.
        """
        has_arabic = bool(re.search(r"[\u0600-\u06FF]", text))
        has_latin = bool(re.search(r"[A-Za-zÀ-ÖØ-öø-ÿ]", text))
        if has_arabic and not has_latin:
            return "ar"
        if has_latin and not has_arabic:
            return "fr"
        if requested in {"ar", "darija"} and has_arabic:
            return "ar"
        return "fr"

    def synthesize(self, text: str, language: Literal["fr", "ar"] = "fr") -> bytes:
        """Synthétise une consigne déterministe en WAV local (Piper par défaut, ou MMS-TTS)."""
        cleaned = (text or "").strip()
        if not cleaned:
            raise InvalidAudioError("Le texte à lire est vide.")
        lang = self._detect_tts_language(cleaned, language)

        if self.tts_engine == "mms":
            return self._synthesize_mms(cleaned, lang)
        if self.tts_engine == "auto":
            try:
                voice = self._get_piper_voice(lang)
                return _piper_synthesize_to_wav(voice, cleaned)
            except TTSUnavailableError:
                return self._synthesize_mms(cleaned, lang)

        # Défaut : Piper (léger ONNX, idéal en conteneur CPU isolé)
        voice = self._get_piper_voice(lang)
        return _piper_synthesize_to_wav(voice, cleaned)

    # ----- Statut pour /api/voice/status -----

    def status(self) -> dict[str, Any]:
        """Expose l'état réel des briques vocales sans déclencher de téléchargement."""
        try:
            import faster_whisper  # noqa: F401
            stt_installed = True
        except ImportError:
            stt_installed = False

        try:
            import piper  # noqa: F401
            piper_installed = True
        except ImportError:
            piper_installed = False

        piper_available = {
            lang: Path(path).is_file() for lang, path in self.piper_models.items()
        }

        return {
            "stt": {
                "engine": "faster-whisper+silero-vad",
                "installed": stt_installed or self._whisper_model is not None,
                "model": self.whisper_model_name,
                "device": self.whisper_device,
                "compute_type": self.whisper_compute_type,
                "model_dir": self.whisper_model_dir,
                "loaded": self._whisper_model is not None,
                "vad_filter": True,
            },
            "tts": {
                "engine": self.tts_engine,
                "piper_installed": piper_installed or bool(self._piper_voices),
                "models": {
                    lang: {"path": path, "exists": piper_available[lang]}
                    for lang, path in self.piper_models.items()
                },
                "available": bool(self._piper_voices) or (piper_installed and any(piper_available.values())),
            },
        }
