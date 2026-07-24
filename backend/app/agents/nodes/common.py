"""Shared helpers used by more than one node."""
from __future__ import annotations

from typing import Any, Type
import enum


def normalize_enum(value: Any, enum_cls: Type[enum.Enum]) -> str | None:
    """Best-effort match of a free-text LLM answer onto a canonical enum value.

    Groq models (especially the smaller ones) are good but not perfect at
    sticking to an exact allowed-values list. Rather than let a near-miss
    string (e.g. "email" instead of "Email", or "Adverse event") blow up
    Pydantic validation, we match case-insensitively and fall back to None
    (leaving the field for a human reviewer to set) instead of guessing.
    """
    if not value or not isinstance(value, str):
        return None
    value_clean = value.strip().lower()
    for member in enum_cls:
        if member.value.strip().lower() == value_clean:
            return member.value
    # loose contains-match as a second attempt (e.g. "adverse event / reaction (rash)")
    for member in enum_cls:
        if member.value.strip().lower() in value_clean or value_clean in member.value.strip().lower():
            return member.value
    return None


# Standard-ish root cause categories for API/FDF pharmaceutical manufacturing
# complaints. Grounded in common QMS complaint-handling practice rather than
# any single company's SOP.
ROOT_CAUSE_CATEGORIES = [
    "Manufacturing Process Deviation",
    "Raw Material / Component Quality",
    "Equipment Malfunction",
    "Packaging / Labeling Defect",
    "Human Error / Training Gap",
    "Storage & Transportation Deviation",
    "Analytical / Testing Discrepancy",
    "Design / Formulation Issue",
    "Customer Handling, Storage or Usage Error",
    "Counterfeit / Tampering Suspicion",
    "Undetermined - Insufficient Information",
]


def format_fields_brief(fields: dict) -> str:
    """Render complaint fields as a compact labeled block for prompts."""
    labels = {
        "complaint_source": "Complaint source",
        "customer_name": "Customer / reporter",
        "product_name": "Product",
        "product_strength_grade": "Strength / grade",
        "batch_lot_number": "Batch / lot number",
        "manufacturing_date": "Manufacturing date",
        "expiry_date": "Expiry date",
        "quantity_affected": "Quantity affected",
        "quantity_unit": "Quantity unit",
        "complaint_type": "Complaint type",
        "complaint_date": "Complaint date",
        "description": "Description",
        "initial_severity": "Initial severity",
        "priority": "Priority",
    }
    lines = []
    for key, label in labels.items():
        val = fields.get(key)
        if val not in (None, ""):
            lines.append(f"- {label}: {val}")
    return "\n".join(lines) if lines else "(no fields available)"
