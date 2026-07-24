from __future__ import annotations

from datetime import datetime, timedelta, timezone

def _utcnow_naive() -> datetime:
    """Naive UTC now, for the plain (non-timezone-aware) DateTime columns."""
    return datetime.now(timezone.utc).replace(tzinfo=None)
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, UploadFile, File
from sqlalchemy import or_
from sqlalchemy.orm import Session

from app.database import get_db
from app.config import settings
from app.models import Complaint, ComplaintStatus
from app.schemas import (
    ComplaintCreate,
    ComplaintUpdate,
    ComplaintOut,
    ComplaintListOut,
    ExtractionRequest,
    ExtractionResult,
    AnalyzeResult,
)
from app.utils.document_parser import extract_text, UnsupportedFileType
from app.agents.graph import intake_graph, analysis_graph

router = APIRouter(prefix="/api/complaints", tags=["complaints"])


def _run_intake_graph(raw_text: str) -> ExtractionResult:
    """Invoke the intake graph and reshape its state dict into the API response.

    `gated` is True when the completeness gate stopped the graph before
    `classify_risk` ran (see agents/graph.py) - in that case `severity`/
    `priority` simply aren't in the result, so we fold them into the
    extracted-fields payload only when present.
    """
    result = intake_graph.invoke({"raw_text": raw_text})
    gated = "severity" not in result

    extracted = {
        **result.get("extracted", {}),
        "initial_severity": result.get("severity"),
        "priority": result.get("priority"),
    }

    return ExtractionResult(
        raw_text=raw_text,
        extracted=extracted,
        completeness_score=result.get("completeness_score", 0),
        completeness_gaps=result.get("completeness_gaps", []),
        clarifying_questions=result.get("clarifying_questions", []),
        gated=gated,
        risk_justification=result.get("risk_justification"),
    )


@router.post("/extract", response_model=ExtractionResult)
def extract_from_text(payload: ExtractionRequest):
    """Run the intake graph on pasted text (the 'Paste Complaint Text / Email' box)."""
    try:
        return _run_intake_graph(payload.raw_text)
    except Exception as exc:  # noqa: BLE001 - surfaced to the UI as a clear error
        raise HTTPException(status_code=502, detail=f"AI extraction failed: {exc}") from exc


@router.post("/parse-file", response_model=ExtractionResult)
async def extract_from_file(file: UploadFile = File(...)):
    """Parse an uploaded document (PDF/DOCX/TXT/EML) then run the intake graph."""
    content = await file.read()
    try:
        raw_text = extract_text(file.filename or "upload.txt", content)
    except UnsupportedFileType as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc

    try:
        return _run_intake_graph(raw_text)
    except Exception as exc:  # noqa: BLE001
        raise HTTPException(status_code=502, detail=f"AI extraction failed: {exc}") from exc


@router.post("", response_model=ComplaintOut, status_code=201)
def create_complaint(payload: ComplaintCreate, db: Session = Depends(get_db)):
    complaint = Complaint(**payload.model_dump(exclude_unset=True))
    complaint.status = ComplaintStatus.PENDING_TRIAGE
    db.add(complaint)
    db.commit()
    db.refresh(complaint)
    return complaint


@router.get("", response_model=ComplaintListOut)
def list_complaints(
    status: Optional[ComplaintStatus] = None,
    severity: Optional[str] = None,
    q: Optional[str] = None,
    db: Session = Depends(get_db),
):
    query = db.query(Complaint)
    if status:
        query = query.filter(Complaint.status == status)
    if severity:
        query = query.filter(Complaint.initial_severity == severity)
    if q:
        like = f"%{q}%"
        query = query.filter(
            or_(
                Complaint.product_name.ilike(like),
                Complaint.batch_lot_number.ilike(like),
                Complaint.customer_name.ilike(like),
            )
        )
    items = query.order_by(Complaint.created_at.desc()).all()
    return ComplaintListOut(total=len(items), items=items)


@router.get("/{complaint_id}", response_model=ComplaintOut)
def get_complaint(complaint_id: int, db: Session = Depends(get_db)):
    complaint = db.get(Complaint, complaint_id)
    if not complaint:
        raise HTTPException(status_code=404, detail="Complaint not found")
    return complaint


