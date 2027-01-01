"""Compréhension du texte libre.

Ces fonctions ne font que comprendre le témoin : elles ne produisent jamais de
consigne. None = « pas compris » : le témoin utilise alors les boutons.
"""
from __future__ import annotations

from typing import Optional

from .services import intent_classifier, speech_service


def classer_urgence(message: str) -> Optional[str]:
    """Type d'urgence donné par le classifieur (la route filtre les non gérés)."""
    return intent_classifier.classify(message)["urgence"]


def interpreter_reponse(message: str, question: str) -> Optional[str]:
    """Réponse courte reconnue exactement, sinon None.

    On exige le message entier : « pas fait » ne doit pas valoir « fait ».
    """
    texte = speech_service._normalize_text(message)
    if texte in ("je ne sais pas", "incertain"):
        return "incertain"
    for reponse, formes in (("non", speech_service._NON_PATTERNS),
                            ("oui", speech_service._OUI_PATTERNS),
                            ("ok", speech_service._OK_PATTERNS)):
        if texte in formes:
            return reponse
    return None


def get_classifieur():
    return classer_urgence


def get_interpreteur():
    return interpreter_reponse