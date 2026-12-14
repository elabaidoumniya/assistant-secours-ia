import pytest

from backend.app.graph import build_graph, new_session_state, run_turn
from backend.app.graph.edges import CARDIAC_ARREST_FLOW, FlowStep, validate_flow
from backend.app.graph.nodes import ESCALATION_TEXT


def play(graph, answers):
    state = run_turn(graph, new_session_state("s1"))
    for a in answers:
        state = run_turn(graph, state, a)
    return state


def test_first_turn_gives_one_short_instruction(graph):
    state = run_turn(graph, new_session_state("s1"))
    assert state["current_step"] == 1 and state["step_kind"] == "action" and state["status"] == "en_cours"


def test_full_cardiac_arrest_path(graph, retriever):
    # sécurité, inconsciente, appel, voies aériennes, ne respire pas, DAE, compressions, insufflations,
    # puis un cycle supplémentaire avant l'arrivée des secours
    state = play(graph, ["ok", "non", "ok", "ok", "non", "ok", "ok", "ok", "non", "non", "ok", "ok", "oui"])
    assert state["status"] == "termine" and state["outcome"] == "relais_secours"
    assert state["current_step"] == 12
    tags = [h["tag"] for h in state["history"]]
    assert tags.count("rcp_compressions") == 2  # deux cycles 30:2
    # Le texte affiché est exactement celui de la base : jamais reformulé.
    assert state["step_text"] == retriever.get_step("arret_cardiaque", "adulte", 12)["text"]


def test_conscious_victim_ends_early(graph):
    state = play(graph, ["ok", "oui"])
    assert state["status"] == "termine" and state["outcome"] == "victime_consciente"


def test_breathing_victim_goes_to_recovery_position(graph):
    state = play(graph, ["ok", "non", "ok", "ok", "oui"])
    assert state["outcome"] == "respire_normalement" and state["current_step"] == 11


def test_unclear_answer_repeats_same_step(graph):
    state = play(graph, ["incertain"])
    assert state["current_step"] == 1 and state["retries"] == 1


def test_wrong_answer_type_for_step_is_not_accepted(graph):
    state = play(graph, ["ok", "ok"])   # « ok » à une question oui/non
    assert state["current_step"] == 2 and state["retries"] == 1


def test_too_many_unclear_answers_escalate(graph):
    state = play(graph, ["incertain"] * 3)
    assert state["status"] == "escalade" and state["step_text"] == ESCALATION_TEXT


def test_missing_step_never_improvises():
    class Empty:
        def get_step(self, *args):
            return None

    state = run_turn(build_graph(Empty()), new_session_state("s2"))
    assert state["status"] == "escalade" and state["escalation_reason"] == "etape_introuvable"


def test_terminal_state_ignores_further_answers(graph):
    state = play(graph, ["ok", "oui"])
    again = run_turn(graph, state, "non")
    assert again["status"] == "termine" and again["current_step"] == state["current_step"]


def test_invalid_flow_is_rejected():
    with pytest.raises(ValueError):
        validate_flow({1: FlowStep("action", next=5)})
    validate_flow(CARDIAC_ARREST_FLOW)