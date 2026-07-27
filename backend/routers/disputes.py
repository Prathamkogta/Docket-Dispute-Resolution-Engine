from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, Form
from fastapi.responses import JSONResponse
from sqlalchemy.orm import Session
from typing import List, Optional

import sys, os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from database import get_db
from models import (
    Dispute, Evidence, DisputeCreate, DisputeOut, DisputeSummary,
    EvidenceIn, EvidenceOut, EvidenceSource, EvidenceType, DisputeStatus,
)
from evidence_parser import parse_evidence
from scoring_engine import score_dispute
from reasoning_engine import generate_explanation
from chargeback_codes import REASON_CODES, get_reason_code
from file_parser import extract_text, SUPPORTED_TYPES


router = APIRouter(prefix="/disputes", tags=["disputes"])


@router.get("/reason-codes")
def list_reason_codes():
    return REASON_CODES


@router.post("", response_model=DisputeOut)
def create_dispute(payload: DisputeCreate, db: Session = Depends(get_db)):
    dispute = Dispute(**payload.dict(), status=DisputeStatus.GATHERING_EVIDENCE)
    db.add(dispute)
    db.flush()

    # Auto-gather: the system immediately attaches the transaction record
    # itself as evidence, satisfying "auto-gathers transaction evidence"
    # without waiting on either party.
    auto_content = (
        f"Transaction of ${payload.transaction_amount:.2f} at {payload.merchant_name}, "
        f"dated {payload.transaction_date.date()}, reason code: {get_reason_code(payload.reason_code)['label']}."
    )
    system_ev = Evidence(
        dispute_id=dispute.id,
        source=EvidenceSource.SYSTEM,
        evidence_type=EvidenceType.TRANSACTION_RECORD,
        content=auto_content,
    )
    facts = parse_evidence(auto_content)
    system_ev.extracted_facts = facts
    system_ev.confidence = facts["confidence"]
    db.add(system_ev)

    # The card member's initial statement also counts as evidence.
    stmt_ev = Evidence(
        dispute_id=dispute.id,
        source=EvidenceSource.CARD_MEMBER,
        evidence_type=EvidenceType.WRITTEN_STATEMENT,
        content=payload.card_member_statement,
    )
    stmt_facts = parse_evidence(payload.card_member_statement)
    stmt_ev.extracted_facts = stmt_facts
    stmt_ev.confidence = stmt_facts["confidence"]
    db.add(stmt_ev)

    db.commit()
    db.refresh(dispute)
    return dispute


@router.get("", response_model=List[DisputeSummary])
def list_disputes(db: Session = Depends(get_db)):
    return db.query(Dispute).order_by(Dispute.updated_at.desc()).all()


@router.get("/{dispute_id}", response_model=DisputeOut)
def get_dispute(dispute_id: str, db: Session = Depends(get_db)):
    dispute = db.query(Dispute).get(dispute_id)
    if not dispute:
        raise HTTPException(404, "Dispute not found")
    return dispute


@router.post("/{dispute_id}/evidence", response_model=DisputeOut)
def add_evidence(dispute_id: str, payload: EvidenceIn, db: Session = Depends(get_db)):
    """Submit evidence as plain text (JSON)."""
    dispute = db.query(Dispute).get(dispute_id)
    if not dispute:
        raise HTTPException(404, "Dispute not found")
    if dispute.status not in (DisputeStatus.SUBMITTED, DisputeStatus.GATHERING_EVIDENCE, DisputeStatus.UNDER_REVIEW):
        raise HTTPException(400, "Dispute is already resolved; cannot add new evidence")

    content = payload.content.strip()
    if not content:
        raise HTTPException(422, "Evidence content must not be empty for text submissions")

    ev = Evidence(
        dispute_id=dispute.id,
        source=payload.source,
        evidence_type=payload.evidence_type,
        content=content,
        custom_label=payload.custom_label,
    )
    facts = parse_evidence(content)
    ev.extracted_facts = facts
    ev.confidence = facts["confidence"]
    db.add(ev)

    dispute.status = DisputeStatus.GATHERING_EVIDENCE
    db.commit()
    db.refresh(dispute)
    return dispute


@router.post("/{dispute_id}/evidence/upload", response_model=DisputeOut)
async def upload_evidence(
    dispute_id: str,
    source: str = Form(...),
    evidence_type: str = Form(...),
    content: str = Form(""),
    custom_label: Optional[str] = Form(None),
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
):
    """
    Submit evidence with an attached file (PDF, DOCX, JPG, PNG, TXT).
    The file is parsed/OCR'd and the extracted text is combined with any
    manually typed content, then scored by the evidence parser.
    """
    dispute = db.query(Dispute).get(dispute_id)
    if not dispute:
        raise HTTPException(404, "Dispute not found")
    if dispute.status not in (DisputeStatus.SUBMITTED, DisputeStatus.GATHERING_EVIDENCE, DisputeStatus.UNDER_REVIEW):
        raise HTTPException(400, "Dispute is already resolved; cannot add new evidence")

    # Validate evidence_type / source enums
    try:
        ev_type = EvidenceType(evidence_type)
        ev_source = EvidenceSource(source)
    except ValueError as e:
        raise HTTPException(422, str(e))

    # Read and parse the file
    raw_bytes = await file.read()
    if not raw_bytes:
        raise HTTPException(422, "Uploaded file is empty")

    try:
        ocr_text = extract_text(raw_bytes, file.filename or "upload", file.content_type)
    except ValueError as e:
        raise HTTPException(415, str(e))

    # Combine OCR output with any manually typed context
    combined = "\n\n".join(part for part in [ocr_text.strip(), content.strip()] if part)
    if not combined:
        combined = f"[File attached: {file.filename}] — no text could be extracted."

    ev = Evidence(
        dispute_id=dispute.id,
        source=ev_source,
        evidence_type=ev_type,
        content=combined,
        custom_label=custom_label,
        file_name=file.filename,
        ocr_text=ocr_text.strip() if ocr_text else None,
    )

    facts = parse_evidence(combined)
    # Boost confidence slightly for having a real file attachment
    facts["confidence"] = min(1.0, round(facts["confidence"] + 0.10, 2))
    facts["has_file_attachment"] = True
    ev.extracted_facts = facts
    ev.confidence = facts["confidence"]
    db.add(ev)

    dispute.status = DisputeStatus.GATHERING_EVIDENCE
    db.commit()
    db.refresh(dispute)
    return dispute



@router.post("/{dispute_id}/resolve", response_model=DisputeOut)
def resolve_dispute(dispute_id: str, db: Session = Depends(get_db)):
    """Runs the fair-weighing scoring engine + transparent reasoning layer."""
    dispute = db.query(Dispute).get(dispute_id)
    if not dispute:
        raise HTTPException(404, "Dispute not found")

    dispute.status = DisputeStatus.UNDER_REVIEW
    db.commit()
    db.refresh(dispute)

    result = score_dispute(dispute)
    dispute.card_member_score = result["card_member_score"]
    dispute.merchant_score = result["merchant_score"]
    dispute.confidence = result["confidence"]
    dispute.status = result["status"]
    dispute.reasoning_trace = result["trace"]
    dispute.decision_summary = generate_explanation(dispute, result)

    db.add(dispute)
    for ev in dispute.evidence:
        db.add(ev)
    db.commit()
    db.refresh(dispute)
    return dispute
