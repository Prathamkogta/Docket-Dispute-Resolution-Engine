import { useEffect, useState } from 'react'
import { api } from '../api'
import StatusBadge from './StatusBadge'

export default function Dashboard({ onOpenCase, onNewCase }) {
  const [cases, setCases] = useState(null)
  const [error, setError] = useState(null)

  useEffect(() => {
    api.listDisputes().then(setCases).catch((e) => setError(e.message))
  }, [])


  return (
    <div className="main">
      <div className="page-header">
        <div>
          <h1 className="page-title">Docket</h1>
          <div className="page-sub">Open and resolved disputes, weighed and explained.</div>
        </div>
        <button className="btn-primary" onClick={onNewCase}>File a new dispute</button>
      </div>

      {error && <div className="error-banner">Couldn't reach the API — {error}</div>}

      {!cases && !error && <div className="loading">Loading cases…</div>}

      {cases && cases.length === 0 && (
        <div className="empty-state">
          <h3>No disputes on the docket yet</h3>
          <p>File one to see auto-gathered evidence and a weighed resolution.</p>
        </div>
      )}

      {cases && cases.length > 0 && (
        <div className="case-list">
          {cases.map((c) => {
            const reasonStr = String(c.reason_code || '').replace(/_/g, ' ')
            const amtStr = Number(c.transaction_amount || 0).toFixed(2)
            return (
              <div className="case-row" key={c.id} onClick={() => onOpenCase(c.id)}>
                <div>
                  <div className="case-parties">
                    {c.card_member_name} <span className="vs">vs.</span> {c.merchant_name}
                  </div>
                  <div className="case-meta">
                    {reasonStr} · case {c.id} · updated{' '}
                    {new Date(c.updated_at).toLocaleDateString()}
                  </div>
                </div>
                <div className="amount">${amtStr}</div>
                <StatusBadge status={c.status} />
              </div>
            )
          })}
        </div>
      )}

    </div>
  )
}
