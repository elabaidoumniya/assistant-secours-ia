import logging
import threading
from typing import Optional, get_args

from fastapi import Depends, FastAPI, File, Form, HTTPException, Query, Response, UploadFile

from .nlu import get_classifieur, get_interpreteur
from .schemas import (
    ChatMessageRequest,
    ChatTextRequest,
    SessionStartRequest,
    StepResponse,
    TTSRequest,
    UrgenceType,
    VoiceIntentResponse,
    VoiceProcessResponse,
)
from .services import intent_classifier
from .services.speech_service import (
    MAX_AUDIO_BYTES,
    AudioTooLargeError,
    InvalidAudioError,
    STTUnavailableError,
    SpeechService,
    TTSUnavailableError,
    UnsupportedAudioFormatError,
)
from .sessions import SessionNotFound, SessionStore

app = FastAPI(title="Assistant de secours IA")
logger = logging.getLogger(__name__)


_store: Optional[SessionStore] = None
_store_lock = threading.Lock()
_speech: Optional[SpeechService] = None
_speech_lock = threading.Lock()


def get_store() -> SessionStore:
    # Un seul gestionnaire pour tout le processus, même si deux requêtes arrivent ensemble.
    # Créé à la première requête (pas au démarrage) pour que /api/health réponde
    # même si Qdrant n'est pas encore prêt.
    global _store
    with _store_lock:
        if _store is None:
            _store = SessionStore()
        return _store


def get_speech_service() -> SpeechService:
    global _speech
    with _speech_lock:
        if _speech is None:
            _speech = SpeechService()
        return _speech


@app.get("/api/health")
def health():
    return {"status": "ok"}


@app.post("/api/session/start", response_model=StepResponse)
def start_session(req: SessionStartRequest, store: SessionStore = Depends(get_store)):
    return store.start(req)


@app.post("/api/chat/message", response_model=StepResponse)
def chat_message(req: ChatMessageRequest, store: SessionStore = Depends(get_store)):
    try:
        return store.answer(req.session_id, req.answer)
    except SessionNotFound:
        raise HTTPException(status_code=404, detail="Session inconnue")


PAS_COMPRIS = "Je n'ai pas compris. Utilisez les boutons."
CHOIX_PAR_BOUTONS = "Je n'ai pas compris la situation. Choisissez-la avec les boutons."


def _comprendre(fonction, *args):
    # Une panne du modèle ne doit jamais bloquer le témoin.
    try:
        return fonction(*args)
    except Exception:
        logger.exception("Compréhension du texte impossible")
        return None


def _reponses_permises(step: StepResponse) -> set:
    if step.step_kind == "question":
        return {"oui", "non", "incertain"}
    return {"ok", "incertain"} | ({"non"} if step.skippable else set())


@app.post("/api/chat/text", response_model=StepResponse)
def chat_text(req: ChatTextRequest, store: SessionStore = Depends(get_store),
              classer=Depends(get_classifieur), interpreter=Depends(get_interpreteur)):
    if req.session_id is None:
        urgence = _comprendre(classer, req.message)
        if urgence not in get_args(UrgenceType):
            raise HTTPException(status_code=422, detail=CHOIX_PAR_BOUTONS)
        return store.start(SessionStartRequest(urgence_type=urgence))

    try:
        step = store.summary(req.session_id)
        if step.status != "en_cours":
            return step
        reponse = _comprendre(interpreter, req.message, step.step_text)
        if reponse not in _reponses_permises(step):
            return step.model_copy(update={"notice": PAS_COMPRIS})
        return store.answer(req.session_id, reponse)
    except SessionNotFound:
        raise HTTPException(status_code=404, detail="Session inconnue")


@app.get("/api/report/summary", response_model=StepResponse)
def report_summary(session_id: str = Query(min_length=1),
                   store: SessionStore = Depends(get_store)):
    try:
        return store.summary(session_id)
    except SessionNotFound:
        raise HTTPException(status_code=404, detail="Session inconnue")


# ---------- Pipeline vocal local (J4) ----------

@app.get("/api/voice/status")
def voice_status(speech: SpeechService = Depends(get_speech_service)):
    return speech.status()


