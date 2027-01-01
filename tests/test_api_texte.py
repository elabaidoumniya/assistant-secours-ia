"""Route de texte libre, avec des modules de compréhension simulés."""
import pytest
from fastapi.testclient import TestClient

from backend.app.main import app, get_store
from backend.app.nlu import get_classifieur, get_interpreteur
from backend.app.sessions import SessionStore


@pytest.fixture
def client(retriever, clock):
    store = SessionStore(retriever=retriever, clock=clock)
    app.dependency_overrides[get_store] = lambda: store
    yield TestClient(app)
    app.dependency_overrides.clear()


def simuler(urgence=None, reponse=None):
    app.dependency_overrides[get_classifieur] = lambda: (lambda message: urgence)
    app.dependency_overrides[get_interpreteur] = lambda: (lambda message, question: reponse)


def envoyer(client, message="bonjour", **body):
    return client.post("/api/chat/text", json={"message": message, **body})


def demarrer(client):
    return client.post("/api/session/start", json={}).json()


def test_le_message_choisit_l_urgence(client):
    simuler(urgence="etouffement")
    data = envoyer(client, "il s'étouffe").json()
    assert data["intent"] == "etouffement" and data["status"] == "en_cours"


def test_urgence_non_comprise_renvoie_aux_boutons(client):
    simuler(urgence=None)
    response = envoyer(client)
    assert response.status_code == 422 and "boutons" in response.json()["detail"]


def test_reponse_comprise_fait_avancer(client):
    debut = demarrer(client)
    simuler(reponse="ok")
    data = envoyer(client, "c'est fait", session_id=debut["session_id"]).json()
    assert data["step_text"] != debut["step_text"]


@pytest.mark.parametrize("reponse", [None, "oui", "n'importe quoi"])
def test_reponse_inutilisable_n_avance_pas(client, reponse):
    debut = demarrer(client)          # première étape : une action, « oui » refusé
    simuler(reponse=reponse)
    data = envoyer(client, session_id=debut["session_id"]).json()
    assert data["step_text"] == debut["step_text"]
    assert "boutons" in data["notice"]


def test_panne_du_modele_n_avance_pas(client):
    debut = demarrer(client)

    def en_panne(message, question):
        raise ConnectionError("LLM arrêté")

    app.dependency_overrides[get_interpreteur] = lambda: en_panne
    response = envoyer(client, session_id=debut["session_id"])
    assert response.status_code == 200
    assert response.json()["step_text"] == debut["step_text"]


def test_session_inconnue(client):
    assert envoyer(client, session_id="inconnue").status_code == 404


def test_message_vide_refuse(client):
    assert envoyer(client, "   ").status_code == 422