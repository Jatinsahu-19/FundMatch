// Opportunities Page — browse and search funding schemes
import { useState, useEffect } from 'react'
import { Link, useSearchParams } from 'react-router-dom'
import { api } from '../services/api'
import { Spinner, ErrorAlert, formatINR } from '../components/shared'

const DOMAINS = ['','agritech','edtech','healthtech','fintech','cleantech','manufacturing','other']
const STAGES  = ['','idea','validation','early_stage','growth','scale']

export default function OpportunitiesPage() {
  const [opps, setOpps] = useState([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')
  const [searchQ, setSearchQ] = useState('')
  const [searching, setSearching] = useState(false)
  const [searchResults, setSearchResults] = useState(null)
  const [domain, setDomain] = useState('')
  const [stage, setStage] = useState('')

  useEffect(() => {
    const params = {}
    if (domain) params.domain = domain
    if (stage) params.stage = stage
    setLoading(true)
    api.listOpportunities(params)
      .then(r => setOpps(r.results || []))
      .catch(e => setError(e.message))
      .finally(() => setLoading(false))
    setSearchResults(null)
  }, [domain, stage])

  const doSearch = async (e) => {
    e.preventDefault()
    if (!searchQ.trim()) return
    setSearching(true)
    setSearchResults(null)
    try {
      const r = await api.searchOpportunities(searchQ, 6)
      setSearchResults(r)
    } catch (err) {
      setError(err.message)
    } finally {
      setSearching(false)
    }
  }

  const displayList = searchResults ? searchResults.results : opps

  return (
    <div className="page">
      <div className="container">
        <div style={{ marginBottom: '1.5rem' }}>
          <h1>Funding Opportunities</h1>
          <p style={{ color: 'var(--muted)' }}>{opps.length} verified Indian government schemes</p>
        </div>

        {/* Search bar */}
        <form onSubmit={doSearch} style={{ display: 'flex', gap: '0.5rem', marginBottom: '1.5rem' }}>
          <input
            className="form-control"
            placeholder="Search schemes by keyword (e.g. 'healthtech seed funding')..."
            value={searchQ}
            onChange={e => setSearchQ(e.target.value)}
            style={{ flex: 1 }}
          />
          <button type="submit" className="btn btn-primary" disabled={searching}>
            {searching ? 'Searching...' : 'Search'}
          </button>
          {searchResults && (
            <button type="button" className="btn btn-secondary" onClick={() => { setSearchResults(null); setSearchQ('') }}>
              Clear
            </button>
          )}
        </form>

        {/* Filters */}
        {!searchResults && (
          <div style={{ display: 'flex', gap: '1rem', marginBottom: '1.5rem', flexWrap: 'wrap' }}>
            <select className="form-control" style={{ width: 'auto' }} value={domain} onChange={e => setDomain(e.target.value)}>
              <option value="">All Domains</option>
              {DOMAINS.filter(Boolean).map(d => <option key={d} value={d}>{d}</option>)}
            </select>
            <select className="form-control" style={{ width: 'auto' }} value={stage} onChange={e => setStage(e.target.value)}>
              <option value="">All Stages</option>
              {STAGES.filter(Boolean).map(s => <option key={s} value={s}>{s.replace('_',' ')}</option>)}
            </select>
          </div>
        )}

        {searchResults && (
          <div className="alert alert-info" style={{ marginBottom: '1rem' }}>
            Semantic search results for "<strong>{searchResults.query}</strong>" — {searchResults.total} matches
          </div>
        )}

        <ErrorAlert message={error} />

        {loading ? <Spinner /> : (
          <div style={{ display: 'flex', flexDirection: 'column', gap: '1rem' }}>
            {displayList.length === 0 ? (
              <div className="empty-state"><h3>No opportunities found</h3><p>Try different filters.</p></div>
            ) : displayList.map(opp => (
              <OppCard key={opp._id} opp={opp} />
            ))}
          </div>
        )}
      </div>
    </div>
  )
}

function OppCard({ opp }) {
  return (
    <div className="card" style={{ display: 'flex', justifyContent: 'space-between', gap: '1rem', flexWrap: 'wrap' }}>
      <div style={{ flex: 1 }}>
        <div style={{ display: 'flex', alignItems: 'center', gap: '0.5rem', marginBottom: '0.3rem', flexWrap: 'wrap' }}>
          <span style={{ fontWeight: 600, fontSize: '1rem' }}>{opp.title}</span>
          <span className="badge badge-info">{opp.funding_type}</span>
          {opp.is_rolling && <span className="badge badge-success">Rolling Deadline</span>}
          {opp.relevance_score && (
            <span className="badge badge-muted">Score: {Math.round(opp.relevance_score * 100)}%</span>
          )}
        </div>
        <div style={{ color: 'var(--muted)', fontSize: '0.85rem', marginBottom: '0.5rem' }}>
          {opp.organization} · {opp.ministry}
        </div>
        <div style={{ display: 'flex', gap: '0.5rem', flexWrap: 'wrap' }}>
          {opp.eligible_domains?.slice(0, 3).map(d => (
            <span key={d} className="badge badge-muted">{d}</span>
          ))}
          {opp.eligible_stages?.slice(0, 3).map(s => (
            <span key={s} className="badge badge-muted">{s.replace('_',' ')}</span>
          ))}
        </div>
      </div>
      <div style={{ textAlign: 'right', flexShrink: 0 }}>
        <div style={{ fontWeight: 700, color: 'var(--accent)', marginBottom: '0.3rem' }}>
          {opp.funding_amount_max_inr ? `Up to ${formatINR(opp.funding_amount_max_inr)}` : 'Amount varies'}
        </div>
        <div style={{ fontSize: '0.78rem', color: 'var(--muted)', marginBottom: '0.5rem' }}>
          Verified: {opp.last_verified}
        </div>
        <Link to={`/opportunities/${opp._id}`} className="btn btn-secondary btn-sm">View Details →</Link>
      </div>
    </div>
  )
}
