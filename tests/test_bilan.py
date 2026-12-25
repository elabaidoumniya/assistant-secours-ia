from backend.app.graph import build_graph, new_session_state, run_turn
from backend.app.graph.bilan import OBSERVATIONS, build_bilan
from backend.app.graph.edges import CHOKING_FLOW, FLOWS

PARCOURS_CARDIAQUE = ["ok", "non", "ok", "ok", "non", "ok", "ok", "ok",
                      "non", "non", "ok", "ok", "oui"]


def play(graph, answers):
    state = run_turn(graph, new_session_state("t"))
    for a in answers:
        state = run_turn(graph, state, a)
    return state


def play_etouffement(retriever, clock, answers):
    graph = build_graph(retriever, flow=CHOKING_FLOW, clock=clock)
    state = run_turn(graph, new_session_state("t", "etouffement"))
    for a in answers:
        state = run_turn(graph, state, a)
    return state


def obs(bilan):
    return {o["label"]: o["value"] for o in bilan["observations"]}


def test_chaque_urgence_a_un_bilan():
    assert set(OBSERVATIONS) == set(FLOWS)


def test_bilan_arret_cardiaque_deux_cycles(graph):
    bilan = build_bilan(play(graph, PARCOURS_CARDIAQUE))
    o = obs(bilan)
    assert o["Victime consciente"] == "non" and o["Respiration normale"] == "non"
    assert o["Défibrillateur (DAE)"] == "disponible"
    assert o["Cycles de compressions confirmés"] == "2"
    assert o["Secours arrivés"] == "oui" and bilan["issue"] == "relais_secours"
    assert bilan["heure_debut"] < o["Appel confirmé à"] < o["Compressions demandées à"]


def test_bilan_sans_dae(graph):
    bilan = build_bilan(play(graph, ["ok", "non", "ok", "ok", "non", "non"]))
    o = obs(bilan)
    assert o["Défibrillateur (DAE)"] == "indisponible"
    assert o["Compressions demandées à"] is not None
    assert o["Cycles de compressions confirmés"] == "0"
    assert bilan["statut"] == "en_cours"


def test_bilan_victime_consciente_reste_incomplet(graph):
    bilan = build_bilan(play(graph, ["ok", "oui"]))
    o = obs(bilan)
    assert o["Victime consciente"] == "oui" and bilan["issue"] == "victime_consciente"
    assert o["Respiration normale"] is None
    assert o["Appel confirmé à"] is None
    assert o["Compressions demandées à"] is None


def test_bilan_ignore_les_reponses_incomprises(graph):
    bilan = build_bilan(play(graph, ["ok", "bof", "non"]))
    assert obs(bilan)["Victime consciente"] == "non"


def test_bilan_apres_escalade_ne_devine_rien(graph):
    bilan = build_bilan(play(graph, ["bof", "bof", "bof"]))
    o = obs(bilan)
    assert bilan["statut"] == "escalade" and bilan["motif_escalade"] == "reponses_incomprises"
    assert o["Victime consciente"] is None and o["Défibrillateur (DAE)"] is None


def test_bilan_etouffement_ne_contient_pas_les_champs_cardiaques(retriever, clock):
    answers = ["oui", "non", "ok", "non", "ok", "non", "non", "ok", "non"]
    bilan = build_bilan(play_etouffement(retriever, clock, answers))
    o = obs(bilan)
    assert "Cycles de compressions confirmés" not in o and "Défibrillateur (DAE)" not in o
    assert o["Victime consciente"] == "oui" and o["Toux efficace"] == "non"
    assert o["Séries de claques dans le dos"] == "1"
    assert o["Séries de poussées abdominales"] == "1"
    assert o["Appel confirmé à"] is not None
    assert o["Toujours consciente (dernier contrôle)"] == "non"
    assert bilan["issue"] == "perte_de_connaissance"


def test_bilan_etouffement_resolu_par_la_toux(retriever, clock):
    bilan = build_bilan(play_etouffement(retriever, clock, ["oui", "oui", "oui"]))
    o = obs(bilan)
    assert bilan["issue"] == "desobstruction" and o["Séries de claques dans le dos"] == "0"
    assert o["Appel confirmé à"] is None