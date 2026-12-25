"""Assemblage du graphe LangGraph du scénario pilote."""
from __future__ import annotations

from datetime import datetime
from typing import Callable, Optional

from langgraph.graph import END, StateGraph

from .edges import (CARDIAC_ARREST_FLOW, ROUTES_AFTER_ADVANCE, ROUTES_AFTER_FETCH,
                    FlowStep, route_after_advance, route_after_fetch, validate_flow)
from .nodes import AgentNodes, StepRetriever, utcnow
from .state import GraphState


def build_graph(retriever: StepRetriever, flow: dict[int, FlowStep] = CARDIAC_ARREST_FLOW,
                clock: Callable[[], datetime] = utcnow):
    validate_flow(flow)
    nodes = AgentNodes(retriever, flow, clock)
    g = StateGraph(GraphState)
    g.add_node("advance", nodes.advance)
    g.add_node("fetch_step", nodes.fetch_step)
    g.add_node("finish", nodes.finish)
    g.add_node("escalate", nodes.escalate)
    g.set_entry_point("advance")
    g.add_conditional_edges("advance", route_after_advance, ROUTES_AFTER_ADVANCE)
    g.add_conditional_edges("fetch_step", route_after_fetch, ROUTES_AFTER_FETCH)
    g.add_edge("finish", END)
    g.add_edge("escalate", END)
    return g.compile()


def run_turn(graph, state: GraphState, answer: Optional[str] = None) -> GraphState:
    """Un tour : l'API appelle ceci à chaque message et conserve l'état renvoyé."""
    return graph.invoke({**state, "user_answer": answer})