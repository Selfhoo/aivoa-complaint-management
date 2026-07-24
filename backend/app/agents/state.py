"""
Shared state schema for the intake and analysis graphs.

`total=False` (all keys optional) because each graph only populates the
subset of keys relevant to its own nodes - the intake graph never touches
`duplicate_matches`, the analysis graph never touches `completeness_score`,
etc. LangGraph merges partial dict returns from each node into this state,
so a node only needs to return the keys it actually computed.
"""
from typing import Any, TypedDict


class ComplaintState(TypedDict, total=False):
    # --- input ---
    raw_text: str
    existing_complaints: list[dict[str, Any]]  # candidate complaints for duplicate check
    complaint_fields: dict[str, Any]           # fields for a complaint already saved to DB

    # --- intake graph output ---
    extracted: dict[str, Any]
    completeness_score: int
    completeness_gaps: list[str]
    clarifying_questions: list[str]
    severity: str
    priority: str
    risk_justification: str
    gated: bool  # True if the graph stopped early at the completeness gate

    # --- analysis graph output ---
    duplicate_matches: list[dict[str, Any]]
    root_cause_suggestions: list[dict[str, Any]]
    capa_recommendations: dict[str, Any]
    ai_summary: str
