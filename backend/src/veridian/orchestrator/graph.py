"""LangGraph StateGraph for the VERIDIAN orchestrator pipeline.

Flow: START → extract → confidence_check → validate → store → is_invoice? → match → finalize → END
                                                               └─ (no) ──→ finalize → END
"""
from langgraph.graph import END, START, StateGraph

from veridian.orchestrator.nodes import (
    confidence_check_node,
    extract_node,
    finalize_node,
    match_node,
    store_node,
    validate_node,
)
from veridian.orchestrator.state import VERIDIANState


def _is_invoice(state: VERIDIANState) -> str:
    """Conditional edge: route to match if invoice, else finalize."""
    if state.get("document_type") == "invoice":
        return "match"
    return "finalize"


def build_graph():
    """Build and compile the VERIDIAN orchestrator graph."""
    graph = StateGraph(VERIDIANState)

    # Add nodes
    graph.add_node("extract", extract_node)
    graph.add_node("confidence_check", confidence_check_node)
    graph.add_node("validate", validate_node)
    graph.add_node("store", store_node)
    graph.add_node("match", match_node)
    graph.add_node("finalize", finalize_node)

    # Edges: linear pipeline
    graph.add_edge(START, "extract")
    graph.add_edge("extract", "confidence_check")
    graph.add_edge("confidence_check", "validate")
    graph.add_edge("validate", "store")

    # Conditional: invoice goes to match, others go to finalize
    graph.add_conditional_edges("store", _is_invoice, {"match": "match", "finalize": "finalize"})
    graph.add_edge("match", "finalize")
    graph.add_edge("finalize", END)

    return graph.compile()