@router.put("/{complaint_id}", response_model=ComplaintOut)
def update_complaint(complaint_id: int, payload: ComplaintUpdate, db: Session = Depends(get_db)):
    complaint = db.get(Complaint, complaint_id)
    if not complaint:
        raise HTTPException(status_code=404, detail="Complaint not found")
    for key, value in payload.model_dump(exclude_unset=True).items():
        setattr(complaint, key, value)
    db.commit()
    db.refresh(complaint)
    return complaint


@router.delete("/{complaint_id}", status_code=204)
def delete_complaint(complaint_id: int, db: Session = Depends(get_db)):
    complaint = db.get(Complaint, complaint_id)
    if not complaint:
        raise HTTPException(status_code=404, detail="Complaint not found")
    db.delete(complaint)
    db.commit()
    return None


def _candidate_dict(c: Complaint) -> dict:
    return {
        "id": c.id,
        "complaint_number": c.complaint_number,
        "product_name": c.product_name,
        "batch_lot_number": c.batch_lot_number,
        "complaint_date": c.complaint_date.isoformat() if c.complaint_date else None,
        "description": c.description,
    }


@router.post("/{complaint_id}/analyze", response_model=AnalyzeResult)
def analyze_complaint(complaint_id: int, db: Session = Depends(get_db)):
    """Run the analysis graph: duplicate check -> root cause -> CAPA -> summary."""
    complaint = db.get(Complaint, complaint_id)
    if not complaint:
        raise HTTPException(status_code=404, detail="Complaint not found")

    cutoff = _utcnow_naive() - timedelta(days=settings.DUPLICATE_LOOKBACK_DAYS)
    candidates_query = db.query(Complaint).filter(Complaint.id != complaint_id)
    if complaint.product_name:
        candidates_query = candidates_query.filter(
            or_(
                Complaint.product_name == complaint.product_name,
                Complaint.batch_lot_number == complaint.batch_lot_number,
            )
        )
    candidates_query = candidates_query.filter(Complaint.created_at >= cutoff).limit(25)
    candidates = [_candidate_dict(c) for c in candidates_query.all()]

    fields = {
        "complaint_source": complaint.complaint_source.value if complaint.complaint_source else None,
        "customer_name": complaint.customer_name,
        "product_name": complaint.product_name,
        "product_strength_grade": complaint.product_strength_grade,
        "batch_lot_number": complaint.batch_lot_number,
        "manufacturing_date": complaint.manufacturing_date.isoformat() if complaint.manufacturing_date else None,
        "expiry_date": complaint.expiry_date.isoformat() if complaint.expiry_date else None,
        "quantity_affected": complaint.quantity_affected,
        "quantity_unit": complaint.quantity_unit,
        "complaint_type": complaint.complaint_type.value if complaint.complaint_type else None,
        "complaint_date": complaint.complaint_date.isoformat() if complaint.complaint_date else None,
        "description": complaint.description,
        "initial_severity": complaint.initial_severity.value if complaint.initial_severity else None,
        "priority": complaint.priority.value if complaint.priority else None,
    }

    try:
        result = analysis_graph.invoke(
            {"complaint_fields": fields, "existing_complaints": candidates}
        )
    except Exception as exc:  # noqa: BLE001
        raise HTTPException(status_code=502, detail=f"AI analysis failed: {exc}") from exc

    complaint.duplicate_matches = result.get("duplicate_matches", [])
    complaint.root_cause_suggestions = result.get("root_cause_suggestions", [])
    complaint.capa_recommendations = result.get("capa_recommendations", {})
    complaint.ai_summary = result.get("ai_summary", "")
    complaint.analyzed_at = _utcnow_naive()
    if complaint.status == ComplaintStatus.PENDING_TRIAGE:
        complaint.status = ComplaintStatus.UNDER_INVESTIGATION
    db.commit()

    return AnalyzeResult(
        duplicate_matches=complaint.duplicate_matches,
        root_cause_suggestions=complaint.root_cause_suggestions,
        capa_recommendations=complaint.capa_recommendations,
        ai_summary=complaint.ai_summary,
    )
