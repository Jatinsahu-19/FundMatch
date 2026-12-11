// Deadlines Page — upcoming deadlines, rolling schemes, expired opportunities
import { useState, useEffect } from 'react'
import { Link } from 'react-router-dom'
import { api } from '../services/api'
import { Spinner, ErrorAlert, formatINR } from '../components/shared'

// Returns how many days until a date string; negative = overdue
function daysUntil(dateStr) {
  if (!dateStr) return null
  const diff = new Date(dateStr) - new Date()
  return Math.ceil(diff / (1000 * 60 * 60 * 24))
}

function urgencyColor(days) {
  if (days === null) return 'var(--muted)'
  if (days < 0) return 'var(--muted)'
  if (days <= 7) return 'var(--danger)'
  if (days <= 30) return 'var(--warning)'
  return 'var(--success)'
}

function urgencyLabel(days) {
  if (days === null) return 'Rolling'
  if (days < 0) return `Expired ${Math.abs(days)}d ago`
  if (days === 0) return 'Closes today!'
  if (days === 1) return '1 day left'
  return `${days} days left`
}

function statusBadge(status) {
  const styles = {
    expired: { label: 'Expired', className: 'badge badge-warning' },
    expiring_soon: { label: 'Urgent ≤7d', className: 'badge badge-danger' },
    upcoming: { label: 'Upcoming ≤30d', className: 'badge badge-warning' },
    future: { label: 'Future >30d', className: 'badge badge-info' },
    rolling: { label: 'Rolling', className: 'badge badge-success' },
  }
  const s = styles[status] || styles.rolling
  return <span className={s.className} style={{ fontSize: '0.72rem' }}>{s.label}</span>
}

