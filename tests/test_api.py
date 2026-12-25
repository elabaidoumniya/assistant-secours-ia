import pytest
from fastapi.testclient import TestClient

from backend.app.main import app, get_store
from backend.app.sessions import SessionStore

PARCOURS_COMPLET = ["ok", "non", "ok", "ok", "non", "ok", "ok", "ok",
                    "non", "non", "ok", "ok", "oui"]


@pytest.fixture
def client(retriever, clock):
    store = SessionStore(retriever=retriever, clock=clock)
    app.dependency_overrides[get_store] = lambda: store
    yield TestClient(app)
    app.dependency_overrides.clear()


def start(client, **body):
    response = client.post("/api/session/start", json=body)
    assert response.status_code == 200
    return response.json()


def send(client, session_id, answer):
    return client.post("/api/chat/message", json={"session_id": session_id, "answer": answer})


def observations(data):
    return {o["label"]: o["value"] for o in data["paramedic_report"]["observations"]}


def test_health(client):
    assert client.get("/api/health").json() == {"status": "ok"}


def test_start_renvoie_la_premiere_consigne(client):
    data = start(client)
    assert data["session_id"] and data["intent"] == "arret_cardiaque"
    assert data["step_kind"] == "action" and data["status"] == "en_cours"
    assert "zone est sûre" in data["step_text"]


def test_start_conserve_le_gps(client):
    data = start(client, gps_data={"latitude": 33.57, "longitude": -7.59})
    assert data["gps_data"]["latitude"] == 33.57


def test_gps_invalide_refuse(client):
    response = client.post("/api/session/start",
                           json={"gps_data": {"latitude": 200, "longitude": 0}})
    assert response.status_code == 422


def test_urgence_inconnue_refusee(client):
    assert client.post("/api/session/start", json={"urgence_type": "inconnue"}).status_code == 422


def test_parcours_complet_jusqu_au_relais(client):
    sid = start(client)["session_id"]
    for answer in PARCOURS_COMPLET:
        data = send(client, sid, answer).json()
    assert data["status"] == "termine" and data["outcome"] == "relais_secours"
    o = observations(data)
    assert o["Victime consciente"] == "non" and o["Cycles de compressions confirmés"] == "2"


def test_reponse_non_comprise_renvoie_un_message_d_aide(client):
    data = start(client)
    again = send(client, data["session_id"], "incertain").json()
    assert "Je n'ai pas compris" in again["notice"]
    assert again["step_text"] == data["step_text"]


def test_reponse_invalide_refusee(client):
    sid = start(client)["session_id"]
    assert send(client, sid, "peut-etre").status_code == 422


def test_session_inconnue(client):
    assert send(client, "inconnue", "ok").status_code == 404
    assert client.get("/api/report/summary", params={"session_id": "inconnue"}).status_code == 404


def test_bilan_en_cours_de_session(client):
    sid = start(client)["session_id"]
    send(client, sid, "ok")
    send(client, sid, "non")
    data = client.get("/api/report/summary", params={"session_id": sid}).json()
    assert data["status"] == "en_cours"
    assert observations(data)["Victime consciente"] == "non"


def test_session_terminee_ne_change_plus(client):
    sid = start(client)["session_id"]
    for answer in ["ok", "oui"]:                  # victime consciente : fin
        data = send(client, sid, answer).json()
    assert data["status"] == "termine"
    assert send(client, sid, "ok").json()["status"] == "termine"


def test_etape_dae_est_ignorable(client):
    data = start(client)
    assert data["skippable"] is False
    for answer in ["ok", "non", "ok", "ok", "non"]:
        data = send(client, data["session_id"], answer).json()
    assert data["skippable"] is True


def test_etouffement_via_l_api(client):
    data = start(client, urgence_type="etouffement")
    assert data["intent"] == "etouffement" and "étouffez" in data["step_text"]
    for answer in ["oui", "oui", "oui"]:
        data = send(client, data["session_id"], answer).json()
    assert data["status"] == "termine" and data["outcome"] == "desobstruction"
    assert "Cycles de compressions confirmés" not in observations(data)