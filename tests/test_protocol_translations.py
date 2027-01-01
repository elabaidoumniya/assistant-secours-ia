import re

import pytest
from fastapi.testclient import TestClient

from backend.app.graph.edges import FLOWS
from backend.app.main import app, get_store
from backend.app.protocol_translations import STEP_TRANSLATIONS
from backend.app.sessions import SessionStore

ARABIC_RE = re.compile(r"[\u0600-\u06FF]")


@pytest.fixture
def client(retriever, clock):
    store = SessionStore(retriever=retriever, clock=clock)
    app.dependency_overrides[get_store] = lambda: store
    yield TestClient(app)
    app.dependency_overrides.clear()


def test_toutes_les_etapes_ont_des_traductions_arabe_et_darija():
    for urgence, flow in FLOWS.items():
        for locale in ("ar", "darija"):
            table = STEP_TRANSLATIONS[urgence][locale]
            assert set(table.keys()) == set(flow.keys())
            for order, text in table.items():
                assert text.strip(), f"Texte vide pour {urgence}/{locale}/{order}"
                assert ARABIC_RE.search(text), f"Pas de script arabe pour {urgence}/{locale}/{order}"


@pytest.mark.parametrize("locale,extrait", [
    ("ar", "المكان آمن"),
    ("darija", "البلاصة آمنة"),
    ("fr", "zone est sûre"),
])
def test_api_session_start_retourne_la_consigne_dans_la_langue_choisie(client, locale, extrait):
    rep = client.post("/api/session/start", json={"urgence_type": "arret_cardiaque", "locale": locale})
    assert rep.status_code == 200
    body = rep.json()
    assert extrait in body["step_text"]


def test_api_chat_message_conserve_la_langue_darija(client):
    sid = client.post(
        "/api/session/start",
        json={"urgence_type": "arret_cardiaque", "locale": "darija"},
    ).json()["session_id"]

    step2 = client.post("/api/chat/message", json={"session_id": sid, "answer": "ok"}).json()
    assert "واش كتسمعني" in step2["step_text"]

    retry = client.post("/api/chat/message", json={"session_id": sid, "answer": "incertain"}).json()
    assert "ما فهمتش" in retry["notice"]


def test_api_etouffement_en_arabe(client):
    rep = client.post("/api/session/start", json={"urgence_type": "etouffement", "locale": "ar"})
    assert rep.status_code == 200
    assert "هل تختنق" in rep.json()["step_text"]
