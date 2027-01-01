import pytest

from backend.app import nlu


@pytest.mark.parametrize("message, attendu", [
    ("Oui !", "oui"), ("non", "non"), ("c'est fait", "ok"), ("wakha", "ok"),
    ("Je ne sais pas", "incertain"),
    ("pas fait", None), ("oui il ne respire pas", None), ("bla bla", None),
])
def test_reponses_courtes(message, attendu):
    assert nlu.interpreter_reponse(message, "") == attendu


def test_urgence_vient_du_classifieur(monkeypatch):
    monkeypatch.setattr(nlu.intent_classifier, "classify",
                        lambda m: {"urgence": "etouffement", "langue": "fr"})
    assert nlu.classer_urgence("il s'étouffe") == "etouffement"