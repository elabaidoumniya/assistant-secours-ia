import json
from backend.app.services import intent_classifier as ic


def _faux(reponse):
    return lambda message: reponse


def test_reponse_valide(monkeypatch):
    monkeypatch.setattr(ic, "_appeler_ollama", _faux(json.dumps({"urgence": "hemorragie", "langue": "fr"})))
    assert ic.classify("il saigne beaucoup") == {"urgence": "hemorragie", "langue": "fr"}


def test_etiquette_inventee_donne_inconnu(monkeypatch):
    monkeypatch.setattr(ic, "_appeler_ollama", _faux(json.dumps({"urgence": "faire_un_massage", "langue": "fr"})))
    assert ic.classify("aide")["urgence"] == "inconnu"


def test_json_casse_donne_inconnu(monkeypatch):
    monkeypatch.setattr(ic, "_appeler_ollama", _faux("pas du json"))
    assert ic.classify("aide")["urgence"] == "inconnu"


def test_ollama_en_panne_donne_inconnu(monkeypatch):
    def panne(message):
        raise ConnectionError("ollama injoignable")
    monkeypatch.setattr(ic, "_appeler_ollama", panne)
    assert ic.classify("aide")["urgence"] == "inconnu"


def test_message_vide_sans_appel_ollama(monkeypatch):
    def interdit(message):
        raise AssertionError("ne doit pas etre appele")
    monkeypatch.setattr(ic, "_appeler_ollama", interdit)
    assert ic.classify("   ")["urgence"] == "inconnu"


def test_hemorragie_forte_ne_reste_pas_non_vitale(monkeypatch):
    monkeypatch.setattr(ic, "_appeler_ollama", _faux(json.dumps({"urgence": "non_vital", "langue": "fr"})))
    assert ic.classify("il saigne beaucoup de la jambe") == {"urgence": "hemorragie", "langue": "fr"}


def test_hemorragie_darija_en_lettres_latines(monkeypatch):
    monkeypatch.setattr(ic, "_appeler_ollama", _faux(json.dumps({"urgence": "non_vital", "langue": "darija"})))
    assert ic.classify("dem kaysil bzaf mn rejlo")["urgence"] == "hemorragie"


def test_hemorragie_darija_arabe(monkeypatch):
    monkeypatch.setattr(ic, "_appeler_ollama", _faux(json.dumps({"urgence": "non_vital", "langue": "darija"})))
    assert ic.classify("الدم ما بغاش يوقف")["urgence"] == "hemorragie"


def test_etouffement_darija(monkeypatch):
    monkeypatch.setattr(ic, "_appeler_ollama", _faux(json.dumps({"urgence": "non_vital", "langue": "darija"})))
    assert ic.classify("bnti kat5naq b chi 7lwa")["urgence"] == "etouffement"