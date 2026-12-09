// Matching Page — run the AI matching pipeline and view ranked results
import { useState, useEffect } from 'react'
import { Link } from 'react-router-dom'
import { api } from '../services/api'
import { Spinner, ErrorAlert, EligibilityBadge, ScoreBar, formatINR } from '../components/shared'

export default function MatchingPage() {
  const [results, setResults] = useState(null)
  const [loading, setLoading] = useState(false)
  const [loadingCached, setLoadingCached] = useState(true)
  const [error, setError] = useState('')
  const [selected, setSelected] = useState([])
  const [compareData, setCompareData] = useState(null)
  const [comparing, setComparing] = useState(false)

  // Load cached results on mount
  useEffect(() => {
    api.getMatchingResults()
      .then(r => { if (r.matched?.length) setResults(r) })
      .catch(() => {})
      .finally(() => setLoadingCached(false))
  }, [])

  const runMatch = async () => {
    setLoading(true)
    setError('')
    setResults(null)
    setCompareData(null)
    try {
      const r = await api.runMatching()
      setResults(r)
    } catch (err) {
      setError(err.message)
    } finally {
      setLoading(false)
    }
  }

  const toggleSelect = (id) => {
    setSelected(prev =>
      prev.includes(id) ? prev.filter(x => x !== id) : prev.length < 4 ? [...prev, id] : prev
    )
  }

  const doCompare = async () => {
    if (selected.length < 2) return
    setComparing(true)
    try {
      const r = await api.compareOpportunities(selected)
      setCompareData(r.comparison)
    } catch (err) {
      setError(err.message)
    } finally {
      setComparing(false)
    }
  }

  const matched = results?.matched || []

  return (
    <div className="page">
      <div className="container">
        <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', marginBottom: '1.5rem', flexWrap: 'wrap', gap: '1rem' }}>
          <div>
            <h1>Funding Matches</h1>
            <p style={{ color: 'var(--muted)' }}>
              {matched.length > 0
                ? `${matched.length} opportunities scored for your profile`
                : 'Run matching to see ranked funding opportunities'}
            </p>
          </div>
          <button onClick={runMatch} className="btn btn-primary btn-lg" disabled={loading}>
            {loading ? <><span className="spinner" style={{ width: 16, height: 16 }} /> Running...</> : '🎯 Run Matching'}
          </button>
        </div>

        <ErrorAlert message={error} />

        {loading && <Spinner message="Running all 5 agents — evaluating eligibility and scoring..." />}

        {!loading && matched.length === 0 && !loadingCached && (
          <div className="empty-state card">
            <h3>No results yet</h3>
            <p>Click "Run Matching" to analyse all funding opportunities against your startup profile.</p>
            <p style={{ marginTop: '0.5rem', fontSize: '0.85rem' }}>
              <Link to="/onboarding">Make sure your startup profile is complete first.</Link>
            </p>
          </div>
        )}

        {matched.length > 0 && (
          <>
            {/* Deadline summary */}
            {results?.deadline_summary && (
              <div style={{ display: 'flex', gap: '1rem', marginBottom: '1.5rem', flexWrap: 'wrap' }}>
                {Object.entries(results.deadline_summary).map(([k, v]) => (
                  <div key={k} className="card" style={{ flex: 1, minWidth: 100, textAlign: 'center', padding: '0.75rem' }}>
                    <div style={{ fontSize: '1.4rem', fontWeight: 700 }}>{v}</div>
                    <div style={{ fontSize: '0.78rem', color: 'var(--muted)' }}>{k.replace('_', ' ')}</div>
                  </div>
                ))}
              </div>
            )}

            {/* Compare bar */}
            {selected.length > 0 && (
              <div className="alert alert-info" style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                <span>{selected.length} selected for comparison</span>
                <div style={{ display: 'flex', gap: '0.5rem' }}>
                  <button onClick={doCompare} className="btn btn-primary btn-sm" disabled={selected.length < 2 || comparing}>
                    {comparing ? 'Comparing...' : 'Compare Selected'}
                  </button>
                  <button onClick={() => { setSelected([]); setCompareData(null) }} className="btn btn-secondary btn-sm">Clear</button>
                </div>
              </div>
            )}

            {/* Comparison table */}
            {compareData && (
              <div className="card" style={{ marginBottom: '1.5rem', overflowX: 'auto' }}>
                <h3 style={{ marginBottom: '1rem' }}>Side-by-Side Comparison</h3>
                <table style={{ width: '100%', borderCollapse: 'collapse', fontSize: '0.85rem' }}>
                  <thead>
                    <tr style={{ background: 'var(--surface)' }}>
                      <th style={th}>Feature</th>
                      {compareData.map(c => <th key={c.opportunity_id} style={th}>{c.title}</th>)}
                    </tr>
                  </thead>
                  <tbody>
                    {[
                      ['Type', c => c.funding_type],
                      ['Max Funding', c => c.funding_amount_max_inr ? formatINR(c.funding_amount_max_inr) : '—'],
                      ['Deadline', c => c.is_rolling ? 'Rolling' : c.deadline || '—'],
                      ['Domains', c => c.eligible_domains?.join(', ')],
                      ['Stages', c => c.eligible_stages?.map(s => s.replace('_',' ')).join(', ')],
                      ['Mandatory', c => c.mandatory_conditions?.[0] || 'None'],
                    ].map(([label, fn]) => (
                      <tr key={label}>
                        <td style={td}><strong>{label}</strong></td>
                        {compareData.map(c => <td key={c.opportunity_id} style={td}>{fn(c)}</td>)}
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}

            {/* Results list */}
            <div style={{ display: 'flex', flexDirection: 'column', gap: '1rem' }}>
              {matched.map((m, i) => (
                <MatchCard key={m.opportunity_id} match={m} rank={i + 1}
                  selected={selected.includes(m.opportunity_id)}
                  onToggle={() => toggleSelect(m.opportunity_id)} />
              ))}
            </div>
          </>
        )}
      </div>
    </div>
  )
}

const th = { padding: '0.5rem 0.75rem', textAlign: 'left', borderBottom: '1px solid var(--border)', fontWeight: 600 }
const td = { padding: '0.5rem 0.75rem', borderBottom: '1px solid var(--border)', verticalAlign: 'top' }

function MatchCard({ match, rank, selected, onToggle }) {
  const [open, setOpen] = useState(false)
  const scores = match.scores || {}
  const overall = Math.round((scores.overall_score || 0) * 100)

  return (
    <div className="card" style={{ borderLeft: `4px solid ${overall >= 70 ? 'var(--success)' : overall >= 40 ? 'var(--warning)' : 'var(--danger)'}` }}>
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start', flexWrap: 'wrap', gap: '0.75rem' }}>
        <div style={{ flex: 1 }}>
          <div style={{ display: 'flex', alignItems: 'center', gap: '0.5rem', marginBottom: '0.3rem', flexWrap: 'wrap' }}>
            <span style={{ color: 'var(--muted)', fontSize: '0.8rem' }}>#{rank}</span>
            <span style={{ fontWeight: 600 }}>{match.opportunity_title}</span>
            <EligibilityBadge status={match.eligibility_status} />
          </div>
          <div style={{ color: 'var(--muted)', fontSize: '0.85rem' }}>{match.opportunity_organization}</div>
          {match.mandatory_failed?.length > 0 && (
            <div className="alert alert-error" style={{ marginTop: '0.5rem', padding: '0.4rem 0.75rem', fontSize: '0.82rem' }}>
              Mandatory condition failed: {match.mandatory_failed[0]}
            </div>
          )}
        </div>
        <div style={{ textAlign: 'right' }}>
          <div style={{ fontSize: '1.6rem', fontWeight: 700, color: overall >= 70 ? 'var(--success)' : overall >= 40 ? 'var(--warning)' : 'var(--danger)' }}>
            {overall}%
          </div>
          <div style={{ fontSize: '0.75rem', color: 'var(--muted)' }}>match score</div>
        </div>
      </div>

      <div style={{ marginTop: '0.75rem', display: 'flex', gap: '0.5rem', flexWrap: 'wrap' }}>
        <button onClick={() => setOpen(!open)} className="btn btn-secondary btn-sm">
          {open ? 'Hide Details' : 'Score Breakdown'}
        </button>
        <Link to={`/opportunities/${match.opportunity_id}`} className="btn btn-secondary btn-sm">View Scheme</Link>
        <a href={match.opportunity_url} target="_blank" rel="noreferrer" className="btn btn-secondary btn-sm">Apply ↗</a>
        <button onClick={onToggle} className={`btn btn-sm ${selected ? 'btn-primary' : 'btn-secondary'}`}>
          {selected ? '✓ Selected' : 'Compare'}
        </button>
      </div>

      {open && (
        <div style={{ marginTop: '1rem', padding: '1rem', background: 'var(--surface)', borderRadius: 'var(--radius)' }}>
          <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '0 1.5rem' }}>
            <ScoreBar score={scores.domain_match || 0} label="Domain Match (25%)" />
            <ScoreBar score={scores.stage_match || 0} label="Stage Match (25%)" />
            <ScoreBar score={scores.eligibility_match || 0} label="Eligibility (30%)" />
            <ScoreBar score={scores.location_match || 0} label="Location Match (10%)" />
            <ScoreBar score={scores.funding_range_match || 0} label="Funding Range (10%)" />
          </div>
          <p style={{ marginTop: '0.75rem', fontSize: '0.85rem', color: 'var(--muted)' }}>
            {match.eligibility_explanation}
          </p>
        </div>
      )}
    </div>
  )
}
