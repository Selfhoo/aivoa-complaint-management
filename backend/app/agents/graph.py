"""
The two main LangGraph pipelines.

intake_graph  (runs while the QA reviewer is still filling in the form):
    START -> extract_fields -> check_completeness -> [gate] -> classify_risk -> END
                                                    \\-> END directly if the
                                                        completeness score is
                                                        below the configured
                                                        threshold - there's
                                                        no point guessing a
                                                        severity from data
                                                        that's mostly missing.

analysis_graph  (runs once a complaint is saved, via POST /complaints/{id}/analyze):
    START -> detect_duplicates -> suggest_root_cause -> recommend_capa -> generate_summary -> END
    Sequential rather than fan-out/parallel on purpose for this scope: CAPA
    recommendation genuinely depends on root_cause_suggestions being in
    state already, and keeping one clear linear order makes the pipeline
    easy to reason about and explain. Parallelising duplicate_check /
    root_cause (they don't depend on each other) is a reasonable next step -
    see README "Possible extensions".

Both graphs share the same ComplaintState schema (see agents/state.py) even
though each only touches part of it - that's deliberate, it keeps everything
that ends up on the Complaint row describable by one schema.
"""
from typing import Literal

from langgraph.graph import StateGraph, START, END

from app.agents.state import ComplaintState
from app.agents.nodes import (
    extract_fields,
    check_completeness,
    classify_risk,
    detect_duplicates,
    suggest_root_cause,
    recommend_capa,
    generate_summary,
)
from app.config import settings


def _route_after_completeness(state: ComplaintState) -> Literal["classify_risk", "__end__"]:
    if state.get("completeness_score", 0) < settings.COMPLETENESS_GATE_THRESHOLD:
        return "__end__"
    return "classify_risk"


def build_intake_graph():
    builder = StateGraph(ComplaintState)
    builder.add_node("extract_fields", extract_fields)
    builder.add_node("check_completeness", check_completeness)
    builder.add_node("classify_risk", classify_risk)

    builder.add_edge(START, "extract_fields")
    builder.add_edge("extract_fields", "check_completeness")
    builder.add_conditional_edges(
        "check_completeness",
        _route_after_completeness,
        {"classify_risk": "classify_risk", "__end__": END},
    )
    builder.add_edge("classify_risk", END)
    return builder.compile()


def build_analysis_graph():
    builder = StateGraph(ComplaintState)
    builder.add_node("detect_duplicates", detect_duplicates)
    builder.add_node("suggest_root_cause", suggest_root_cause)
    builder.add_node("recommend_capa", recommend_capa)
    builder.add_node("generate_summary", generate_summary)

    builder.add_edge(START, "detect_duplicates")
    builder.add_edge("detect_duplicates", "suggest_root_cause")
    builder.add_edge("suggest_root_cause", "recommend_capa")
    builder.add_edge("recommend_capa", "generate_summary")
    builder.add_edge("generate_summary", END)
    return builder.compile()


# Compiled once at import time and reused across requests.
intake_graph = build_intake_graph()
analysis_graph = build_analysis_graph()
