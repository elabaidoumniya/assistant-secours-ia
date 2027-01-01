from enum import Enum
from typing import Literal
from pydantic import BaseModel, Field


class EmergencyIntent(str, Enum):
    CARDIAC_ARREST = "CARDIAC_ARREST"
    CHOKING = "CHOKING"
    BLEEDING = "BLEEDING"
    BURN = "BURN"
    UNCONSCIOUS = "UNCONSCIOUS"
    STROKE = "STROKE"
    NON_CRITICAL_CARE = "NON_CRITICAL_CARE"
    UNKNOWN = "UNKNOWN"


DetectedLanguage = Literal["fr", "ar", "darija", "other"]


class ClassificationResult(BaseModel):
    intent: EmergencyIntent = Field(
        description="Catégorie d'urgence identifiée à partir du message."
    )
    confidence: float = Field(
        ge=0.0,
        le=1.0,
        description="Niveau de confiance entre 0.0 et 1.0.",
    )
    detected_language: DetectedLanguage = Field(
        description="Langue détectée : français ('fr'), arabe standard ('ar'), darija ('darija') ou autre ('other')."
    )
    is_life_threatening: bool = Field(
        description="True si une détresse vitale immédiate est suspectée ou en cas de doute grave."
    )
    extracted_observation: str | None = Field(
        default=None,
        max_length=160,
        description="Fait clé court extrait du message (ex. 'ne respire plus', 'saignement abondant') sans conseil médical.",
    )