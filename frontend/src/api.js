const BASE_URL = import.meta.env.VITE_API_URL || 'http://localhost:8000'

async function request(path, options = {}) {
  const res = await fetch(`${BASE_URL}${path}`, {
    headers: { 'Content-Type': 'application/json' },
    ...options,
  })
  if (!res.ok) {
    const body = await res.text()
    throw new Error(`${res.status} ${res.statusText}: ${body}`)
  }
  return res.json()
}

async function requestMultipart(path, formData) {
  // Do NOT set Content-Type — browser must set it with the boundary string
  const res = await fetch(`${BASE_URL}${path}`, {
    method: 'POST',
    body: formData,
  })
  if (!res.ok) {
    const body = await res.text()
    throw new Error(`${res.status} ${res.statusText}: ${body}`)
  }
  return res.json()
}

export const api = {
  listDisputes: () => request('/disputes'),
  getDispute: (id) => request(`/disputes/${id}`),
  createDispute: (payload) =>
    request('/disputes', { method: 'POST', body: JSON.stringify(payload) }),
  addEvidence: (id, payload) =>
    request(`/disputes/${id}/evidence`, { method: 'POST', body: JSON.stringify(payload) }),
  uploadEvidence: (id, formData) =>
    requestMultipart(`/disputes/${id}/evidence/upload`, formData),
  resolveDispute: (id) => request(`/disputes/${id}/resolve`, { method: 'POST' }),
  listReasonCodes: () => request('/disputes/reason-codes'),
}

