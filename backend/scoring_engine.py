"""
Fair-weighing model.

Design goal: every point in the final score must be traceable to a specific
evidence item, so the decision can be explained rather than just asserted.

Steps:
1. Each evidence item gets a `base_weight` from its type (how decisive that
   *kind* of evidence tends to be for this reason code) and a `confidence`
   from the parser (how verifiable *this specific* item is).
2. weighted_score = base_weight * confidence, minus any contradiction
   penalty (e.g. a merchant claims delivery on a date before the purchase).
3. Per-side totals are normalized to 0-100.
4. A decision threshold turns the score gap into a recommendation, with a
   "needs human review" fallback when the evidence is too thin or too close
   to call — the model is built to defer, not to force a confident-looking
   answer out of weak evidence.
"""
from datetime import datetime
from typing import List, Dict

from models import Evidence, EvidenceSource, DisputeStatus
from chargeback_codes import get_reason_code
from evidence_parser import dates_are_consistent

# Base weight per evidence type: how decisive this *kind* of evidence
# typically is in resolving a dispute, independent of any one case.
BASE_WEIGHTS = {
    "transaction_record": 15,
    "delivery_tracking": 30,
    "communication_log": 18,
    "refund_policy": 20,
    "prior_dispute_history": 10,
    "receipt_or_invoice": 22,
    "photo_or_document": 20,
    "written_statement": 8,
    "authorization_record": 26,
    "card_imprint": 24,
}

DECISIVE_BONUS = 1.4  # multiplier when evidence type matches what this reason code needs most

DECISION_MARGIN = 15  # score-gap (0-100 scale) needed to declare a clear winner
MIN_TOTAL_EVIDENCE = 20  # below this raw weight, defer to human review


def score_dispute(dispute) -> Dict:
    reason_meta = get_reason_code(dispute.reason_code)
    decisive_types = set(reason_meta["decisive_evidence"])

    trace = []
    card_member_raw, merchant_raw = 0.0, 0.0

    for ev in dispute.evidence:
        weight = BASE_WEIGHTS.get(ev.evidence_type.value if hasattr(ev.evidence_type, "value") else ev.evidence_type, 10)
        if (ev.evidence_type.value if hasattr(ev.evidence_type, "value") else ev.evidence_type) in decisive_types:
            weight *= DECISIVE_BONUS

        confidence = ev.confidence if ev.confidence is not None else 0.5
        penalty = 0.0

        facts = ev.extracted_facts or {}
        dates = facts.get("dates_mentioned") or []
        consistency = dates_are_consistent(dates, dispute.transaction_date) if dates else None
        if consistency is False:
            penalty = weight * 0.5  # evidence contradicts the transaction timeline

        weighted = round(weight * confidence - penalty, 2)

        ev.base_weight = round(weight, 2)
        ev.contradiction_penalty = round(penalty, 2)
        ev.weighted_score = weighted

        source = ev.source.value if hasattr(ev.source, "value") else ev.source
        if source == EvidenceSource.CARD_MEMBER.value:
            card_member_raw += weighted
        elif source == EvidenceSource.MERCHANT.value:
            merchant_raw += weighted
        else:  # SYSTEM evidence: auto-gathered facts count toward whichever side they corroborate
            # System evidence of delivery/tracking corroborates the merchant by default;
            # absence is handled by simply not existing (no evidence item = no score).
            merchant_raw += weighted * 0.6
            card_member_raw += weighted * 0.4

        trace.append({
            "evidence_id": ev.id,
            "source": source,
            "type": ev.evidence_type.value if hasattr(ev.evidence_type, "value") else ev.evidence_type,
            "base_weight": ev.base_weight,
            "confidence": confidence,
            "contradiction_penalty": ev.contradiction_penalty,
            "weighted_score": weighted,
            "note": _explain_item(ev, consistency, decisive_types),
        })

    total_raw = card_member_raw + merchant_raw
    if total_raw <= 0:
        card_member_pct, merchant_pct = 50.0, 50.0
    else:
        card_member_pct = round(100 * card_member_raw / total_raw, 1)
        merchant_pct = round(100 - card_member_pct, 1)

    gap = abs(card_member_pct - merchant_pct)
    overall_confidence = round(min(1.0, total_raw / 100), 2)

    if total_raw < MIN_TOTAL_EVIDENCE or gap < 8:
        status = DisputeStatus.NEEDS_HUMAN_REVIEW
    elif gap < DECISION_MARGIN:
        status = DisputeStatus.RESOLVED_SPLIT
    elif card_member_pct > merchant_pct:
        status = DisputeStatus.RESOLVED_CARD_MEMBER
    else:
        status = DisputeStatus.RESOLVED_MERCHANT

    return {
        "card_member_score": card_member_pct,
        "merchant_score": merchant_pct,
        "confidence": overall_confidence,
        "status": status,
        "trace": trace,
        "reason_meta": reason_meta,
    }


def _explain_item(ev: Evidence, consistency, decisive_types) -> str:
    etype = ev.evidence_type.value if hasattr(ev.evidence_type, "value") else ev.evidence_type
    parts = []
    if etype in decisive_types:
        parts.append("directly decisive for this reason code")
    if consistency is False:
        parts.append("date contradicts the transaction timeline (penalized)")
    facts = ev.extracted_facts or {}
    if facts.get("has_verifiable_id"):
        parts.append("includes a verifiable tracking/order reference")
    if facts.get("vague_language_hits", 0) > 0:
        parts.append("contains unverifiable/vague language")
    return "; ".join(parts) if parts else "standard supporting evidence"
