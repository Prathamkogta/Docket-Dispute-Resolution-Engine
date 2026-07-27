"""
ORM models + Pydantic schemas for the dispute resolution engine.

Domain model:
- Dispute: one contested charge. Tracks lifecycle status and the final
  resolution once the scoring + reasoning engine has run.
- Evidence: individual pieces of evidence attached to a dispute, from the
  card member, the merchant, or auto-gathered by the system. Each item is
  scored independently so the final decision can point back to exactly
  which evidence moved the needle (the "transparent reasoning layer").
"""
import enum
import uuid
from datetime import datetime

from sqlalchemy import Column, String, Float, DateTime, ForeignKey, Enum, Text, JSON
from sqlalchemy.orm import relationship
from pydantic import BaseModel, Field
from typing import Optional, List

from database import Base


def gen_id() -> str:
    return uuid.uuid4().hex[:12]


class DisputeStatus(str, enum.Enum):
    SUBMITTED = "submitted"
    GATHERING_EVIDENCE = "gathering_evidence"
    UNDER_REVIEW = "under_review"
    RESOLVED_CARD_MEMBER = "resolved_favor_card_member"
    RESOLVED_MERCHANT = "resolved_favor_merchant"
    RESOLVED_SPLIT = "resolved_split"
    NEEDS_HUMAN_REVIEW = "needs_human_review"


class EvidenceSource(str, enum.Enum):
    CARD_MEMBER = "card_member"
    MERCHANT = "merchant"
    SYSTEM = "system"


class EvidenceType(str, enum.Enum):
    TRANSACTION_RECORD = "transaction_record"
    DELIVERY_TRACKING = "delivery_tracking"
    COMMUNICATION_LOG = "communication_log"
    REFUND_POLICY = "refund_policy"
    PRIOR_DISPUTE_HISTORY = "prior_dispute_history"
    RECEIPT_OR_INVOICE = "receipt_or_invoice"
    PHOTO_OR_DOCUMENT = "photo_or_document"
    WRITTEN_STATEMENT = "written_statement"
    AUTHORIZATION_RECORD = "authorization_record"
    CARD_IMPRINT = "card_imprint"
    OTHER = "other"


# ---------------------------------------------------------------- ORM ----

class Dispute(Base):
    __tablename__ = "disputes"

    id = Column(String, primary_key=True, default=gen_id)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    card_member_name = Column(String, nullable=False)
    merchant_name = Column(String, nullable=False)
    transaction_amount = Column(Float, nullable=False)
    transaction_date = Column(DateTime, nullable=False)
    reason_code = Column(String, nullable=False)
    card_member_statement = Column(Text, nullable=False)

    status = Column(Enum(DisputeStatus), default=DisputeStatus.SUBMITTED)

    card_member_score = Column(Float, nullable=True)
    merchant_score = Column(Float, nullable=True)
    confidence = Column(Float, nullable=True)
    decision_summary = Column(Text, nullable=True)
    reasoning_trace = Column(JSON, nullable=True)  # list of {evidence_id, weight, note}

    evidence = relationship("Evidence", back_populates="dispute", cascade="all, delete-orphan")


class Evidence(Base):
    __tablename__ = "evidence"

    id = Column(String, primary_key=True, default=gen_id)
    dispute_id = Column(String, ForeignKey("disputes.id"), nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow)

    source = Column(Enum(EvidenceSource), nullable=False)
    evidence_type = Column(Enum(EvidenceType), nullable=False)
    content = Column(Text, nullable=False)
    custom_label = Column(String, nullable=True)   # used when evidence_type == "other"

    # file-upload fields
    file_name = Column(String, nullable=True)      # original uploaded filename
    ocr_text = Column(Text, nullable=True)         # raw text extracted by file_parser

    # populated by the evidence parser
    extracted_facts = Column(JSON, nullable=True)
    base_weight = Column(Float, nullable=True)
    confidence = Column(Float, nullable=True)
    contradiction_penalty = Column(Float, default=0.0)
    weighted_score = Column(Float, nullable=True)

    dispute = relationship("Dispute", back_populates="evidence")


# ----------------------------------------------------------- Pydantic ----

class EvidenceIn(BaseModel):
    source: EvidenceSource
    evidence_type: EvidenceType
    content: str = Field("", min_length=0)
    custom_label: Optional[str] = None


class EvidenceOut(BaseModel):
    id: str
    source: EvidenceSource
    evidence_type: EvidenceType
    content: str
    custom_label: Optional[str] = None
    file_name: Optional[str] = None
    ocr_text: Optional[str] = None
    extracted_facts: Optional[dict] = None
    base_weight: Optional[float] = None
    confidence: Optional[float] = None
    contradiction_penalty: Optional[float] = None
    weighted_score: Optional[float] = None

    class Config:
        from_attributes = True


class DisputeCreate(BaseModel):
    card_member_name: str
    merchant_name: str
    transaction_amount: float
    transaction_date: datetime
    reason_code: str
    card_member_statement: str = Field(..., min_length=5)


class DisputeOut(BaseModel):
    id: str
    created_at: datetime
    updated_at: datetime
    card_member_name: str
    merchant_name: str
    transaction_amount: float
    transaction_date: datetime
    reason_code: str
    card_member_statement: str
    status: DisputeStatus
    card_member_score: Optional[float] = None
    merchant_score: Optional[float] = None
    confidence: Optional[float] = None
    decision_summary: Optional[str] = None
    reasoning_trace: Optional[list] = None
    evidence: List[EvidenceOut] = []

    class Config:
        from_attributes = True


class DisputeSummary(BaseModel):
    id: str
    card_member_name: str
    merchant_name: str
    transaction_amount: float
    reason_code: str
    status: DisputeStatus
    updated_at: datetime

    class Config:
        from_attributes = True
