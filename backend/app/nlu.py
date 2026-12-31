"""Compréhension du texte libre (versions provisoires).

Le classifieur et le LLM de l'équipe se brancheront ici. Ces fonctions ne font
que comprendre le témoin : elles ne produisent jamais de consigne.
None = « pas compris » : le témoin utilise alors les boutons.
"""
from __future__ import annotations

from typing import Optional


def classer_urgence(message: str) -> Optional[str]:
    """Retourne 'arret_cardiaque', 'etouffement' ou None."""
    return None


def interpreter_reponse(message: str, question: str) -> Optional[str]:
    """Retourne 'oui', 'non', 'ok', 'incertain' ou None."""
    return None


def get_classifieur():
    return classer_urgence


def get_interpreteur():
    return interpreter_reponse