"""
ORM models.

One table for now (`complaints`) - this is a Round-1 assessment scope, not a
full QMS. The field groups on Complaint mirror the four sections of the
reference UI:
  1. Origin & Customer Details
  2. Product & Batch Identification
  3. Complaint Details
  4. Initial Assessment & Priority
...plus a block of AI-derived fields populated by the LangGraph pipeline.
"""
import enum
from datetime import datetime, timezone

from sqlalchemy import (
    Column,
    Integer,
    String,
    Text,
    Date,
    DateTime,
    Float,
    JSON,
    Enum,
    func,
)

from app.database import Base


def _by_value(enum_cls):
    """SQLAlchemy's Enum column stores the member *name* (e.g. "MAJOR") by
    default. Our enums are human-readable strings (e.g. "Major") that also
    double as the API's wire format, so we tell SQLAlchemy to persist and
    compare on `.value` instead - otherwise filtering by the value coming
    from a query param (e.g. ?severity=Major) silently matches nothing."""
    return Enum(enum_cls, values_callable=lambda obj: [e.value for e in obj])


class ComplaintSource(str, enum.Enum):
    EMAIL = "Email"
    PHONE = "Phone"
    CUSTOMER_PORTAL = "Customer Portal"
    DISTRIBUTOR_WHOLESALER = "Distributor / Wholesaler"
    REGULATORY_AUTHORITY = "Regulatory Authority"
    SALES_REPRESENTATIVE = "Sales Representative"
    OTHER = "Other"


class ComplaintType(str, enum.Enum):
    PRODUCT_QUALITY = "Product Quality Defect"
    PACKAGING_LABELING = "Packaging / Labeling Defect"
    ADVERSE_EVENT = "Adverse Event / Reaction"
    DOCUMENTATION = "Documentation Discrepancy"
    DELIVERY_LOGISTICS = "Delivery / Logistics Issue"
    COUNTERFEIT_SUSPICION = "Counterfeit / Tampering Suspicion"
    OTHER = "Other"


class Severity(str, enum.Enum):
    CRITICAL = "Critical"
    MAJOR = "Major"
    MINOR = "Minor"


class Priority(str, enum.Enum):
    HIGH = "High"
    MEDIUM = "Medium"
    LOW = "Low"


class ComplaintStatus(str, enum.Enum):
    PENDING_TRIAGE = "Pending Triage"
    UNDER_INVESTIGATION = "Under Investigation"
    CAPA_ASSIGNED = "CAPA Assigned"
    CLOSED = "Closed"


class Complaint(Base):
    __tablename__ = "complaints"

    id = Column(Integer, primary_key=True, index=True)

    # 1. Origin & Customer Details
    complaint_source = Column(_by_value(ComplaintSource), nullable=True)
    customer_name = Column(String(255), nullable=True)

    # 2. Product & Batch Identification
    product_name = Column(String(255), nullable=True)
    product_strength_grade = Column(String(255), nullable=True)
    batch_lot_number = Column(String(100), nullable=True, index=True)
    manufacturing_date = Column(Date, nullable=True)
    expiry_date = Column(Date, nullable=True)
    quantity_affected = Column(Float, nullable=True)
    quantity_unit = Column(String(50), nullable=True)

    # 3. Complaint Details
    complaint_type = Column(_by_value(ComplaintType), nullable=True)
    complaint_date = Column(Date, nullable=True)
    description = Column(Text, nullable=True)

    # 4. Initial Assessment & Priority
    initial_severity = Column(_by_value(Severity), nullable=True)
    priority = Column(_by_value(Priority), nullable=True)
    status = Column(_by_value(ComplaintStatus), nullable=False, default=ComplaintStatus.PENDING_TRIAGE)

    # Audit trail: what the AI assistant actually saw
    raw_source_text = Column(Text, nullable=True)

    # --- AI-derived fields -------------------------------------------------
    completeness_score = Column(Integer, nullable=True)
    completeness_gaps = Column(JSON, nullable=True)          # list[str]
    clarifying_questions = Column(JSON, nullable=True)       # list[str]
    risk_justification = Column(Text, nullable=True)
    duplicate_matches = Column(JSON, nullable=True)          # list[dict]
    root_cause_suggestions = Column(JSON, nullable=True)     # list[dict]
    capa_recommendations = Column(JSON, nullable=True)       # dict
    ai_summary = Column(Text, nullable=True)
    analyzed_at = Column(DateTime, nullable=True)

    created_at = Column(DateTime, server_default=func.now())
    updated_at = Column(DateTime, server_default=func.now(), onupdate=func.now())

    @property
    def complaint_number(self) -> str:
        year = (self.created_at or datetime.now(timezone.utc)).year
        return f"CMP-{year}-{self.id:04d}" if self.id else f"CMP-{year}-DRAFT"
