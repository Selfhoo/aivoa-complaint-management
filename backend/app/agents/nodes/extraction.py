"""Nodes: extract_fields, check_completeness."""
from __future__ import annotations

import app.llm.client as llm_client
from app.agents.state import ComplaintState
from app.agents.nodes.common import normalize_enum, format_fields_brief
from app.models import ComplaintSource, ComplaintType

EXTRACTION_SYSTEM_PROMPT = """You are a data-entry assistant for a pharmaceutical \
manufacturer's Customer Complaint module (part of a Quality Management System \
covering API and FDF manufacturing). Extract structured fields from the \
complaint text a user pastes or uploads (often a distributor/customer email \
or a formal complaint letter).

Return ONLY a single JSON object with exactly these keys (use null for any \
field that is genuinely not stated in the text - never invent a value):

{
  "complaint_source": one of ["Email","Phone","Customer Portal","Distributor / Wholesaler","Regulatory Authority","Sales Representative","Other"] or null,
  "customer_name": string or null,
  "product_name": string or null,
  "product_strength_grade": string or null (e.g. "500mg Tablet", "10mg/mL Injection"),
  "batch_lot_number": string or null,
  "manufacturing_date": "YYYY-MM-DD" or null,
  "expiry_date": "YYYY-MM-DD" or null,
  "quantity_affected": number or null,
  "quantity_unit": string or null (e.g. "kg", "cartons", "tablets", "units"),
  "complaint_type": one of ["Product Quality Defect","Packaging / Labeling Defect","Adverse Event / Reaction","Documentation Discrepancy","Delivery / Logistics Issue","Counterfeit / Tampering Suspicion","Other"] or null,
  "complaint_date": "YYYY-MM-DD" or null (date the complaint was raised/reported, not necessarily today),
  "description": string or null (a clear, neutral 2-4 sentence account of what happened, in your own words, preserving all specific facts - batch numbers, quantities, dates, symptoms)
}

If a date is given only as month/year (e.g. "March 2025"), use the first of \
that month. Only output the JSON object, nothing else."""


def extract_fields(state: ComplaintState) -> dict:
    raw_text = state["raw_text"]
    user_prompt = f"Complaint text:\n\n{raw_text}"

    data = llm_client.generate_json(
        llm_client.get_fast_llm(),
        EXTRACTION_SYSTEM_PROMPT,
        user_prompt,
    )

    data["complaint_source"] = normalize_enum(data.get("complaint_source"), ComplaintSource)
    data["complaint_type"] = normalize_enum(data.get("complaint_type"), ComplaintType)

    return {"extracted": data}


REQUIRED_FIELDS = [
    ("complaint_source", "Complaint source"),
    ("customer_name", "Customer / reporter name"),
    ("product_name", "Product name"),
    ("batch_lot_number", "Batch / lot number"),
    ("complaint_type", "Complaint type"),
    ("complaint_date", "Complaint date"),
    ("description", "Complaint description"),
]

COMPLETENESS_SYSTEM_PROMPT = """You are a QA reviewer's assistant checking whether \
a pharmaceutical customer complaint has enough narrative detail to begin an \
investigation (this is separate from checking whether form fields are filled in - \
you're judging the *quality* of the description itself).

Given the extracted fields and the missing-required-fields list already \
computed by the system, return ONLY a JSON object:

{
  "narrative_score": integer 0-100 (100 = description clearly covers what \
happened, when/where it was noticed, and the scale of impact; lower if vague),
  "narrative_gaps": [array of short strings describing what's missing from \
the narrative itself, e.g. "No mention of when the defect was noticed"],
  "clarifying_questions": [array of 2-5 short, specific questions a QA \
reviewer could send back to the reporter to close the biggest gaps, \
covering both missing required fields and narrative gaps - phrase them as \
questions to the reporter, not instructions to the system]
}"""


def check_completeness(state: ComplaintState) -> dict:
    extracted = state.get("extracted", {})
    missing = [label for key, label in REQUIRED_FIELDS if not extracted.get(key)]
    rule_score = round(100 * (len(REQUIRED_FIELDS) - len(missing)) / len(REQUIRED_FIELDS))

    description = extracted.get("description")
    if not description:
        # Nothing to assess narratively - the missing description IS the gap.
        gaps = missing if missing else ["Complaint description is empty"]
        questions = [
            "Could you describe, in your own words, exactly what was observed "
            "and when it was first noticed?"
        ]
        return {
            "completeness_score": rule_score,
            "completeness_gaps": gaps,
            "clarifying_questions": questions,
        }

    user_prompt = (
        f"Extracted fields:\n{format_fields_brief(extracted)}\n\n"
        f"Fields the system already flagged as missing: {missing or 'none'}\n\n"
        f"Full description text:\n{description}"
    )
    result = llm_client.generate_json(
        llm_client.get_fast_llm(),
        COMPLETENESS_SYSTEM_PROMPT,
        user_prompt,
    )

    narrative_score = int(result.get("narrative_score", 50))
    overall_score = round(0.7 * rule_score + 0.3 * narrative_score)
    gaps = missing + list(result.get("narrative_gaps", []))

    return {
        "completeness_score": overall_score,
        "completeness_gaps": gaps,
        "clarifying_questions": list(result.get("clarifying_questions", [])),
    }
