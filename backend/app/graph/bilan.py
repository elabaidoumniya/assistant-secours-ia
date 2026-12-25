"""Bilan secouriste : construit uniquement à partir de l'historique, sans LLM.

Règle : une information non demandée ou non comprise reste à None (inconnue).
"""
from __future__ import annotations

from typing import Optional, TypedDict

from .edges import CARDIAC_ARREST_FLOW, FlowStep, resolve_next
from .state import GraphState, HistoryEntry


class Bilan(TypedDict):
    session_id: str
    urgence_type: str
    age_group: str
    heure_debut: Optional[str]
    conscient: Optional[str]                # oui | non
    respiration_normale: Optional[str]      # oui | non (évaluation initiale)
    appel_confirme_a: Optional[str]
    dae: Optional[str]                      # disponible | indisponible
    compressions_demandees_a: Optional[str]
    cycles_compressions_confirmes: int
    respiration_reprise: Optional[str]      # oui | non (dernière réponse)
    secours_arrives: Optional[str]          # oui | non (dernière réponse)
    statut: str                             # en_cours | termine | escalade
    issue: Optional[str]
    motif_escalade: Optional[str]


def build_bilan(state: GraphState, flow: dict[int, FlowStep] = CARDIAC_ARREST_FLOW) -> Bilan:
    history: list[HistoryEntry] = state.get("history", [])

    # Réponses réellement comprises : celles qui ont fait avancer le graphe.
    valid = [e for e in history if not resolve_next(flow[e["step_order"]], e["answer"]).retry]

    def last(tag: str) -> Optional[HistoryEntry]:
        return next((e for e in reversed(valid) if e["tag"] == tag), None)

    def answer(tag: str) -> Optional[str]:
        entry = last(tag)
        return entry["answer"] if entry else None

    appel = last("appel")
    dae = last("dae")

    # La consigne des compressions est affichée juste après la réponse précédente.
    compressions_a = None
    for i, entry in enumerate(history):
        if entry["tag"] == "rcp_compressions":
            compressions_a = history[i - 1]["timestamp"] if i > 0 else None
            break
    else:
        current = state.get("current_step")
        if history and current in flow and flow[current].tag == "rcp_compressions":
            compressions_a = history[-1]["timestamp"]

    return Bilan(
        session_id=state["session_id"],
        urgence_type=state["urgence_type"],
        age_group=state["age_group"],
        heure_debut=state.get("started_at"),
        conscient=answer("conscience"),
        respiration_normale=answer("respiration"),
        appel_confirme_a=appel["timestamp"] if appel else None,
        dae=None if dae is None else ("indisponible" if dae["answer"] == "non" else "disponible"),
        compressions_demandees_a=compressions_a,
        cycles_compressions_confirmes=sum(e["tag"] == "rcp_compressions" for e in valid),
        respiration_reprise=answer("respiration_reprise"),
        secours_arrives=answer("secours_arrives"),
        statut=state.get("status", "en_cours"),
        issue=state.get("outcome"),
        motif_escalade=state.get("escalation_reason"),
    )