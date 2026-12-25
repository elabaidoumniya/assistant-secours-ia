"""Arbre décisionnel (transitions). Les gestes sont fixés ici, JAMAIS décidés par un LLM.

Le texte de chaque consigne vient de Qdrant ; ce fichier décide seulement de l'ordre
et des branches en fonction de la réponse (oui / non / ok).
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Literal, Optional

from langgraph.graph import END

from .state import GraphState

MAX_RETRIES = 2
ACTION_ANSWERS = {"ok", "oui"}
TERMINAL_STATUSES = {"termine", "escalade"}


@dataclass(frozen=True)
class FlowStep:
    kind: Literal["action", "question", "end"]
    tag: Optional[str] = None
    next: Optional[int] = None
    yes: Optional[int] = None
    no: Optional[int] = None
    outcome: Optional[str] = None
    skippable: bool = False         # action : « non » = impossible, on passe à la suite


CARDIAC_ARREST_FLOW: dict[int, FlowStep] = {
    1: FlowStep("action", "securite", next=2),
    2: FlowStep("question", "conscience", yes=10, no=3),
    3: FlowStep("action", "appel", next=4),
    4: FlowStep("action", "position", next=5),
    5: FlowStep("question", "respiration", yes=11, no=6),
    6: FlowStep("action", "dae", next=7, skippable=True),
    7: FlowStep("action", "rcp_compressions", next=8),
    8: FlowStep("action", "rcp_insufflations", next=9, skippable=True),
    9: FlowStep("question", "secours_arrives", yes=12, no=13),
    13: FlowStep("question", "respiration_reprise", yes=11, no=7),  # « non » : nouveau cycle
    10: FlowStep("end", outcome="victime_consciente"),
    11: FlowStep("end", outcome="respire_normalement"),
    12: FlowStep("end", outcome="relais_secours"),
}

CHOKING_FLOW: dict[int, FlowStep] = {
    1: FlowStep("question", "conscience", yes=2, no=12),
    2: FlowStep("question", "toux_efficace", yes=3, no=4),
    3: FlowStep("question", "toux_encouragee", yes=11, no=2),
    4: FlowStep("action", "claques_dos", next=5),
    5: FlowStep("question", "desobstruction_dos", yes=11, no=6),
    6: FlowStep("action", "poussees_abdominales", next=7),
    7: FlowStep("question", "desobstruction_abdominale", yes=11, no=9),
    8: FlowStep("action", "appel", next=10),
    9: FlowStep("question", "appel_deja_fait", yes=10, no=8),
    10: FlowStep("question", "toujours_consciente", yes=4, no=12),
    11: FlowStep("end", outcome="desobstruction"),
    12: FlowStep("end", outcome="perte_de_connaissance"),
}

START_STEP = 1
FLOWS: dict[str, dict[int, FlowStep]] = {
    "arret_cardiaque": CARDIAC_ARREST_FLOW,
    "etouffement": CHOKING_FLOW,
}


def validate_flow(flow: dict[int, FlowStep], start: int = START_STEP) -> None:
    """Vérifie qu'aucune branche ne mène à une étape inexistante."""
    if start not in flow:
        raise ValueError(f"Étape de départ {start} absente.")
    for order, step in flow.items():
        targets = {"action": [step.next], "question": [step.yes, step.no], "end": []}[step.kind]
        if step.kind == "end" and not step.outcome:
            raise ValueError(f"Étape finale {order} sans outcome.")
        for t in targets:
            if t is None or t not in flow:
                raise ValueError(f"Étape {order} : transition vers {t!r} invalide.")


@dataclass(frozen=True)
class Transition:
    next_step: Optional[int]
    retry: bool


def resolve_next(step: FlowStep, answer: Optional[str]) -> Transition:
    """Réponse non reconnue ou inadaptée à l'étape => on répète la même consigne."""
    if step.kind == "action" and (answer in ACTION_ANSWERS or (step.skippable and answer == "non")):
        return Transition(step.next, False)
    if step.kind == "question" and answer == "oui":
        return Transition(step.yes, False)
    if step.kind == "question" and answer == "non":
        return Transition(step.no, False)
    return Transition(None, True)


# --- routage LangGraph --------------------------------------------------------
def route_after_advance(state: GraphState) -> str:
    if state.get("status") in TERMINAL_STATUSES:
        return "done"
    if state.get("escalation_reason"):
        return "escalate"
    return "fetch_step"


def route_after_fetch(state: GraphState) -> str:
    if state.get("escalation_reason"):
        return "escalate"
    if state.get("step_kind") == "end":
        return "finish"
    return "wait"   # on attend la réponse de l'utilisateur


ROUTES_AFTER_ADVANCE = {"done": END, "escalate": "escalate", "fetch_step": "fetch_step"}
ROUTES_AFTER_FETCH = {"escalate": "escalate", "finish": "finish", "wait": END}