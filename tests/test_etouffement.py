import pytest

from backend.app.graph import build_graph, new_session_state, run_turn
from backend.app.graph.edges import CHOKING_FLOW, FLOWS, validate_flow
from knowledge_base.ingestion.chunker import chunk_directory


def play(retriever, clock, answers):
    graph = build_graph(retriever, flow=CHOKING_FLOW, clock=clock)
    state = run_turn(graph, new_session_state("t", "etouffement"))
    for answer in answers:
        state = run_turn(graph, state, answer)
    return state


def test_parcours_etouffement_enregistre_et_valide():
    assert FLOWS["etouffement"] is CHOKING_FLOW
    validate_flow(CHOKING_FLOW)


def test_protocole_etouffement_est_atomique_et_complet():
    chunks = [c for c in chunk_directory("data/protocoles") if c.urgence_type == "etouffement"]
    assert [c.step_order for c in chunks] == list(range(1, 13))


def test_premiere_consigne(retriever, clock):
    state = play(retriever, clock, [])
    assert state["current_step"] == 1 and state["step_kind"] == "question"
    assert "étouffez" in state["step_text"]


def test_toux_efficace_puis_objet_sorti(retriever, clock):
    state = play(retriever, clock, ["oui", "oui", "oui"])
    assert state["status"] == "termine" and state["outcome"] == "desobstruction"


def test_claques_dans_le_dos_suffisent(retriever, clock):
    state = play(retriever, clock, ["oui", "non", "ok", "oui"])
    assert state["outcome"] == "desobstruction"


def test_poussees_abdominales_apres_les_claques(retriever, clock):
    state = play(retriever, clock, ["oui", "non", "ok", "non", "ok", "oui"])
    assert state["outcome"] == "desobstruction"


def test_appel_puis_perte_de_connaissance(retriever, clock):
    state = play(retriever, clock, ["oui", "non", "ok", "non", "ok", "non", "non", "ok", "non"])
    assert state["status"] == "termine" and state["outcome"] == "perte_de_connaissance"


def test_appel_deja_fait_reprend_le_cycle(retriever, clock):
    state = play(retriever, clock, ["oui", "non", "ok", "non", "ok", "non", "oui", "oui"])
    assert state["current_step"] == 4 and state["status"] == "en_cours"


def test_victime_inconsciente_des_le_depart(retriever, clock):
    state = play(retriever, clock, ["non"])
    assert state["outcome"] == "perte_de_connaissance"


def test_toux_non_resolue_revient_a_l_evaluation(retriever, clock):
    state = play(retriever, clock, ["oui", "oui", "non"])
    assert state["current_step"] == 2