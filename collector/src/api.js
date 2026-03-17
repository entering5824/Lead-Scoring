const BASE = 'http://localhost:8000'

async function request(path, opts = {}) {
  const res = await fetch(`${BASE}${path}`, {
    headers: { 'Content-Type': 'application/json' },
    ...opts,
  })
  if (!res.ok) {
    const err = await res.json().catch(() => ({}))
    throw new Error(err.detail || `HTTP ${res.status}`)
  }
  return res.json()
}

export const api = {
  health: () => request('/'),
  createLead: (body) => request('/leads', { method: 'POST', body: JSON.stringify(body) }),
  listLeads: (limit = 50) => request(`/leads?limit=${encodeURIComponent(limit)}`),
}

