"""
Test fixtures.

Two things make the app testable without a real GROQ_API_KEY or network
access:
  1. `db_session` overrides the `get_db` dependency with a throwaway SQLite
     database (SQLite only in tests - the shipped app targets Postgres/MySQL).
  2. `fake_llm` monkeypatches `app.llm.client.get_fast_llm` / `get_reasoning_llm`
     with a stub whose `.invoke()` returns a canned response depending on
     what's in the prompt. This works because every node calls
     `llm_client.get_fast_llm()` / `get_reasoning_llm()` through the module
     object at call time (see app/agents/nodes/*.py) rather than importing
     the function directly, so the monkeypatch takes effect.
"""
import json

import pytest
from fastapi.testclient import TestClient
from langchain_core.messages import AIMessage
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.database import Base, get_db
from app.main import app
import app.llm.client as llm_client


@pytest.fixture()
def db_session(tmp_path):
    db_url = f"sqlite:///{tmp_path}/test.db"
    engine = create_engine(db_url, connect_args={"check_same_thread": False})
    TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
    Base.metadata.create_all(bind=engine)

    def override_get_db():
        db = TestingSessionLocal()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = override_get_db
    yield TestingSessionLocal
    app.dependency_overrides.clear()


def _fake_response_for(system_prompt: str) -> str:
    text = system_prompt.lower()
    if "extract structured fields" in text:
        return json.dumps(
            {
                "complaint_source": "Email",
                "customer_name": "Test Distributor",
                "product_name": "Test Tablet 500mg",
                "product_strength_grade": "500mg Tablet",
                "batch_lot_number": "TST-2026-001",
                "manufacturing_date": "2025-01-01",
                "expiry_date": "2027-01-01",
                "quantity_affected": 10,
                "quantity_unit": "cartons",
                "complaint_type": "Product Quality Defect",
                "complaint_date": "2026-07-01",
                "description": "Test complaint description with enough detail to be useful.",
            }
        )
    if "narrative_score" in text:
        return json.dumps(
            {
                "narrative_score": 80,
                "narrative_gaps": [],
                "clarifying_questions": [],
            }
        )
    if "severity" in text and "priority" in text:
        return json.dumps(
            {"severity": "Major", "priority": "Medium", "justification": "Test justification."}
        )
    if "duplicate" in text or "complaint_number" in text:
        return json.dumps([])
    # NOTE: check "capa" before the more general "root cause" - the CAPA
    # prompt's own text ("...based on a complaint and its likely root
    # cause(s)") also contains the substring "root cause", so the more
    # specific check has to win or CAPA prompts get misrouted to the
    # root-cause-shaped (list) response instead of the CAPA-shaped (dict) one.
    if "capa" in text:
        return json.dumps(
            {
                "corrective_actions": ["Quarantine affected stock"],
                "preventive_actions": ["Review process control"],
                "recommended_owner": "Quality Assurance",
                "notes": "test",
            }
        )
    if "root cause categories" in text:
        return json.dumps(
            [{"category": "Manufacturing Process Deviation", "reasoning": "test", "confidence": "Medium"}]
        )
    return "This is a test summary of the complaint."


@pytest.fixture()
def fake_llm(monkeypatch):
    def _get_llm(temperature=None):
        # The content is decided per-call based on the system prompt, so we
        # return a router-style object whose invoke() inspects `messages`.
        class _Router:
            def invoke(self, messages):
                system_text = ""
                for m in messages:
                    role = getattr(m, "type", None) or (m.get("role") if isinstance(m, dict) else None)
                    if role == "system":
                        content = getattr(m, "content", None) or m.get("content", "")
                        system_text += content
                return AIMessage(content=_fake_response_for(system_text))

        return _Router()

    monkeypatch.setattr(llm_client, "get_fast_llm", _get_llm)
    monkeypatch.setattr(llm_client, "get_reasoning_llm", _get_llm)
    yield


@pytest.fixture()
def client(db_session, fake_llm):
    return TestClient(app)
