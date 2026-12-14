"""Noeuds du graphe : chacun fait UNE chose et ne génère aucun texte médical."""
from __future__ import annotations

from datetime import datetime, timezone
from typing import Callable, Optional, Protocol

from .edges import MAX_RETRIES, START_STEP, TERMINAL_STATUSES, FlowStep, resolve_next
from .state import GraphState, HistoryEntry

# Message système (pas un geste de secours) : constant, jamais généré.
ESCALATION_TEXT = ("Je ne peux pas vous guider avec certitude. Appelez tout de suite le 141 ou le 15 "
                   "et restez auprès de la victime. Si vous avez commencé les compressions, continuez-les.")
RETRY_NOTICES = {"action": "Je n'ai pas compris. Répondez « ok » quand c'est fait.",
                 "question": "Je n'ai pas compris. Répondez par « oui » ou « non »."}


class StepRetriever(Protocol):
    def get_step(self, urgence_type: str, age_group: str, step_order: int) -> Optional[dict]: ...


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


class AgentNodes:
    def __init__(self, retriever: StepRetriever, flow: dict[int, FlowStep],
                 clock: Callable[[], datetime] = utcnow):
        self.retriever, self.flow, self.clock = retriever, flow, clock

    def _entry(self, order: int, text: str, answer: Optional[str]) -> HistoryEntry:
        step = self.flow[order]
        return HistoryEntry(timestamp=self.clock().isoformat(), step_order=order, kind=step.kind,
                            tag=step.tag, step_text=text, answer=answer)

    # 1. Applique la réponse de l'utilisateur et choisit l'étape suivante.
    def advance(self, state: GraphState) -> dict:
        if state.get("status") in TERMINAL_STATUSES:
            return {"user_answer": None}
        current = state.get("current_step")
        if current is None:  # premier tour : démarrage du protocole
            return {"started_at": self.clock().isoformat(), "current_step": START_STEP,
                    "retries": 0, "user_answer": None, "notice": None}
        answer = state.get("user_answer")
        history = list(state.get("history", []))
        history.append(self._entry(current, state.get("step_text", ""), answer))
        transition = resolve_next(self.flow[current], answer)
        if not transition.retry:
            return {"current_step": transition.next_step, "retries": 0,
                    "user_answer": None, "history": history, "notice": None}
        retries = state.get("retries", 0) + 1
        update = {"retries": retries, "user_answer": None, "history": history,
                  "notice": RETRY_NOTICES[self.flow[current].kind]}
        if retries > MAX_RETRIES:
            update["escalation_reason"] = "reponses_incomprises"
            update["notice"] = None
        return update

    # 2. Récupère le texte EXACT de l'étape dans Qdrant (RAG déterministe).
    def fetch_step(self, state: GraphState) -> dict:
        order = state["current_step"]
        record = self.retriever.get_step(state["urgence_type"], state["age_group"], order)
        if record is None:   # étape absente : on n'invente rien
            return {"escalation_reason": "etape_introuvable"}
        return {"step_text": record["text"], "step_kind": self.flow[order].kind}

    # 3a. Fin normale du scénario.
    def finish(self, state: GraphState) -> dict:
        order = state["current_step"]
        history = list(state.get("history", []))
        history.append(self._entry(order, state.get("step_text", ""), None))
        return {"status": "termine", "outcome": self.flow[order].outcome, "history": history}

    # 3b. Sortie de secours : on renvoie vers les numéros d'urgence.
    def escalate(self, state: GraphState) -> dict:
        return {"status": "escalade", "outcome": "escalade", "notice": None,
                "step_text": ESCALATION_TEXT, "step_kind": "end"}