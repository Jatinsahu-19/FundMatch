// FundMatch — API service layer
// All calls go through this file so the base URL is in one place.
//
// Development (`npm run dev`): frontend/.env sets VITE_API_BASE_URL=/api/v1
// and Vite proxies /api → http://127.0.0.1:8000 (see vite.config.js), so the
// local backend on localhost:8000 is used only in development.
//
// Production (`npm run build`): frontend/.env.production sets
// VITE_API_BASE_URL=https://fundwise-ai-production.up.railway.app/api/v1
// (Railway backend, /api/v1 prefix preserved). If no env var is set in a
// production build, the Railway URL below is the default. A host-provided
// VITE_API_BASE_URL always overrides both.

const BASE =
  import.meta.env.VITE_API_BASE_URL ||
  (import.meta.env.PROD
    ? 'https://fundwise-ai-production.up.railway.app/api/v1'
    : '/api/v1')

class ApiError extends Error {
  constructor(message, status, detail) {
    super(message)
    this.name = 'ApiError'
    this.status = status
    this.detail = detail
  }
}

class NetworkError extends Error {
  constructor(message) {
    super(message)
    this.name = 'NetworkError'
    this.isNetworkError = true
  }
}

function getToken() {
  return localStorage.getItem('fw_token')
}

async function request(method, path, body = null) {
  const headers = { 'Content-Type': 'application/json' }
  const token = getToken()
  if (token) headers['Authorization'] = `Bearer ${token}`

  let res
  try {
    res = await fetch(`${BASE}${path}`, {
      method,
      headers,
      body: body ? JSON.stringify(body) : null,
    })
  } catch (err) {
    // Network failure, CORS error, DNS failure, etc.
    throw new NetworkError(
      'Could not reach the backend (Failed to fetch). Start the backend on http://127.0.0.1:8000, open the app at http://127.0.0.1:5173 (not localhost), then retry. Check http://127.0.0.1:8000/api/v1/health.'
    )
  }

  if (!res.ok) {
    let detail = res.statusText
    try {
      const body = await res.json()
      detail = body.detail || body.message || JSON.stringify(body).slice(0, 200)
    } catch {
      // Not JSON — use status text
    }
    throw new ApiError(`HTTP ${res.status}: ${detail}`, res.status, detail)
  }

  return res.json()
}

export { ApiError, NetworkError }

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
