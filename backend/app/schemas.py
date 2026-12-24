"""Contrat d'API partagé entre le backend, l'interface et le serveur mock.

FastAPI en tire automatiquement la documentation OpenAPI (page /docs).
"""
from __future__ import annotations

from typing import Literal, Optional

from pydantic import BaseModel, ConfigDict, Field

Answer = Literal["oui", "non", "ok", "incertain"]
StepKind = Literal["action", "question", "end"]
Status = Literal["en_cours", "termine", "escalade"]


class GPSData(BaseModel):
    latitude: float = Field(ge=-90, le=90)
    longitude: float = Field(ge=-180, le=180)
    accuracy: Optional[float] = Field(default=None, ge=0)   # précision en mètres


# ---------- Requêtes ----------

class SessionStartRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    urgence_type: Literal["arret_cardiaque", "etouffement"] = "arret_cardiaque"
    age_group: Literal["adulte"] = "adulte"
    gps_data: Optional[GPSData] = None      # absent si le GPS est refusé


class ChatMessageRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    session_id: str = Field(min_length=1)
    answer: Answer


# ---------- Réponses ----------

class ParamedicReport(BaseModel):
    """Bilan secouriste : une information non recueillie vaut None (inconnue)."""
    session_id: str
    urgence_type: str
    age_group: str
    heure_debut: Optional[str] = None
    conscient: Optional[str] = None                 # oui | non
    respiration_normale: Optional[str] = None       # oui | non
    appel_confirme_a: Optional[str] = None
    dae: Optional[str] = None                       # disponible | indisponible
    compressions_demandees_a: Optional[str] = None
    cycles_compressions_confirmes: int = 0
    respiration_reprise: Optional[str] = None       # oui | non
    secours_arrives: Optional[str] = None           # oui | non
    statut: Status
    issue: Optional[str] = None
    motif_escalade: Optional[str] = None


class StepResponse(BaseModel):
    """Réponse commune aux trois routes."""
    session_id: str
    intent: str                                     # type d'urgence en cours
    step_text: str                                  # consigne à afficher et à lire
    step_kind: StepKind
    skippable: bool = False                         # action où « non » = impossible, on passe
    notice: Optional[str] = None                    # ex. « Je n'ai pas compris… »
    status: Status
    outcome: Optional[str] = None
    gps_data: Optional[GPSData] = None
    paramedic_report: Optional[ParamedicReport] = None