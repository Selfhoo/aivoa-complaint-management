"""Nodes: detect_duplicates, suggest_root_cause, recommend_capa, generate_summary.

These run as the `analysis_graph`, on a complaint that has already been saved
(see routers/complaints.py -> POST /complaints/{id}/analyze). They're
sequential and each downstream node can see the upstream ones' output in
state, which is why recommend_capa can reference root_cause_suggestions and
generate_summary can reference all three.
"""
from __future__ import annotations

from langchain_core.messages import SystemMessage, HumanMessage

import app.llm.client as llm_client
from app.agents.state import ComplaintState
from app.agents.nodes.common import ROOT_CAUSE_CATEGORIES, format_fields_brief

# ---------------------------------------------------------------------------
# Duplicate Complaint Detection
# ---------------------------------------------------------------------------
DUPLICATE_SYSTEM_PROMPT = """You are checking a new pharmaceutical customer \
complaint against a short list of past complaints to spot likely duplicates \
or closely related reports (e.g. the same underlying batch defect reported \
by two different customers/distributors).

Return ONLY a JSON array (empty array if there are no plausible matches). \
Each item:
{
  "complaint_id": integer (copy from the candidate list),
  "complaint_number": string (copy from the candidate list),
  "confidence": "High" | "Medium" | "Low",
  "reason": string (1-2 sentences: what specifically overlaps - same batch, \
same defect type, same product + timeframe, etc.)
}
Only include a candidate if there's a real, specific overlap - matching \
product alone is NOT enough grounds for a match; do not guess."""


def detect_duplicates(state: ComplaintState) -> dict:
    candidates = state.get("existing_complaints") or []
    if not candidates:
        return {"duplicate_matches": []}

    fields = state.get("complaint_fields", {})
    candidate_lines = []
    for c in candidates:
        candidate_lines.append(
            f"- id={c.get('id')}, complaint_number={c.get('complaint_number')}, "
            f"product={c.get('product_name')}, batch={c.get('batch_lot_number')}, "
            f"date={c.get('complaint_date')}, description=\"{(c.get('description') or '')[:280]}\""
        )

    user_prompt = (
        f"New complaint:\n{format_fields_brief(fields)}\n\n"
        f"Candidate past complaints:\n" + "\n".join(candidate_lines)
    )

    matches = llm_client.generate_json(
        llm_client.get_fast_llm(),
        DUPLICATE_SYSTEM_PROMPT,
        user_prompt,
    )
    if isinstance(matches, dict):
        matches = matches.get("matches", []) or matches.get("duplicates", []) or []
    return {"duplicate_matches": matches}


# ---------------------------------------------------------------------------
# Root Cause Recommendation
# ---------------------------------------------------------------------------
ROOT_CAUSE_SYSTEM_PROMPT = f"""You are a QA investigator suggesting probable \
root cause categories for a pharmaceutical customer complaint, to help focus \
the formal investigation (this is a suggestion for the investigator, not a \
final determination).

Standard categories to choose from:
{chr(10).join(f"- {c}" for c in ROOT_CAUSE_CATEGORIES)}

Return ONLY a JSON array of 1-3 items, ordered most-to-least likely:
{{
  "category": one of the categories above (copy exactly),
  "reasoning": string (1-2 sentences grounded in the specific complaint facts),
  "confidence": "High" | "Medium" | "Low"
}}
If the complaint simply doesn't contain enough information, return a single \
item with category "Undetermined - Insufficient Information"."""


def suggest_root_cause(state: ComplaintState) -> dict:
    fields = state.get("complaint_fields", {})
    user_prompt = f"Complaint fields:\n{format_fields_brief(fields)}"

    suggestions = llm_client.generate_json(
        llm_client.get_reasoning_llm(),
        ROOT_CAUSE_SYSTEM_PROMPT,
        user_prompt,
    )
    if isinstance(suggestions, dict):
        suggestions = suggestions.get("suggestions", []) or []
    return {"root_cause_suggestions": suggestions}


# ---------------------------------------------------------------------------
# CAPA Recommendation
# ---------------------------------------------------------------------------
CAPA_SYSTEM_PROMPT = """You are drafting a first-pass CAPA (Corrective and \
Preventive Action) recommendation for a pharmaceutical QA reviewer to refine, \
based on a complaint and its likely root cause(s).

Return ONLY a JSON object:
{
  "corrective_actions": [array of 1-3 short, concrete immediate/containment \
actions - e.g. quarantine, batch recall assessment, retesting],
  "preventive_actions": [array of 1-3 short, concrete systemic actions to \
stop recurrence - e.g. process/equipment change, retraining, spec review],
  "recommended_owner": string (the department best placed to own this - e.g. \
"Production", "Quality Control", "Quality Assurance", "Warehouse & Logistics", \
"Regulatory Affairs"),
  "notes": string (1 sentence on anything the human reviewer should double-check)
}"""


def recommend_capa(state: ComplaintState) -> dict:
    fields = state.get("complaint_fields", {})
    root_causes = state.get("root_cause_suggestions", [])
    root_cause_text = (
        "\n".join(f"- {rc.get('category')}: {rc.get('reasoning')}" for rc in root_causes)
        or "(none identified)"
    )
    user_prompt = (
        f"Complaint fields:\n{format_fields_brief(fields)}\n\n"
        f"Likely root cause(s):\n{root_cause_text}"
    )

    capa = llm_client.generate_json(
        llm_client.get_reasoning_llm(),
        CAPA_SYSTEM_PROMPT,
        user_prompt,
    )
    return {"capa_recommendations": capa}


# ---------------------------------------------------------------------------
# Complaint Summary
# ---------------------------------------------------------------------------
SUMMARY_SYSTEM_PROMPT = """You write short, neutral executive summaries of \
pharmaceutical customer complaints for a QA management review / complaint \
trending report. Write 3-5 plain-language sentences covering: what happened, \
the product/batch involved, the AI's severity read and why, and the current \
investigation status (root cause lead and recommended next step). Do not use \
JSON, markdown, or headers - just the summary paragraph itself."""


def generate_summary(state: ComplaintState) -> dict:
    fields = state.get("complaint_fields", {})
    root_causes = state.get("root_cause_suggestions", [])
    capa = state.get("capa_recommendations", {})
    duplicates = state.get("duplicate_matches", [])

    context_bits = [f"Complaint fields:\n{format_fields_brief(fields)}"]
    if root_causes:
        context_bits.append(
            "Likely root cause(s): "
            + "; ".join(rc.get("category", "") for rc in root_causes)
        )
    if capa:
        context_bits.append(
            "Recommended corrective actions: "
            + "; ".join(capa.get("corrective_actions", []))
        )
    if duplicates:
        context_bits.append(f"{len(duplicates)} potentially related complaint(s) found.")

    user_prompt = "\n\n".join(context_bits)

    response = llm_client.get_fast_llm().invoke(
        [SystemMessage(content=SUMMARY_SYSTEM_PROMPT), HumanMessage(content=user_prompt)]
    )
    text = response.content if isinstance(response.content, str) else str(response.content)
    return {"ai_summary": text.strip()}
