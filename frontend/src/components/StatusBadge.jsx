const LABELS = {
  submitted: 'Submitted',
  gathering_evidence: 'Gathering Evidence',
  under_review: 'Under Review',
  resolved_favor_card_member: 'Resolved · Card Member',
  resolved_favor_merchant: 'Resolved · Merchant',
  resolved_split: 'Resolved · Split',
  needs_human_review: 'Needs Human Review',
}

export default function StatusBadge({ status }) {
  return (
    <span className={`status-pill status-${status}`}>
      <span className="dot" />
      {LABELS[status] || status}
    </span>
  )
}
