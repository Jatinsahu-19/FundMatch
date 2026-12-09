// FundWise AI — API service layer
// All calls go through this file so the base URL is in one place.
//
// In development, Vite proxies /api → http://localhost:8000 (see vite.config.js),
// so BASE defaults to '/api/v1'. In production, set VITE_API_BASE_URL to the
// Code Engine backend URL (e.g. https://fundwise-backend.xxx.codeengine.appdomain.cloud/api/v1)
// via frontend/.env.production or your static host's env vars.

const BASE = import.meta.env.VITE_API_BASE_URL || '/api/v1'

function getToken() {
  return localStorage.getItem('fw_token')
}

async function request(method, path, body = null) {
  const headers = { 'Content-Type': 'application/json' }
  const token = getToken()
  if (token) headers['Authorization'] = `Bearer ${token}`

  const res = await fetch(`${BASE}${path}`, {
    method,
    headers,
    body: body ? JSON.stringify(body) : null,
  })

  if (!res.ok) {
    const err = await res.json().catch(() => ({ detail: res.statusText }))
    throw new Error(err.detail || `HTTP ${res.status}`)
  }
  return res.json()
}

export const api = {
  // Auth
  register: (data) => request('POST', '/auth/register', data),
  login: (data) => request('POST', '/auth/login', data),
  me: () => request('GET', '/auth/me'),

  // Startup profile
  createProfile: (data) => request('POST', '/startups/profile', data),
  getProfile: () => request('GET', '/startups/profile'),
  updateProfile: (data) => request('PUT', '/startups/profile', data),

  // Opportunities
  listOpportunities: (params = {}) => {
    const q = new URLSearchParams(params).toString()
    return request('GET', `/opportunities${q ? '?' + q : ''}`)
  },
  getOpportunity: (id) => request('GET', `/opportunities/${id}`),
  searchOpportunities: (q, limit = 5) =>
    request('GET', `/opportunities/search?q=${encodeURIComponent(q)}&limit=${limit}`),
  getDeadlines: () => request('GET', '/opportunities/deadlines'),

  // Matching
  runMatching: () => request('POST', '/matching/run'),
  getMatchingResults: () => request('GET', '/matching/results'),
  compareOpportunities: (ids) =>
    request('GET', `/matching/compare?ids=${ids.join(',')}`),
  getDeadlineSummary: () => request('GET', '/matching/deadlines'),

  // Proposals
  askQuestion: (question, top_k = 3) =>
    request('POST', '/proposals/ask', { question, top_k }),
  generateProposal: (startup_id, opportunity_id) =>
    request('POST', '/proposals/generate', { startup_id, opportunity_id }),
  listProposals: () => request('GET', '/proposals'),
  getProposal: (id) => request('GET', `/proposals/${id}`),
  updateProposal: (id, data) => request('PUT', `/proposals/${id}`, data),

  // Health
  health: () => request('GET', '/health'),
  servicesHealth: () => request('GET', '/health/services'),
}
