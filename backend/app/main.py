import threading
from typing import Optional

from fastapi import Depends, FastAPI, HTTPException, Query

from .schemas import ChatMessageRequest, SessionStartRequest, StepResponse
from .sessions import SessionNotFound, SessionStore

app = FastAPI(title="Assistant de secours IA")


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


@app.get("/api/report/summary", response_model=StepResponse)
def report_summary(session_id: str = Query(min_length=1),
                   store: SessionStore = Depends(get_store)):
    try:
        return store.summary(session_id)
    except SessionNotFound:
        raise HTTPException(status_code=404, detail="Session inconnue")