export default function DeadlinesPage() {
  const [data, setData] = useState(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')
  const [filter, setFilter] = useState('all') // all | urgent | upcoming | future | rolling | expired

  useEffect(() => {
    api.getDeadlines()
      .then(res => setData(res))
      .catch(err => setError(err.message))
      .finally(() => setLoading(false))
  }, [])

  if (loading) return <div className="page"><div className="container"><Spinner /></div></div>
  if (error) return <div className="page"><div className="container"><ErrorAlert message={error} /></div></div>

  const opportunities = data?.opportunities || []
  const summary = data?.summary || {}

  // Filter
  const filtered = opportunities.filter(op => {
    const days = op.days_remaining
    if (filter === 'urgent') return days !== null && days >= 0 && days <= 7
    if (filter === 'upcoming') return days !== null && days > 7 && days <= 30
    if (filter === 'future') return days !== null && days > 30
    if (filter === 'rolling') return days === null
    if (filter === 'expired') return days !== null && days < 0
    return true
  })

  const filters = [
    { key: 'all', label: `All (${opportunities.length})` },
    { key: 'urgent', label: `Urgent ≤7d (${summary.urgent ?? '—'})` },
    { key: 'upcoming', label: `Upcoming ≤30d (${summary.upcoming ?? '—'})` },
    { key: 'future', label: `Future >30d (${summary.future ?? '—'})` },
    { key: 'rolling', label: `Rolling (${summary.rolling ?? '—'})` },
    { key: 'expired', label: `Expired (${summary.expired ?? '—'})` },
  ]

  // Sort: urgent first (by days asc), then upcoming, future, rolling, expired last
  const sortOrder = { expiring_soon: 0, upcoming: 1, future: 2, rolling: 3, expired: 4 }
  const sorted = filtered
    .slice()
    .sort((a, b) => {
      const sa = sortOrder[a.deadline_status] ?? 5
      const sb = sortOrder[b.deadline_status] ?? 5
      if (sa !== sb) return sa - sb
      // Within same category: by days remaining
      const da = a.days_remaining ?? 999999
      const db = b.days_remaining ?? 999999
      return da - db
    })

  return (
    <div className="page">
      <div className="container">

        {/* Header */}
        <div style={{ marginBottom: '1.5rem' }}>
          <h1>Deadline Tracker</h1>
          <p style={{ color: 'var(--muted)' }}>
            Monitor application windows for all verified funding schemes.
            Deadlines shown are as published — always check the official source.
            <strong style={{ color: 'var(--danger)' }}> [DEMO] </strong>Some records are simulated for UI testing.
          </p>
        </div>

        {/* Summary cards */}
        <div style={{ display: 'flex', gap: '1rem', marginBottom: '1.5rem', flexWrap: 'wrap' }}>
          {[
            { label: 'Urgent ≤7 days', value: summary.urgent ?? 0, color: 'var(--danger)' },
            { label: 'Upcoming ≤30 days', value: summary.upcoming ?? 0, color: 'var(--warning)' },
            { label: 'Future >30 days', value: summary.future ?? 0, color: 'var(--success)' },
            { label: 'Rolling / Open', value: summary.rolling ?? 0, color: 'var(--accent)' },
            { label: 'Expired', value: summary.expired ?? 0, color: 'var(--muted)' },
            { label: 'Total tracked', value: opportunities.length, color: 'var(--text)' },
          ].map(s => (
            <div key={s.label} className="card" style={{ flex: 1, minWidth: 110, textAlign: 'center', padding: '0.75rem 1rem' }}>
              <div style={{ fontSize: '1.6rem', fontWeight: 700, color: s.color }}>{s.value}</div>
              <div style={{ fontSize: '0.78rem', color: 'var(--muted)', marginTop: '0.2rem' }}>{s.label}</div>
            </div>
          ))}
        </div>

        {/* Filter tabs */}
        <div style={{ display: 'flex', gap: '0.5rem', flexWrap: 'wrap', marginBottom: '1.25rem' }}>
          {filters.map(f => (
            <button
              key={f.key}
              onClick={() => setFilter(f.key)}
              className={`btn btn-sm ${filter === f.key ? 'btn-primary' : 'btn-secondary'}`}
            >
              {f.label}
            </button>
          ))}
        </div>

        {/* No results */}
        {sorted.length === 0 && (
          <div className="empty-state card">
            <h3>No opportunities in this category</h3>
            {opportunities.length === 0 ? (
              <p>
                No funding opportunities found in the database.
                Run <Link to="/matching">Funding Matching</Link> to populate data,
                or browse <Link to="/opportunities">all schemes</Link> directly.
              </p>
            ) : (
              <p>Try a different filter.</p>
            )}
          </div>
        )}

        {/* Opportunity deadline cards */}
        {sorted.length > 0 && (
          <div style={{ display: 'flex', flexDirection: 'column', gap: '0.9rem' }}>
            {sorted.map(op => <DeadlineCard key={op._id} op={op} />)}
          </div>
        )}

        {/* Disclaimer */}
        <p style={{ marginTop: '2rem', fontSize: '0.8rem', color: 'var(--muted)', lineHeight: 1.6 }}>
          Deadline information is sourced from official government portals and was verified at the
          time of data collection. Always confirm current deadlines at the official source URL before
          beginning an application. Records marked <strong>[DEMO]</strong> are simulated for UI testing only.
        </p>
      </div>
    </div>
  )
}

function DeadlineCard({ op }) {
  const days = op.days_remaining
  const color = urgencyColor(days)
  const label = urgencyLabel(days)
  const expired = days !== null && days < 0

  return (
    <div className="card" style={{
      display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start',
      flexWrap: 'wrap', gap: '1rem',
      opacity: expired ? 0.65 : 1,
      borderLeft: `4px solid ${color}`,
    }}>
      <div style={{ flex: 1, minWidth: 280 }}>
        <div style={{ display: 'flex', gap: '0.5rem', alignItems: 'center', flexWrap: 'wrap', marginBottom: '0.3rem' }}>
          <span style={{ fontWeight: 600 }}>{op.title}</span>
          {statusBadge(op.deadline_status)}
        </div>
        <div style={{ color: 'var(--muted)', fontSize: '0.85rem' }}>
          {op.organization} · {op.ministry}
        </div>
        {op.funding_amount_max_inr && (
          <div style={{ fontSize: '0.83rem', marginTop: '0.25rem' }}>
            Up to <strong>{formatINR(op.funding_amount_max_inr)}</strong> ({op.funding_type})
          </div>
        )}
        {op.deadline && !op.is_rolling && (
          <div style={{ fontSize: '0.83rem', marginTop: '0.25rem', color: 'var(--muted)' }}>
            Deadline: {new Date(op.deadline).toLocaleDateString('en-IN', {
              day: 'numeric', month: 'long', year: 'numeric'
            })}
          </div>
        )}
        {op.last_verified && (
          <div style={{ fontSize: '0.78rem', color: 'var(--muted)', marginTop: '0.2rem' }}>
            Last verified: {op.last_verified}
          </div>
        )}
      </div>

      {/* Right: countdown + actions */}
      <div style={{ textAlign: 'right', minWidth: 110 }}>
        <div style={{ fontSize: '1.1rem', fontWeight: 700, color }}>{label}</div>
        {!op.is_rolling && days !== null && days >= 0 && (
          <div style={{ fontSize: '0.75rem', color: 'var(--muted)' }}>
            {new Date(op.deadline).toLocaleDateString('en-IN', { month: 'short', day: 'numeric' })}
          </div>
        )}
        <div style={{ display: 'flex', gap: '0.4rem', marginTop: '0.75rem', justifyContent: 'flex-end', flexWrap: 'wrap' }}>
          <Link to={`/opportunities/${op._id}`} className="btn btn-secondary btn-sm">
            Details
          </Link>
          {op.application_url && (
            <a href={op.application_url} target="_blank" rel="noreferrer" className="btn btn-secondary btn-sm">
              Apply ↗
            </a>
          )}
        </div>
      </div>
    </div>
  )
}
