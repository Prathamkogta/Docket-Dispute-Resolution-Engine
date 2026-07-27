import { useEffect, useState, useRef } from 'react'
import { api } from '../api'
import StatusBadge from './StatusBadge'

// Evidence types that accept file uploads
const FILE_UPLOAD_TYPES = new Set([
  'photo_or_document',
  'receipt_or_invoice',
  'delivery_tracking',
  'transaction_record',
  'authorization_record',
  'card_imprint',
  'communication_log',
  'other',
])

const EVIDENCE_TYPES = [
  ['transaction_record', 'Transaction record'],
  ['delivery_tracking', 'Delivery tracking'],
  ['communication_log', 'Communication log'],
  ['refund_policy', 'Refund policy reference'],
  ['prior_dispute_history', 'Prior dispute history'],
  ['receipt_or_invoice', 'Receipt or invoice'],
  ['photo_or_document', 'Photo or document'],
  ['written_statement', 'Written statement'],
  ['authorization_record', 'Authorisation / AVS-CVV record'],
  ['card_imprint', 'Card imprint'],
  ['other', 'Other (specify below)'],
]

const ACCEPTED_EXTENSIONS = '.pdf,.doc,.docx,.jpg,.jpeg,.png,.bmp,.tiff,.tif,.webp,.txt'

const RESOLVED_STATUSES = new Set([
  'resolved_favor_card_member', 'resolved_favor_merchant', 'resolved_split', 'needs_human_review',
])

