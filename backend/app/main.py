import logging
import threading
from typing import Optional, get_args

from fastapi import Depends, FastAPI, HTTPException, Query

from .nlu import get_classifieur, get_interpreteur
from .schemas import (ChatMessageRequest, ChatTextRequest, SessionStartRequest,
                      StepResponse, UrgenceType)
from .sessions import SessionNotFound, SessionStore

app = FastAPI(title="Assistant de secours IA")
logger = logging.getLogger(__name__)


_store: Optional[SessionStore] = None
_store_lock = threading.Lock()


def get_store() -> SessionStore:
    # Un seul gestionnaire pour tout le processus, même si deux requêtes arrivent ensemble.
    # Créé à la première requête (pas au démarrage) pour que /api/health réponde
    # même si Qdrant n'est pas encore prêt.
    global _store
    with _store_lock:
        if _store is None:
            _store = SessionStore()
        return _store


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