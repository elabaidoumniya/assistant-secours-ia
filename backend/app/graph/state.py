"""État du graphe : tout ce qui est conservé entre deux tours de conversation."""
from __future__ import annotations

from typing import Optional, TypedDict


class HistoryEntry(TypedDict):
    timestamp: str          # ISO 8601 (UTC)
    step_order: int
    kind: str               # action | question | end
    tag: Optional[str]      # rôle de l'étape (conscience, respiration, rcp_compressions...)
    step_text: str
    answer: Optional[str]


class GraphState(TypedDict, total=False):
    session_id: str
    urgence_type: str
    age_group: str
    started_at: str
    current_step: Optional[int]
    step_text: str
    step_kind: str
    user_answer: Optional[str]      # oui | non | ok | incertain (fourni par la couche NLU)
    retries: int
    status: str                     # en_cours | termine | escalade
    outcome: Optional[str]
    escalation_reason: Optional[str]
    notice: Optional[str]           # message système constant (ex. « je n'ai pas compris »)
    history: list[HistoryEntry]


def new_session_state(session_id: str, urgence_type: str = "arret_cardiaque",
                      age_group: str = "adulte") -> GraphState:
    return GraphState(session_id=session_id, urgence_type=urgence_type, age_group=age_group,
                      current_step=None, retries=0, status="en_cours", outcome=None,
                      escalation_reason=None, notice=None, user_answer=None, history=[])