export default function CaseDetail({ caseId, onBack }) {
  const [dispute, setDispute] = useState(null)
  const [error, setError] = useState(null)
  const [resolving, setResolving] = useState(false)

  // Evidence form state
  const [evSource, setEvSource] = useState('card_member')
  const [evType, setEvType] = useState('written_statement')
  const [evContent, setEvContent] = useState('')
  const [customLabel, setCustomLabel] = useState('')
  const [selectedFile, setSelectedFile] = useState(null)
  const [dragOver, setDragOver] = useState(false)
  const [submittingEv, setSubmittingEv] = useState(false)
  const [ocrStatus, setOcrStatus] = useState(null) // 'processing' | 'done' | null
  const fileInputRef = useRef(null)

  useEffect(() => {
    if (!caseId) return
    api.getDispute(caseId)
      .then(setDispute)
      .catch((e) => setError(e.message))
  }, [caseId])

  const showFileUpload = FILE_UPLOAD_TYPES.has(evType)
  const showCustomLabel = evType === 'other'

  const handleFileChange = (file) => {
    if (!file) return
    setSelectedFile(file)
  }

  const handleDrop = (e) => {
    e.preventDefault()
    setDragOver(false)
    const file = e.dataTransfer.files[0]
    if (file) handleFileChange(file)
  }

  const clearFile = () => {
    setSelectedFile(null)
    if (fileInputRef.current) fileInputRef.current.value = ''
  }

  const submitEvidence = async (e) => {
    e.preventDefault()
    setSubmittingEv(true)
    setError(null)

    try {
      let updated

      if (selectedFile && showFileUpload) {
        setOcrStatus('processing')
        const fd = new FormData()
        fd.append('source', evSource)
        fd.append('evidence_type', evType)
        fd.append('content', evContent)
        if (customLabel) fd.append('custom_label', customLabel)
        fd.append('file', selectedFile)
        updated = await api.uploadEvidence(caseId, fd)
        setOcrStatus('done')
      } else {
        const content = evContent.trim()
        if (!content) { setError('Please enter evidence details or attach a file.'); return }
        updated = await api.addEvidence(caseId, {
          source: evSource,
          evidence_type: evType,
          content,
          custom_label: customLabel || undefined,
        })
      }

      setDispute(updated)
      setEvContent('')
      setCustomLabel('')
      clearFile()
      setTimeout(() => setOcrStatus(null), 3000)
    } catch (err) {
      setError(err.message)
      setOcrStatus(null)
    } finally {
      setSubmittingEv(false)
    }
  }

  const resolve = async () => {
    setResolving(true)
    try {
      const updated = await api.resolveDispute(caseId)
      setDispute(updated)
    } catch (e) {
      setError(e.message)
    } finally {
      setResolving(false)
    }
  }

  if (error) return (
    <div className="main">
      <div className="error-banner">{error}</div>
      <button className="back-link" onClick={onBack}>← Back to docket</button>
    </div>
  )
  if (!dispute) return <div className="main"><div className="loading">Loading case…</div></div>

  const isResolved = RESOLVED_STATUSES.has(dispute.status)
  const evidenceList = dispute.evidence || []
  const amount = Number(dispute.transaction_amount || 0).toFixed(2)
  const reasonCodeStr = String(dispute.reason_code || '').replace(/_/g, ' ')

  return (
    <div className="main">
      <button className="back-link" onClick={onBack}>← Back to docket</button>

      <div className="page-header">
        <div>
          <h1 className="page-title">{dispute.card_member_name} vs. {dispute.merchant_name}</h1>
          <div className="page-sub">
            ${amount} · {reasonCodeStr} · case {dispute.id}
          </div>
        </div>
        <StatusBadge status={dispute.status} />
      </div>

      <div className="detail-grid">
        <div>
          <div className="panel">
            <h2>Card member statement</h2>
            <div className="statement-block">&ldquo;{dispute.card_member_statement}&rdquo;</div>
          </div>

          <div className="panel">
            <h2>Evidence ledger</h2>
            {evidenceList.length === 0 && <div className="helptext">No evidence submitted yet.</div>}
            {evidenceList.map((ev) => {
              const srcStr = String(ev.source || '').replace(/_/g, ' ')
              const typeLabel = ev.custom_label
                ? `other — ${ev.custom_label}`
                : String(ev.evidence_type || '').replace(/_/g, ' ')
              return (
                <div className="ledger-item" key={ev.id}>
                  <div className="ledger-line">
                    <div className="ledger-desc">
                      <span className={`ledger-source src-${ev.source}`}>{srcStr}</span>
                      {typeLabel}
                      {ev.file_name && (
                        <span className="ocr-tag" title={`Extracted from: ${ev.file_name}`}>
                          📎 {ev.file_name}
                        </span>
                      )}
                    </div>
                    {ev.weighted_score !== null && ev.weighted_score !== undefined && (
                      <div className="ledger-score">
                        {ev.base_weight}×{ev.confidence}
                        {ev.contradiction_penalty > 0 ? ` −${ev.contradiction_penalty}` : ''} = {ev.weighted_score}
                      </div>
                    )}
                  </div>
                  <div className="ledger-content">{ev.content}</div>
                </div>
              )
            })}
          </div>

          {!isResolved && (
            <div className="panel">
              <h2>Submit evidence</h2>
              <form onSubmit={submitEvidence}>
                <div className="field-row">
                  <div className="field">
                    <label>Submitting as</label>
                    <select value={evSource} onChange={(e) => setEvSource(e.target.value)}>
                      <option value="card_member">Card member</option>
                      <option value="merchant">Merchant</option>
                    </select>
                  </div>
                  <div className="field">
                    <label>Evidence type</label>
                    <select value={evType} onChange={(e) => { setEvType(e.target.value); clearFile(); setCustomLabel('') }}>
                      {EVIDENCE_TYPES.map(([v, l]) => <option key={v} value={v}>{l}</option>)}
                    </select>
                  </div>
                </div>

                {/* Custom label field for "Other" */}
                {showCustomLabel && (
                  <div className="field">
                    <label>Evidence label <span style={{ color: 'var(--danger)' }}>*</span></label>
                    <input
                      required
                      value={customLabel}
                      onChange={(e) => setCustomLabel(e.target.value)}
                      placeholder="e.g. Signed rental agreement, Email thread, Bank statement…"
                    />
                    <div className="helptext">Describe what this evidence is, so the reviewer understands it.</div>
                  </div>
                )}

                <div className="field">
                  <label>Details / context</label>
                  <textarea
                    value={evContent}
                    onChange={(e) => setEvContent(e.target.value)}
                    placeholder={
                      showFileUpload
                        ? 'Optional — add any extra context, dates, or reference numbers not in the file.'
                        : 'Include specific dates, order numbers, or tracking numbers — verifiable details carry more weight.'
                    }
                    required={!showFileUpload}
                  />
                </div>

                {/* File upload zone */}
                {showFileUpload && (
                  <div className="field">
                    <label>Attach file <span className="helptext" style={{ textTransform: 'none', marginLeft: 6 }}>(PDF, DOCX, JPG, PNG, TXT)</span></label>
                    {!selectedFile ? (
                      <div
                        className={`file-drop-zone${dragOver ? ' drag-over' : ''}`}
                        onDragOver={(e) => { e.preventDefault(); setDragOver(true) }}
                        onDragLeave={() => setDragOver(false)}
                        onDrop={handleDrop}
                        onClick={() => fileInputRef.current?.click()}
                      >
                        <div className="file-drop-icon">📂</div>
                        <div className="file-drop-text">
                          Drag &amp; drop a file here, or <span className="file-drop-link">browse</span>
                        </div>
                        <div className="file-drop-hint">PDF, DOCX, JPG, PNG, TXT · max 10 MB</div>
                        <input
                          ref={fileInputRef}
                          type="file"
                          accept={ACCEPTED_EXTENSIONS}
                          style={{ display: 'none' }}
                          onChange={(e) => handleFileChange(e.target.files[0])}
                        />
                      </div>
                    ) : (
                      <div className="file-selected">
                        <span className="file-selected-icon">📄</span>
                        <span className="file-selected-name">{selectedFile.name}</span>
                        <span className="file-selected-size">
                          {(selectedFile.size / 1024).toFixed(0)} KB
                        </span>
                        <button type="button" className="file-clear-btn" onClick={clearFile} title="Remove file">✕</button>
                      </div>
                    )}
                  </div>
                )}

                {ocrStatus === 'processing' && (
                  <div className="ocr-status">⏳ Extracting text from file…</div>
                )}
                {ocrStatus === 'done' && (
                  <div className="ocr-status ocr-done">✓ File parsed and added to evidence ledger</div>
                )}

                <button
                  className="btn-secondary"
                  type="submit"
                  disabled={submittingEv || (showFileUpload && !selectedFile && !evContent.trim())}
                >
                  {submittingEv ? (selectedFile ? 'Parsing & adding…' : 'Adding…') : 'Add evidence'}
                </button>
              </form>
            </div>
          )}
        </div>

        <div>
          <div className="panel">
            <h2>Resolution</h2>
            {dispute.card_member_score != null ? (
              <>
                <div className="scale">
                  <div className="scale-labels">
                    <span className="cm">{dispute.card_member_score}%</span>
                    <span className="mc">{dispute.merchant_score}%</span>
                  </div>
                  <div className="scale-track">
                    <div className="scale-cm" style={{ width: `${dispute.card_member_score}%` }} />
                    <div className="scale-mc" style={{ width: `${dispute.merchant_score}%` }} />
                  </div>
                  <div className="scale-names">
                    <span>Card member</span>
                    <span>Merchant</span>
                  </div>
                </div>
                <div className="decision-summary">{dispute.decision_summary}</div>
                <div className="confidence-tag">model confidence: {dispute.confidence}</div>
              </>
            ) : (
              <>
                <div className="helptext" style={{ marginBottom: 14 }}>
                  Not yet resolved. Add evidence from both sides, then run the fair-weighing model.
                </div>
                <button className="btn-primary" onClick={resolve} disabled={resolving}>
                  {resolving ? 'Weighing evidence…' : 'Run resolution'}
                </button>
              </>
            )}
          </div>
        </div>
      </div>
    </div>
  )
}
