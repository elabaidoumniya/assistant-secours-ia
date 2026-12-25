from backend.app.graph import new_session_state, run_turn
from backend.app.graph.bilan import build_bilan


def play(graph, answers):
    state = run_turn(graph, new_session_state("t"))
    for a in answers:
        state = run_turn(graph, state, a)
    return state


def test_bilan_scenario_complet_deux_cycles(graph):
    bilan = build_bilan(play(graph, ["ok", "non", "ok", "ok", "non", "ok", "ok", "ok",
                                     "non", "non", "ok", "ok", "oui"]))
    assert bilan["conscient"] == "non" and bilan["respiration_normale"] == "non"
    assert bilan["dae"] == "disponible"
    assert bilan["cycles_compressions_confirmes"] == 2
    assert bilan["secours_arrives"] == "oui" and bilan["issue"] == "relais_secours"
    assert bilan["heure_debut"] < bilan["appel_confirme_a"] < bilan["compressions_demandees_a"]


def test_bilan_sans_dae(graph):
    bilan = build_bilan(play(graph, ["ok", "non", "ok", "ok", "non", "non"]))
    assert bilan["dae"] == "indisponible"
    assert bilan["compressions_demandees_a"] is not None
    assert bilan["cycles_compressions_confirmes"] == 0
    assert bilan["statut"] == "en_cours"


def test_bilan_victime_consciente_reste_incomplet(graph):
    bilan = build_bilan(play(graph, ["ok", "oui"]))
    assert bilan["conscient"] == "oui" and bilan["issue"] == "victime_consciente"
    assert bilan["respiration_normale"] is None
    assert bilan["appel_confirme_a"] is None
    assert bilan["compressions_demandees_a"] is None


def test_bilan_ignore_les_reponses_incomprises(graph):
    bilan = build_bilan(play(graph, ["ok", "bof", "non"]))
    assert bilan["conscient"] == "non"


def test_bilan_apres_escalade_ne_devine_rien(graph):
    bilan = build_bilan(play(graph, ["bof", "bof", "bof"]))
    assert bilan["statut"] == "escalade"
    assert bilan["motif_escalade"] == "reponses_incomprises"
    assert bilan["conscient"] is None and bilan["dae"] is None