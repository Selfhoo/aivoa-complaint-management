"""Pydantic schemas - the API's request/response contracts."""
from __future__ import annotations

from datetime import date, datetime
from typing import Optional, Any

from pydantic import BaseModel, ConfigDict, Field

from app.models import ComplaintSource, ComplaintType, Severity, Priority, ComplaintStatus


# ---------------------------------------------------------------------------
# Complaint field payloads (shared by extraction results, create, update)
# ---------------------------------------------------------------------------
class ComplaintFields(BaseModel):
    complaint_source: Optional[ComplaintSource] = None
    customer_name: Optional[str] = None
    product_name: Optional[str] = None
    product_strength_grade: Optional[str] = None
    batch_lot_number: Optional[str] = None
    manufacturing_date: Optional[date] = None
    expiry_date: Optional[date] = None
    quantity_affected: Optional[float] = None
    quantity_unit: Optional[str] = None
    complaint_type: Optional[ComplaintType] = None
    complaint_date: Optional[date] = None
    description: Optional[str] = None
    initial_severity: Optional[Severity] = None
    priority: Optional[Priority] = None


class ComplaintCreate(ComplaintFields):
    raw_source_text: Optional[str] = None
    completeness_score: Optional[int] = None
    completeness_gaps: Optional[list[str]] = None
    clarifying_questions: Optional[list[str]] = None
    risk_justification: Optional[str] = None


class ComplaintUpdate(ComplaintFields):
    status: Optional[ComplaintStatus] = None


class ComplaintOut(ComplaintFields):
    model_config = ConfigDict(from_attributes=True)

    id: int
    complaint_number: str
    status: ComplaintStatus
    raw_source_text: Optional[str] = None
    completeness_score: Optional[int] = None
    completeness_gaps: Optional[list[str]] = None
    clarifying_questions: Optional[list[str]] = None
    risk_justification: Optional[str] = None
    duplicate_matches: Optional[list[dict[str, Any]]] = None
    root_cause_suggestions: Optional[list[dict[str, Any]]] = None
    capa_recommendations: Optional[dict[str, Any]] = None
    ai_summary: Optional[str] = None
    analyzed_at: Optional[datetime] = None
    created_at: datetime
    updated_at: datetime


class ComplaintListOut(BaseModel):
    total: int
    items: list[ComplaintOut]


# ---------------------------------------------------------------------------
# AI intake assistant
# ---------------------------------------------------------------------------
class ExtractionRequest(BaseModel):
    raw_text: str = Field(..., min_length=1, description="Pasted complaint text / email body")


class ExtractionResult(BaseModel):
    raw_text: str
    extracted: ComplaintFields
    completeness_score: int
    completeness_gaps: list[str] = []
    clarifying_questions: list[str] = []
    gated: bool = Field(
        False, description="True if the pipeline stopped after the completeness check"
    )
    risk_justification: Optional[str] = None


class AnalyzeResult(BaseModel):
    duplicate_matches: list[dict[str, Any]] = []
    root_cause_suggestions: list[dict[str, Any]] = []
    capa_recommendations: dict[str, Any] = {}
    ai_summary: str = ""


# ---------------------------------------------------------------------------
# Chat assistant
# ---------------------------------------------------------------------------
class ChatRequest(BaseModel):
    message: str = Field(..., min_length=1)
    thread_id: str = Field(..., description="Client-generated conversation id")
    complaint_id: Optional[int] = None
    draft_context: Optional[dict[str, Any]] = Field(
        None, description="Current (unsaved) intake form fields, for context on the intake page"
    )


class ChatResponse(BaseModel):
    reply: str
    thread_id: str
