"""Sessions : fait le lien entre l'API et le graphe LangGraph.

Prototype : les états sont gardés en mémoire (perdus au redémarrage, un seul processus).
"""
from __future__ import annotations

import os
import threading
import uuid
from datetime import datetime
from pathlib import Path
from typing import Callable, Optional

from qdrant_client import QdrantClient

from knowledge_base.ingestion.chunker import chunk_directory
from knowledge_base.ingestion.indexer import HashEmbedder, QdrantStepRetriever, index_chunks

from .graph import GraphState, build_graph, new_session_state, run_turn
from .graph.bilan import build_bilan
from .graph.edges import FLOWS
from .protocol_translations import localize_notice, localize_step_text
from .schemas import GPSData, ParamedicReport, SessionStartRequest, StepResponse

PROTOCOLES_DIR = Path(__file__).resolve().parents[2] / "data" / "protocoles"


class SessionNotFound(Exception):
    pass


def make_retriever() -> QdrantStepRetriever:
    """Qdrant du conteneur si QDRANT_URL est défini, sinon Qdrant en mémoire."""
    url = os.getenv("QDRANT_URL")
    client = QdrantClient(url=url) if url else QdrantClient(":memory:")
    embedder = HashEmbedder()   # à remplacer par bge-m3 quand il sera branché
    index_chunks(client, chunk_directory(str(PROTOCOLES_DIR)), embedder)
    return QdrantStepRetriever(client, embedder)


class SessionStore:
    def __init__(self, retriever=None, clock: Optional[Callable[[], datetime]] = None):
        retriever = retriever or make_retriever()
        kwargs = {"clock": clock} if clock else {}
        # Un graphe compilé par type d'urgence.
        self._graphs = {urgence: build_graph(retriever, flow=flow, **kwargs)
                        for urgence, flow in FLOWS.items()}
        self._states: dict[str, GraphState] = {}
        self._gps: dict[str, Optional[GPSData]] = {}
        self._locales: dict[str, str] = {}
        self._lock = threading.Lock()

    def start(self, req: SessionStartRequest) -> StepResponse:
        session_id = uuid.uuid4().hex
        graph = self._graphs[req.urgence_type]
        with self._lock:
            state = run_turn(graph, new_session_state(session_id, req.urgence_type, req.age_group))
            self._states[session_id] = state
            self._gps[session_id] = req.gps_data
            self._locales[session_id] = req.locale
            return self._response(state)

    def answer(self, session_id: str, answer: str) -> StepResponse:
        with self._lock:
            state = self._get(session_id)
            if state.get("status") == "en_cours":      # session terminée : on ne rejoue rien
                state = run_turn(self._graphs[state["urgence_type"]], state, answer)
                self._states[session_id] = state
            return self._response(state)

    def summary(self, session_id: str) -> StepResponse:
        with self._lock:
            return self._response(self._get(session_id))

    def _get(self, session_id: str) -> GraphState:
        try:
            return self._states[session_id]
        except KeyError:
            raise SessionNotFound(session_id) from None

    def _response(self, state: GraphState) -> StepResponse:
        flow = FLOWS[state["urgence_type"]]
        current = state.get("current_step")
        flow_step = flow.get(current) if current is not None else None
        locale = self._locales.get(state["session_id"], "fr")
        status = state.get("status", "en_cours")
        step_kind = state.get("step_kind", "end")
        return StepResponse(
            session_id=state["session_id"],
            intent=state["urgence_type"],
            step_text=localize_step_text(
                state["urgence_type"],
                current,
                locale,
                state.get("step_text", ""),
                status=status,
            ),
            step_kind=step_kind,
            skippable=bool(flow_step and flow_step.skippable),
            notice=localize_notice(step_kind, locale, state.get("notice")),
            status=status,
            outcome=state.get("outcome"),
            gps_data=self._gps.get(state["session_id"]),
            paramedic_report=ParamedicReport(**build_bilan(state, flow)),
        )