// src/api.js  –  thin wrapper around the FastAPI backend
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
    modelInfo: () => request('/model/info'),
    demoLeads: () => request('/leads/demo'),
    predict: (body) => request('/predict', { method: 'POST', body: JSON.stringify(body) }),
    predictBatch: (body) => request('/predict/batch', { method: 'POST', body: JSON.stringify(body) }),
    createLead: (body) => request('/leads', { method: 'POST', body: JSON.stringify(body) }),
    listLeads: (limit = 50) => request(`/leads?limit=${encodeURIComponent(limit)}`),
    getLead: (id) => request(`/leads/${encodeURIComponent(id)}`),
}
