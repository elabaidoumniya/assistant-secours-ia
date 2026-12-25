from pathlib import Path

from knowledge_base.ingestion.chunker import chunk_protocol_text
from backend.app.graph import build_graph, new_session_state, run_turn
from backend.app.graph.nodes import ESCALATION_TEXT, RETRY_NOTICES                # adapte

PROTOCOLE = Path("data/protocoles/arret_cardiaque_adulte.md")       # adapte


class FakeRetriever:
    def __init__(self, drop=()):
        chunks = chunk_protocol_text(PROTOCOLE.read_text(encoding="utf-8"))
        self.by = {(c.urgence_type, c.age_group, c.step_order): c.payload()
                   for c in chunks if c.step_order not in drop}

    def get_step(self, urgence_type, age_group, step_order):
        return self.by.get((urgence_type, age_group, step_order))


def play(answers, drop=()):
    graph = build_graph(FakeRetriever(drop))
    state = run_turn(graph, new_session_state("t"))
    for a in answers:
        state = run_turn(graph, state, a)
    return state


def test_cycle_complet_puis_reprise_a_l_etape_7():
    # 1 ok, 2 non, 3 ok, 4 ok, 5 non, 6 ok, 7 ok, 8 ok, 9 non, 13 non -> retour à 7
    state = play(["ok", "non", "ok", "ok", "non", "ok", "ok", "ok", "non", "non"])
    assert state["current_step"] == 7 and state["status"] == "en_cours"


def test_non_au_dae_passe_a_la_suite():
    state = play(["ok", "non", "ok", "ok", "non", "non"])   # arrive à 6, puis « non »
    assert state["current_step"] == 7 and state["status"] == "en_cours"


def test_non_a_une_action_obligatoire_est_repete():
    state = play(["non"])                                    # étape 1 non « skippable »
    assert state["current_step"] == 1 and state["notice"] == RETRY_NOTICES["action"]


def test_secours_arrives_mene_au_relais():
    state = play(["ok", "non", "ok", "ok", "non", "ok", "ok", "ok", "oui"])
    assert state["status"] == "termine" and state["outcome"] == "relais_secours"


def test_respiration_reprise_mene_a_la_pls():
    state = play(["ok", "non", "ok", "ok", "non", "ok", "ok", "ok", "non", "oui"])
    assert state["status"] == "termine" and state["outcome"] == "respire_normalement"


def test_escalade_apres_trop_de_reponses_incomprises():
    state = play(["bof", "bof", "bof"])
    assert state["status"] == "escalade" and state["step_text"] == ESCALATION_TEXT
    assert "continuez-les" in state["step_text"]


def test_etape_absente_dans_qdrant_escalade():
    state = play([], drop={1})
    assert state["status"] == "escalade" and state["escalation_reason"] == "etape_introuvable"