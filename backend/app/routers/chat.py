from __future__ import annotations

import json

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import Complaint
from app.schemas import ChatRequest, ChatResponse
from app.agents.chat_graph import run_chat

router = APIRouter(prefix="/api/chat", tags=["chat"])


def _build_context(payload: ChatRequest, db: Session) -> str | None:
    if payload.complaint_id is not None:
        complaint = db.get(Complaint, payload.complaint_id)
        if complaint:
            return (
                f"Saved complaint {complaint.complaint_number} - "
                f"product: {complaint.product_name}, batch: {complaint.batch_lot_number}, "
                f"severity: {complaint.initial_severity}, priority: {complaint.priority}, "
                f"status: {complaint.status}. Description: {complaint.description}"
            )
    if payload.draft_context:
        return "Draft complaint currently being filled in:\n" + json.dumps(
            payload.draft_context, default=str
        )
    return None


@router.post("", response_model=ChatResponse)
def chat(payload: ChatRequest, db: Session = Depends(get_db)):
    context = _build_context(payload, db)
    try:
        reply = run_chat(payload.message, payload.thread_id, context)
    except Exception as exc:  # noqa: BLE001
        raise HTTPException(status_code=502, detail=f"AI assistant failed: {exc}") from exc
    return ChatResponse(reply=reply, thread_id=payload.thread_id)
