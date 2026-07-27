"""
Evidence parser: turns raw free-text evidence into structured, checkable
facts, and produces a 0-1 "confidence" score for how verifiable (vs. vague)
the evidence is.

Deliberately built as fast, deterministic heuristics rather than a single
opaque model call: every signal it produces can be pointed to directly in
the reasoning trace, which is what the "transparent reasoning layer"
requirement in the brief actually needs. An LLM pass (see
llm_client.enrich_evidence) can optionally sit on top for free-text
summarization, but the scoring-relevant facts never depend on it, so the
pipeline still works with zero network access.
"""
import re
from datetime import datetime
from typing import Optional

TRACKING_RE = re.compile(r"\b(1Z[0-9A-Z]{16}|\d{12,22})\b")
ORDER_RE = re.compile(r"\b(?:order|invoice|ref(?:erence)?)[\s#:]*([A-Z0-9\-]{5,20})\b", re.I)
DATE_RE = re.compile(
    r"\b(\d{4}-\d{2}-\d{2}|\d{1,2}/\d{1,2}/\d{2,4}|"
    r"(?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)[a-z]*\.?\s+\d{1,2},?\s+\d{4})\b"
)
MONEY_RE = re.compile(r"\$\s?\d+(?:,\d{3})*(?:\.\d{2})?")

VAGUE_PHRASES = [
    "i think", "maybe", "not sure", "probably", "i believe", "somehow",
    "i guess", "kind of", "sort of",
]
CONCRETE_MARKERS = [
    "tracking number", "confirmation", "screenshot", "attached", "signed",
    "timestamp", "order #", "invoice", "email from", "chat log",
]


def parse_evidence(content: str) -> dict:
    """Extract structured facts + a confidence heuristic from raw text."""
    text = content.strip()
    lower = text.lower()

    tracking_numbers = TRACKING_RE.findall(text)
    order_refs = ORDER_RE.findall(text)
    dates = DATE_RE.findall(text)
    amounts = MONEY_RE.findall(text)

    vague_hits = sum(1 for p in VAGUE_PHRASES if p in lower)
    concrete_hits = sum(1 for m in CONCRETE_MARKERS if m in lower)
    has_verifiable_id = bool(tracking_numbers or order_refs)

    # Confidence heuristic (0-1): concrete, verifiable evidence scores high;
    # vague, unfalsifiable claims score low. This is intentionally simple
    # and auditable rather than a black-box classifier.
    score = 0.45
    score += 0.20 if has_verifiable_id else 0.0
    score += 0.10 if dates else 0.0
    score += 0.10 if amounts else 0.0
    score += min(concrete_hits, 3) * 0.05
    score -= min(vague_hits, 3) * 0.10
    score = max(0.05, min(1.0, round(score, 2)))

    return {
        "tracking_numbers": tracking_numbers,
        "order_refs": [r if isinstance(r, str) else r[0] for r in order_refs],
        "dates_mentioned": dates,
        "amounts_mentioned": amounts,
        "has_verifiable_id": has_verifiable_id,
        "vague_language_hits": vague_hits,
        "concrete_marker_hits": concrete_hits,
        "confidence": score,
    }


def dates_are_consistent(evidence_date_strs, transaction_date: datetime) -> Optional[bool]:
    """Best-effort check that a mentioned date isn't before the transaction
    date (a common contradiction signal, e.g. a 'delivered on' date that
    predates the purchase itself)."""
    for raw in evidence_date_strs:
        for fmt in ("%Y-%m-%d", "%m/%d/%Y", "%m/%d/%y", "%B %d, %Y", "%b %d, %Y"):
            try:
                d = datetime.strptime(raw.replace(",", ""), fmt.replace(",", ""))
                return d.date() >= transaction_date.date()
            except ValueError:
                continue
    return None
