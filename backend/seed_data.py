"""
Seeds a handful of realistic disputes so the demo has something to show
immediately, covering the three outcome types (card member wins, merchant
wins, needs human review) plus one open/unresolved case to run live during
the demo.
"""
from datetime import datetime, timedelta

from database import SessionLocal, engine, Base
from models import Dispute, Evidence, EvidenceSource, EvidenceType, DisputeStatus
from evidence_parser import parse_evidence
from scoring_engine import score_dispute
from reasoning_engine import generate_explanation

Base.metadata.create_all(bind=engine)


def _add_evidence(db, dispute, source, etype, content):
    ev = Evidence(
        dispute_id=dispute.id,
        source=source,
        evidence_type=etype,
        content=content,
    )
    ev.extracted_facts = parse_evidence(content)
    ev.confidence = ev.extracted_facts["confidence"]
    db.add(ev)
    return ev


def seed():
    db = SessionLocal()
    if db.query(Dispute).count() > 0:
        db.close()
        print("Seed data already present, skipping.")
        return

    now = datetime.utcnow()

    # Case 1: clear win for the card member (no delivery proof)
    d1 = Dispute(
        card_member_name="Priya Nair",
        merchant_name="UrbanNest Home Goods",
        transaction_amount=214.50,
        transaction_date=now - timedelta(days=18),
        reason_code="4554",
        card_member_statement="I ordered a lamp on the 9th and it never arrived. I contacted the seller twice with no reply.",
    )
    db.add(d1); db.flush()
    _add_evidence(db, d1, EvidenceSource.SYSTEM, EvidenceType.TRANSACTION_RECORD,
                  "Transaction of $214.50 at UrbanNest Home Goods, order #UN-88213, dated within the last 30 days.")
    _add_evidence(db, d1, EvidenceSource.CARD_MEMBER, EvidenceType.COMMUNICATION_LOG,
                  "Email sent to seller on day 5 and day 10 asking for order status, order #UN-88213. No response received.")
    _add_evidence(db, d1, EvidenceSource.MERCHANT, EvidenceType.WRITTEN_STATEMENT,
                  "I think the package was probably sent out, I'm not totally sure, it may have shipped around that time.")

    # Case 2: clear win for the merchant (verifiable delivery + signature)
    d2 = Dispute(
        card_member_name="Daniel Ortiz",
        merchant_name="Peak Outdoor Supply",
        transaction_amount=389.00,
        transaction_date=now - timedelta(days=25),
        reason_code="4554",
        card_member_statement="This item never showed up at my address, I want a refund.",
    )
    db.add(d2); db.flush()
    _add_evidence(db, d2, EvidenceSource.SYSTEM, EvidenceType.TRANSACTION_RECORD,
                  "Transaction of $389.00 at Peak Outdoor Supply, order #PK-55291.")
    _add_evidence(db, d2, EvidenceSource.MERCHANT, EvidenceType.DELIVERY_TRACKING,
                  "Tracking number 1Z999AA10123456784 shows delivered and signed for on 2024-05-02, confirmation attached, signed by resident.")
    _add_evidence(db, d2, EvidenceSource.CARD_MEMBER, EvidenceType.WRITTEN_STATEMENT,
                  "I don't think I got it, maybe it was left somewhere, not sure honestly.")

    # Case 3: genuinely close call -> needs human review
    d3 = Dispute(
        card_member_name="Wei Zhang",
        merchant_name="Coastal Bike Rentals",
        transaction_amount=76.00,
        transaction_date=now - timedelta(days=6),
        reason_code="4553",
        card_member_statement="The bike I rented had a broken gear the whole time, it was not usable as advertised.",
    )
    db.add(d3); db.flush()
    _add_evidence(db, d3, EvidenceSource.SYSTEM, EvidenceType.TRANSACTION_RECORD,
                  "Transaction of $76.00 at Coastal Bike Rentals, order #CB-2291, dated 6 days ago.")
    _add_evidence(db, d3, EvidenceSource.CARD_MEMBER, EvidenceType.PHOTO_OR_DOCUMENT,
                  "Photo attached showing rear derailleur misaligned, timestamped during the rental window.")
    _add_evidence(db, d3, EvidenceSource.MERCHANT, EvidenceType.COMMUNICATION_LOG,
                  "Email from rental staff dated same day: bike was inspected at return, minor gear slip noted, offered 20% partial refund which was declined.")

    # Case 4: open case, left unresolved on purpose to run the pipeline live in the demo
    d4 = Dispute(
        card_member_name="Amara Johnson",
        merchant_name="Nova Electronics",
        transaction_amount=1299.00,
        transaction_date=now - timedelta(days=3),
        reason_code="4540",
        card_member_statement="I have never shopped at this store and do not recognize this $1,299 charge on my statement.",
    )
    db.add(d4); db.flush()
    _add_evidence(db, d4, EvidenceSource.SYSTEM, EvidenceType.TRANSACTION_RECORD,
                  "Transaction of $1,299.00 at Nova Electronics, order #NV-77120, billing zip matches card member's zip on file.")
    _add_evidence(db, d4, EvidenceSource.MERCHANT, EvidenceType.AUTHORIZATION_RECORD,
                  "Authorisation record for order #NV-77120 shows CVV match and AVS match, shipped to the card member's address on file, signed for by 'A. Johnson'.")

    db.commit()

    # Resolve the first three so the dashboard shows a mix of outcomes immediately
    for d in (d1, d2, d3):
        db.refresh(d)
        result = score_dispute(d)
        d.card_member_score = result["card_member_score"]
        d.merchant_score = result["merchant_score"]
        d.confidence = result["confidence"]
        d.status = result["status"]
        d.reasoning_trace = result["trace"]
        d.decision_summary = generate_explanation(d, result)
        db.add(d)
    db.commit()
    db.close()
    print("Seeded 4 demo disputes (3 resolved, 1 open).")


if __name__ == "__main__":
    seed()
