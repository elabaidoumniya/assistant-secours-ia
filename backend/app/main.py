from functools import lru_cache

from fastapi import Depends, FastAPI, HTTPException, Query

from .schemas import ChatMessageRequest, SessionStartRequest, StepResponse
from .sessions import SessionNotFound, SessionStore

app = FastAPI(title="Assistant de secours IA")


@lru_cache
def get_store() -> SessionStore:
    # Créé à la première requête (pas au démarrage) pour que /api/health réponde
    # même si Qdrant n'est pas encore prêt.
    return SessionStore()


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