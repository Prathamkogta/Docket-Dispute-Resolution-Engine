"""
Australian Merchant Chargeback Reason Codes, sourced from the American
Express Chargeback Code Guide provided with the challenge brief.

Each entry is paraphrased from the guide's "Chargeback Reason" and
"Requirements to challenge a dispute" sections into a structure the
scoring engine can act on:
  - decisive_evidence: which of our EvidenceType values the guide's
    "requirements to challenge" section actually turns on for this code
  - card_member_must_show / merchant_must_show: what each side needs to
    prove, in plain language, used to prompt evidence submission in the UI

dispute_window_days / challenge_window_days come directly from the guide
("Maximum time a dispute can be raised" / "Maximum time to challenge a
dispute") -- 120 and 20 days respectively for every code in the current
guide.
"""

REASON_CODES = {
    "4507": {
        "label": "Incorrect Transaction Amount Or PAN Presented",
        "decisive_evidence": ["transaction_record", "card_imprint", "authorization_record"],
        "card_member_must_show": "The amount charged differs from what was agreed, or the card number used isn't theirs.",
        "merchant_must_show": "The transaction amount was correct and approved, or a card imprint confirming the account number.",
        "dispute_window_days": 120, "challenge_window_days": 20,
    },
    "4512": {
        "label": "Multiple Processing",
        "decisive_evidence": ["transaction_record"],
        "card_member_must_show": "The same purchase was charged more than once.",
        "merchant_must_show": "Each charge corresponds to a distinct, valid transaction.",
        "dispute_window_days": 120, "challenge_window_days": 20,
    },
    "4513": {
        "label": "Credit Not Presented",
        "decisive_evidence": ["refund_policy", "communication_log", "receipt_or_invoice"],
        "card_member_must_show": "Written acknowledgement of a credit owed, or a return/cancellation made in line with the merchant's policy.",
        "merchant_must_show": "The credit was already processed, or the return/cancellation didn't meet the stated policy.",
        "dispute_window_days": 120, "challenge_window_days": 20,
    },
    "4515": {
        "label": "Paid Through Other Means",
        "decisive_evidence": ["receipt_or_invoice", "transaction_record"],
        "card_member_must_show": "Proof the charge was already paid directly to the merchant by another method.",
        "merchant_must_show": "The card payment was unrelated to any separate direct payment.",
        "dispute_window_days": 120, "challenge_window_days": 20,
    },
    "4516": {
        "label": "Request For Support Not Fulfilled",
        "decisive_evidence": ["communication_log", "receipt_or_invoice"],
        "card_member_must_show": "N/A — raised when Amex requested support documents and the merchant never responded.",
        "merchant_must_show": "Proof that documentation was actually sent, or that the request itself was invalid.",
        "dispute_window_days": 120, "challenge_window_days": 20,
    },
    "4517": {
        "label": "Request For Support Illegible / Incomplete",
        "decisive_evidence": ["receipt_or_invoice", "communication_log"],
        "card_member_must_show": "N/A — raised when the merchant's supporting documents were incomplete, illegible, or irrelevant.",
        "merchant_must_show": "The documentation sent was complete, legible, relevant, and on time.",
        "dispute_window_days": 120, "challenge_window_days": 20,
    },
    "4521": {
        "label": "Invalid Authorisation",
        "decisive_evidence": ["authorization_record", "transaction_record"],
        "card_member_must_show": "N/A — this code turns on whether the merchant held a valid authorisation, not on the card member's account.",
        "merchant_must_show": "A valid authorisation for the full amount, obtained within the required window.",
        "dispute_window_days": 120, "challenge_window_days": 20,
    },
    "4523": {
        "label": "Unassigned Card Member Account Number",
        "decisive_evidence": ["card_imprint", "authorization_record"],
        "card_member_must_show": "The account number charged isn't assigned to them.",
        "merchant_must_show": "A card imprint or authorisation proving the account number was valid.",
        "dispute_window_days": 120, "challenge_window_days": 20,
    },
    "4527": {
        "label": "Missing Imprint",
        "decisive_evidence": ["card_imprint"],
        "card_member_must_show": "They deny participating in the charge.",
        "merchant_must_show": "A physical or electronic card imprint confirming the account number and card member's name.",
        "dispute_window_days": 120, "challenge_window_days": 20,
    },
    "4530": {
        "label": "Currency Discrepancy",
        "decisive_evidence": ["transaction_record", "receipt_or_invoice"],
        "card_member_must_show": "The currency or rate charged didn't match what was agreed.",
        "merchant_must_show": "The currency and rate charged matched what the card member agreed to.",
        "dispute_window_days": 120, "challenge_window_days": 20,
    },
    "4534": {
        "label": "Multiple ROCs",
        "decisive_evidence": ["receipt_or_invoice", "prior_dispute_history"],
        "card_member_must_show": "They deny this charge despite having transacted with the merchant before.",
        "merchant_must_show": "Itemised records linking the card member to each charge and proving all are valid and distinct.",
        "dispute_window_days": 120, "challenge_window_days": 20,
    },
    "4536": {
        "label": "Late Presentment",
        "decisive_evidence": ["transaction_record"],
        "card_member_must_show": "N/A — this code turns on the merchant's submission timing, not the card member's account.",
        "merchant_must_show": "The charge was submitted within the required timeframe.",
        "dispute_window_days": 120, "challenge_window_days": 20,
    },
    "4540": {
        "label": "Card Not Present",
        "decisive_evidence": ["authorization_record", "delivery_tracking", "communication_log"],
        "card_member_must_show": "They deny placing a mail, phone, or internet order billed to their card.",
        "merchant_must_show": "Address/CVV verification match, a signed delivery receipt, or other compelling evidence linking the order to the card member.",
        "dispute_window_days": 120, "challenge_window_days": 20,
    },
    "4544": {
        "label": "Cancellation Of Recurring Goods / Services",
        "decisive_evidence": ["communication_log", "refund_policy"],
        "card_member_must_show": "Cancellation was requested before the billing date.",
        "merchant_must_show": "No cancellation was received, or it arrived after the billing cutoff.",
        "dispute_window_days": 120, "challenge_window_days": 20,
    },
    "4553": {
        "label": "Not As Described Or Defective Merchandise",
        "decisive_evidence": ["photo_or_document", "communication_log", "written_statement"],
        "card_member_must_show": "The item differs materially from the listing, or arrived damaged or defective.",
        "merchant_must_show": "The listing was accurate, or a repair/replacement/return was already offered per policy.",
        "dispute_window_days": 120, "challenge_window_days": 20,
    },
    "4554": {
        "label": "Goods And Services Not Received",
        "decisive_evidence": ["delivery_tracking", "communication_log"],
        "card_member_must_show": "No delivery confirmation, or delivery well outside a reasonable window.",
        "merchant_must_show": "Proof of delivery or fulfillment to the card member, or evidence linking receipt to them.",
        "dispute_window_days": 120, "challenge_window_days": 20,
        "notes": "Window can extend up to 540 days from transaction date if raised within 120 days of the card member learning goods/services won't arrive.",
    },
    "4750": {
        "label": "Car Rental Charge Non Qualified Or Unsubstantiated",
        "decisive_evidence": ["receipt_or_invoice", "written_statement"],
        "card_member_must_show": "The additional charge (damages, insurance, theft/loss-of-use) wasn't properly substantiated.",
        "merchant_must_show": "A signed damages acknowledgement within policy limits, or proof insurance wasn't purchased or was insufficient.",
        "dispute_window_days": 120, "challenge_window_days": 20,
    },
    "4752": {
        "label": "Credit / Debit Presentment Error",
        "decisive_evidence": ["transaction_record", "receipt_or_invoice"],
        "card_member_must_show": "A charge should have been a credit, or vice versa.",
        "merchant_must_show": "The charge or credit as submitted was correct.",
        "dispute_window_days": 120, "challenge_window_days": 20,
    },
    "4754": {
        "label": "Local Regulatory / Legal Dispute",
        "decisive_evidence": ["written_statement", "communication_log"],
        "card_member_must_show": "A specific consumer-protection law applies, and no other reason code covers the claim.",
        "merchant_must_show": "The cited law doesn't exist or doesn't apply to this charge.",
        "dispute_window_days": 120, "challenge_window_days": 20,
    },
    "4755": {
        "label": "No Valid Authorisation",
        "decisive_evidence": ["authorization_record"],
        "card_member_must_show": "N/A — this code turns on whether a valid authorisation exists, not on the card member's account.",
        "merchant_must_show": "A valid authorisation, or proof the transaction fell within the card's valid date range.",
        "dispute_window_days": 120, "challenge_window_days": 20,
    },
    "4763": {
        "label": "Fraud Full Recourse",
        "decisive_evidence": ["authorization_record", "prior_dispute_history"],
        "card_member_must_show": "They deny authorising the charge.",
        "merchant_must_show": "The merchant wasn't in the Fraud Full Recourse Program at the time, or held a compliant chip transaction certificate.",
        "dispute_window_days": 120, "challenge_window_days": 20,
    },
    "4798": {
        "label": "Fraud Liability Shift – Counterfeit",
        "decisive_evidence": ["transaction_record", "authorization_record"],
        "card_member_must_show": "They deny participating in the charge.",
        "merchant_must_show": "It was a fallback, mail/phone/internet, digital wallet, or contactless transaction that shifts liability away from the merchant.",
        "dispute_window_days": 120, "challenge_window_days": 20,
    },
}


def get_reason_code(code: str) -> dict:
    return REASON_CODES.get(code, {
        "label": "General Dispute",
        "decisive_evidence": ["communication_log", "written_statement"],
        "card_member_must_show": "Supporting facts for the claim.",
        "merchant_must_show": "Supporting facts for the counter-claim.",
        "dispute_window_days": 120, "challenge_window_days": 20,
    })
