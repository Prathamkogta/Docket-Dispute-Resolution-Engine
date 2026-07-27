import { useEffect, useState } from 'react'
import { api } from '../api'

const EMPTY = {
  card_member_name: '',
  merchant_name: '',
  transaction_amount: '',
  transaction_date: '',
  reason_code: '',
  card_member_statement: '',
}

export default function NewDispute({ onCreated, onCancel }) {
  const [reasonCodes, setReasonCodes] = useState({})
  const [form, setForm] = useState(EMPTY)
  const [submitting, setSubmitting] = useState(false)
  const [error, setError] = useState(null)

  useEffect(() => {
    api.listReasonCodes().then(setReasonCodes).catch(() => {})
  }, [])

  const update = (key) => (e) => setForm({ ...form, [key]: e.target.value })

  const submit = async (e) => {
    e.preventDefault()
    setSubmitting(true)
    setError(null)
    try {
      const payload = {
        ...form,
        transaction_amount: parseFloat(form.transaction_amount),
        transaction_date: new Date(form.transaction_date).toISOString(),
      }
      const dispute = await api.createDispute(payload)
      onCreated(dispute.id)
    } catch (e) {
      setError(e.message)
      setSubmitting(false)
    }
  }

  return (
    <div className="main">
      <button className="back-link" onClick={onCancel}>← Back to docket</button>
      <div className="page-header">
        <div>
          <h1 className="page-title">File a dispute</h1>
          <div className="page-sub">
            The transaction record is auto-attached as evidence the moment you submit.
          </div>
        </div>
      </div>

      {error && <div className="error-banner">{error}</div>}

      <form className="form-card" onSubmit={submit}>
        <div className="field-row">
          <div className="field">
            <label>Card member name</label>
            <input required value={form.card_member_name} onChange={update('card_member_name')} placeholder="Jordan Lee" />
          </div>
          <div className="field">
            <label>Merchant name</label>
            <input required value={form.merchant_name} onChange={update('merchant_name')} placeholder="Aria Goods Co." />
          </div>
        </div>

        <div className="field-row">
          <div className="field">
            <label>Transaction amount (USD)</label>
            <input required type="number" step="0.01" min="0" value={form.transaction_amount} onChange={update('transaction_amount')} placeholder="129.00" />
          </div>
          <div className="field">
            <label>Transaction date</label>
            <input required type="date" value={form.transaction_date} onChange={update('transaction_date')} />
          </div>
        </div>

        <div className="field">
          <label>Reason code</label>
          <select required value={form.reason_code} onChange={update('reason_code')}>
            <option value="" disabled>Select a reason…</option>
            {Object.entries(reasonCodes).map(([code, meta]) => (
              <option key={code} value={code}>{meta.label}</option>
            ))}
          </select>
          <div className="helptext">Determines which evidence types the fair-weighing model treats as decisive.</div>
        </div>

        <div className="field">
          <label>Card member statement</label>
          <textarea required value={form.card_member_statement} onChange={update('card_member_statement')}
            placeholder="Describe what happened. Specific dates, order numbers, and confirmations strengthen the evidence weighing." />
        </div>

        <button className="btn-primary" type="submit" disabled={submitting}>
          {submitting ? 'Filing…' : 'File dispute'}
        </button>
      </form>
    </div>
  )
}
