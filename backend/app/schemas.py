"""Contrat d'API partagé entre le backend, l'interface et le serveur mock.

FastAPI en tire automatiquement la documentation OpenAPI (page /docs).
"""
from __future__ import annotations

from typing import Literal, Optional

from pydantic import BaseModel, ConfigDict, Field

Answer = Literal["oui", "non", "ok", "incertain"]
StepKind = Literal["action", "question", "end"]
Status = Literal["en_cours", "termine", "escalade"]
UrgenceType = Literal["arret_cardiaque", "etouffement"]


class GPSData(BaseModel):
    latitude: float = Field(ge=-90, le=90)
    longitude: float = Field(ge=-180, le=180)
    accuracy: Optional[float] = Field(default=None, ge=0)   # précision en mètres


# ---------- Requêtes ----------

class SessionStartRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    urgence_type: UrgenceType = "arret_cardiaque"
    age_group: Literal["adulte"] = "adulte"
    locale: Literal["fr", "ar", "darija"] = "fr"
    gps_data: Optional[GPSData] = None      # absent si le GPS est refusé


class ChatMessageRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    session_id: str = Field(min_length=1)
    answer: Answer


class ChatTextRequest(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    session_id: Optional[str] = Field(default=None, min_length=1)  # absent = début
    message: str = Field(min_length=1, max_length=500)


# ---------- Réponses ----------

class Observation(BaseModel):
    label: str
    value: Optional[str] = None                     # None = inconnu
    kind: Literal["texte", "heure"] = "texte"       # "heure" : valeur ISO 8601 à formater


class ParamedicReport(BaseModel):
    """Bilan secouriste : champs communs + observations propres à chaque urgence."""
    session_id: str
    urgence_type: str
    age_group: str
    heure_debut: Optional[str] = None
    statut: Status
    issue: Optional[str] = None
    motif_escalade: Optional[str] = None
    observations: list[Observation] = []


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


# ---------- Pipeline vocal (J4) ----------

class VoiceProcessResponse(BaseModel):
    """Résultat de la transcription vocale (Faster-Whisper + Silero VAD)."""
    text: str
    language: str
    duration: float = 0.0
    confidence: Optional[float] = Field(default=None, ge=0, le=1)
    no_speech: bool = False
    parsed_answer: Optional[Answer] = None
    intent: Optional[str] = None
    step: Optional[StepResponse] = None


class VoiceIntentResponse(BaseModel):
    """Réponse unique de POST /api/voice/intent : transcription + type d'urgence ou réponse."""
    text: str
    transcript: str = ""                            # alias de text pour frontend/src/api/voice.ts
    intent: str                                     # urgence (mode normal) ou oui/non/ok/incertain (context=reponse)
    urgence: str                                    # même valeur que intent (compatibilité intent_classifier)
    language: str
    duration: float = 0.0
    confidence: Optional[float] = Field(default=None, ge=0, le=1)
    no_speech: bool = False


class TTSRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    text: str = Field(min_length=1, max_length=1000)
    language: Literal["fr", "ar", "darija"] = "fr"