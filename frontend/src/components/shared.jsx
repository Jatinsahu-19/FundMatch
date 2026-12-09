// Reusable EligibilityBadge component
export function EligibilityBadge({ status }) {
  const map = {
    eligible:          { label: 'Eligible',           cls: 'badge-success' },
    possibly_eligible: { label: 'Possibly Eligible',  cls: 'badge-warning' },
    not_eligible:      { label: 'Not Eligible',        cls: 'badge-danger' },
    insufficient_info: { label: 'Needs More Info',     cls: 'badge-muted' },
  }
  const { label, cls } = map[status] || { label: status, cls: 'badge-muted' }
  return <span className={`badge ${cls}`}>{label}</span>
}

// Score bar display
export function ScoreBar({ score, label }) {
  const pct = Math.round(score * 100)
  const color = pct >= 70 ? 'var(--success)' : pct >= 40 ? 'var(--warning)' : 'var(--danger)'
  return (
    <div style={{ marginBottom: '0.5rem' }}>
      <div style={{ display: 'flex', justifyContent: 'space-between', fontSize: '0.82rem', marginBottom: 2 }}>
        <span style={{ color: 'var(--muted)' }}>{label}</span>
        <span style={{ fontWeight: 600 }}>{pct}%</span>
      </div>
      <div className="score-bar">
        <div className="score-fill" style={{ width: `${pct}%`, background: color }} />
      </div>
    </div>
  )
}

// Loading spinner with optional message
export function Spinner({ message = 'Loading...' }) {
  return (
    <div style={{ display: 'flex', alignItems: 'center', gap: '0.6rem', padding: '1rem', color: 'var(--muted)' }}>
      <div className="spinner" />
      <span>{message}</span>
    </div>
  )
}

// Error alert
export function ErrorAlert({ message }) {
  if (!message) return null
  return <div className="alert alert-error">{message}</div>
}

// Funding amount formatter
export function formatINR(amount) {
  if (!amount) return 'Not specified'
  if (amount >= 10000000) return `₹${(amount / 10000000).toFixed(1)} Cr`
  if (amount >= 100000)   return `₹${(amount / 100000).toFixed(1)} L`
  return `₹${amount.toLocaleString('en-IN')}`
}
