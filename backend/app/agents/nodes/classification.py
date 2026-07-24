"""Node: classify_risk (bonus feature: AI Risk Classification)."""
from __future__ import annotations

import app.llm.client as llm_client
from app.agents.state import ComplaintState
from app.agents.nodes.common import normalize_enum, format_fields_brief
from app.models import Severity, Priority

CLASSIFICATION_SYSTEM_PROMPT = """You are a pharmacovigilance/QA triage assistant \
for an API & FDF (Active Pharmaceutical Ingredient & Finished Dosage Form) \
manufacturer. Classify the initial severity and priority of a customer \
complaint using this rubric:

SEVERITY
- Critical: any potential patient safety signal - adverse event/reaction, \
suspected contamination or sterility failure, wrong product or wrong label \
dispensed, counterfeit suspicion - or anything that could indicate a \
batch-wide safety risk.
- Major: a genuine product quality defect that could affect efficacy, \
stability or compliance (e.g. dissolution/hardness/friability failure, \
significant labeling error, cross-contamination risk) but with no direct \
safety signal reported.
- Minor: cosmetic, packaging, delivery, or documentation issues with no \
plausible efficacy or safety impact.

PRIORITY (urgency of response, not the same axis as severity)
- High: Critical-severity items, complaints from a Regulatory Authority, or \
anything with a live/ongoing safety signal.
- Medium: Major-severity items, or a large quantity/batch affected.
- Low: Minor-severity items with small, contained impact.

Return ONLY a JSON object:
{
  "severity": "Critical" | "Major" | "Minor",
  "priority": "High" | "Medium" | "Low",
  "justification": string (2-3 sentences citing the specific facts that drove the call)
}"""


def classify_risk(state: ComplaintState) -> dict:
    fields = state.get("complaint_fields") or state.get("extracted", {})
    user_prompt = f"Complaint fields:\n{format_fields_brief(fields)}"

    result = llm_client.generate_json(
        llm_client.get_reasoning_llm(),
        CLASSIFICATION_SYSTEM_PROMPT,
        user_prompt,
    )

    severity = normalize_enum(result.get("severity"), Severity) or Severity.MAJOR.value
    priority = normalize_enum(result.get("priority"), Priority) or Priority.MEDIUM.value

    return {
        "severity": severity,
        "priority": priority,
        "risk_justification": result.get("justification", ""),
    }
