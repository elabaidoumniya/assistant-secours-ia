"""Bilan secouriste : construit uniquement à partir de l'historique, sans LLM.

Règle : une information non demandée ou non comprise reste à None (inconnue).
Chaque urgence décrit son bilan par une liste d'observations (libellé, valeur).
"""
from __future__ import annotations

from typing import Callable, Literal, Optional, TypedDict

from .edges import FLOWS, FlowStep, resolve_next
from .state import GraphState, HistoryEntry


class Observation(TypedDict):
    label: str
    value: Optional[str]
    kind: Literal["texte", "heure"]


class Bilan(TypedDict):
    session_id: str
    urgence_type: str
    age_group: str
    heure_debut: Optional[str]
    statut: str                             # en_cours | termine | escalade
    issue: Optional[str]
    motif_escalade: Optional[str]
    observations: list[Observation]


class _Historique:
    def __init__(self, state: GraphState, flow: dict[int, FlowStep]):
        self.state, self.flow = state, flow
        self.history: list[HistoryEntry] = state.get("history", [])
        # Réponses réellement comprises : celles qui ont fait avancer le graphe.
        self.valid = [e for e in self.history
                      if not resolve_next(flow[e["step_order"]], e["answer"]).retry]

    def _last(self, tag: str) -> Optional[HistoryEntry]:
        return next((e for e in reversed(self.valid) if e["tag"] == tag), None)

    def answer(self, tag: str) -> Optional[str]:
        entry = self._last(tag)
        return entry["answer"] if entry else None

    def time(self, tag: str) -> Optional[str]:
        entry = self._last(tag)
        return entry["timestamp"] if entry else None

    def count(self, tag: str) -> int:
        return sum(e["tag"] == tag for e in self.valid)

    def shown_at(self, tag: str) -> Optional[str]:
        """Heure où la consigne a été affichée (juste après la réponse précédente)."""
        for i, entry in enumerate(self.history):
            if entry["tag"] == tag:
                return self.history[i - 1]["timestamp"] if i > 0 else None
        current = self.state.get("current_step")
        if self.history and current in self.flow and self.flow[current].tag == tag:
            return self.history[-1]["timestamp"]
        return None


def _texte(label: str, value: Optional[str]) -> Observation:
    return Observation(label=label, value=value, kind="texte")


def _heure(label: str, value: Optional[str]) -> Observation:
    return Observation(label=label, value=value, kind="heure")


def _arret_cardiaque(h: _Historique) -> list[Observation]:
    dae = h.answer("dae")
    return [
        _texte("Victime consciente", h.answer("conscience")),
        _texte("Respiration normale", h.answer("respiration")),
        _heure("Appel confirmé à", h.time("appel")),
        _texte("Défibrillateur (DAE)",
               None if dae is None else ("indisponible" if dae == "non" else "disponible")),
        _heure("Compressions demandées à", h.shown_at("rcp_compressions")),
        _texte("Cycles de compressions confirmés", str(h.count("rcp_compressions"))),
        _texte("Respiration reprise", h.answer("respiration_reprise")),
        _texte("Secours arrivés", h.answer("secours_arrives")),
    ]


def _etouffement(h: _Historique) -> list[Observation]:
    return [
        _texte("Victime consciente", h.answer("conscience")),
        _texte("Toux efficace", h.answer("toux_efficace")),
        _texte("Séries de claques dans le dos", str(h.count("claques_dos"))),
        _texte("Séries de poussées abdominales", str(h.count("poussees_abdominales"))),
        _heure("Appel confirmé à", h.time("appel")),
        _texte("Toujours consciente (dernier contrôle)", h.answer("toujours_consciente")),
    ]


OBSERVATIONS: dict[str, Callable[[_Historique], list[Observation]]] = {
    "arret_cardiaque": _arret_cardiaque,
    "etouffement": _etouffement,
}


def build_bilan(state: GraphState, flow: Optional[dict[int, FlowStep]] = None) -> Bilan:
    flow = flow or FLOWS[state["urgence_type"]]
    history = _Historique(state, flow)
    return Bilan(
        session_id=state["session_id"],
        urgence_type=state["urgence_type"],
        age_group=state["age_group"],
        heure_debut=state.get("started_at"),
        statut=state.get("status", "en_cours"),
        issue=state.get("outcome"),
        motif_escalade=state.get("escalation_reason"),
        observations=OBSERVATIONS[state["urgence_type"]](history),
    )