@app.post("/api/voice/process", response_model=VoiceProcessResponse)
async def voice_process(
    audio: UploadFile = File(...),
    language: Optional[str] = Form(default=None),
    session_id: Optional[str] = Form(default=None),
    classify_intent: bool = Form(default=False),
    advance_session: bool = Form(default=False),
    speech: SpeechService = Depends(get_speech_service),
    store: SessionStore = Depends(get_store),
):
    audio_bytes = await audio.read(MAX_AUDIO_BYTES + 1)
    try:
        result = speech.transcribe(
            audio_bytes,
            filename=audio.filename,
            content_type=audio.content_type,
            language=language,
        )
    except AudioTooLargeError as exc:
        raise HTTPException(status_code=413, detail=str(exc))
    except UnsupportedAudioFormatError as exc:
        raise HTTPException(status_code=415, detail=str(exc))
    except InvalidAudioError as exc:
        raise HTTPException(status_code=400, detail=str(exc))
    except STTUnavailableError as exc:
        raise HTTPException(status_code=503, detail=str(exc))
    finally:
        await audio.close()

    detected_intent: Optional[str] = None
    if classify_intent and not result.no_speech:
        classification = intent_classifier.classify(result.text)
        detected_intent = classification["urgence"]

    step: Optional[StepResponse] = None
    if session_id and advance_session and not result.no_speech and result.parsed_answer:
        try:
            step = store.answer(session_id, result.parsed_answer)
        except SessionNotFound:
            raise HTTPException(status_code=404, detail="Session inconnue")

    return VoiceProcessResponse(
        text=result.text,
        language=result.language,
        duration=result.duration,
        confidence=result.confidence,
        no_speech=result.no_speech,
        parsed_answer=result.parsed_answer,
        intent=detected_intent,
        step=step,
    )


@app.post("/api/voice/intent", response_model=VoiceIntentResponse)
async def voice_intent(
    audio: UploadFile = File(...),
    language: Optional[str] = Form(default=None),
    locale: Optional[str] = Form(default=None),
    context: Optional[str] = Form(default=None),
    session_id: Optional[str] = Form(default=None),  # accepté pour compatibilité frontend
    speech: SpeechService = Depends(get_speech_service),
):
    """Un seul appel : audio -> Whisper+VAD -> réponse courte (context=reponse) ou urgence (J3)."""
    lang_hint = language or locale
    audio_bytes = await audio.read(MAX_AUDIO_BYTES + 1)
    try:
        result = speech.transcribe(
            audio_bytes,
            filename=audio.filename,
            content_type=audio.content_type,
            language=lang_hint,
            short_answer=(context == "reponse"),
        )
    except AudioTooLargeError as exc:
        raise HTTPException(status_code=413, detail=str(exc))
    except UnsupportedAudioFormatError as exc:
        raise HTTPException(status_code=415, detail=str(exc))
    except InvalidAudioError as exc:
        raise HTTPException(status_code=400, detail=str(exc))
    except STTUnavailableError as exc:
        raise HTTPException(status_code=503, detail=str(exc))
    finally:
        await audio.close()

    if result.no_speech:
        return VoiceIntentResponse(
            text="",
            transcript="",
            intent="inconnu",
            urgence="inconnu",
            language=result.language,
            duration=result.duration,
            confidence=result.confidence,
            no_speech=True,
        )

    # Pendant une consigne active (frontend/src/api/voice.ts envoie context="reponse") :
    # mapping déterministe oui/non/ok/incertain sans appeler Ollama (rapide et sans risque).
    if context == "reponse":
        answer = result.parsed_answer or "incertain"
        return VoiceIntentResponse(
            text=result.text,
            transcript=result.text,
            intent=answer,
            urgence=answer,
            language=result.language,
            duration=result.duration,
            confidence=result.confidence,
            no_speech=False,
        )

    classification = intent_classifier.classify(result.text)
    urgence = classification["urgence"]
    detected_lang = classification["langue"] if urgence != "inconnu" else result.language

    return VoiceIntentResponse(
        text=result.text,
        transcript=result.text,
        intent=urgence,
        urgence=urgence,
        language=detected_lang,
        duration=result.duration,
        confidence=result.confidence,
        no_speech=False,
    )


@app.post("/api/voice/tts")
def voice_tts(req: TTSRequest, speech: SpeechService = Depends(get_speech_service)):
    try:
        wav_bytes = speech.synthesize(req.text, language=req.language)
    except InvalidAudioError as exc:
        raise HTTPException(status_code=400, detail=str(exc))
    except TTSUnavailableError as exc:
        raise HTTPException(status_code=503, detail=str(exc))
    return Response(
        content=wav_bytes,
        media_type="audio/wav",
        headers={"Cache-Control": "no-store"},
    )