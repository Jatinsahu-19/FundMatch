// Opportunity Detail Page
import { useState, useEffect } from 'react'
import { useParams, Link } from 'react-router-dom'
import { api } from '../services/api'
import { Spinner, ErrorAlert, formatINR } from '../components/shared'
import { useAuth } from '../context/AuthContext'

export default function OpportunityDetailPage() {
  const { id } = useParams()
  const { user } = useAuth()
  const [opp, setOpp] = useState(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')

  useEffect(() => {
    api.getOpportunity(id)
      .then(setOpp)
      .catch(e => setError(e.message))
      .finally(() => setLoading(false))
  }, [id])

  if (loading) return <div className="page"><div className="container"><Spinner /></div></div>
  if (error)   return <div className="page"><div className="container"><ErrorAlert message={error} /></div></div>
  if (!opp)    return null

  return (
    <div className="page">
      <div className="container" style={{ maxWidth: 820 }}>
        <Link to="/opportunities" style={{ color: 'var(--muted)', fontSize: '0.9rem' }}>← Back to Opportunities</Link>

        <div style={{ margin: '1rem 0 1.5rem' }}>
          <div style={{ display: 'flex', gap: '0.5rem', marginBottom: '0.5rem', flexWrap: 'wrap' }}>
            <span className="badge badge-info">{opp.funding_type}</span>
            {opp.is_rolling && <span className="badge badge-success">Rolling Deadline</span>}
            {opp.is_active ? <span className="badge badge-success">Active</span> : <span className="badge badge-danger">Inactive</span>}
          </div>
          <h1 style={{ marginBottom: '0.25rem' }}>{opp.title}</h1>
          <p style={{ color: 'var(--muted)' }}>{opp.organization} · {opp.ministry}</p>
        </div>

        <div className="grid-2" style={{ marginBottom: '1.5rem' }}>
          <div className="card">
            <h3 style={{ marginBottom: '0.75rem' }}>Funding Details</h3>
            <Row label="Min Amount" value={opp.funding_amount_min_inr ? formatINR(opp.funding_amount_min_inr) : 'Not specified'} />
            <Row label="Max Amount" value={opp.funding_amount_max_inr ? formatINR(opp.funding_amount_max_inr) : 'Not specified'} />
            <Row label="Funding Type" value={opp.funding_type} />
            <Row label="Deadline" value={opp.is_rolling ? 'Rolling (apply anytime)' : opp.deadline || 'Not specified'} />
          </div>
          <div className="card">
            <h3 style={{ marginBottom: '0.75rem' }}>Eligibility Overview</h3>
            <Row label="Eligible Domains" value={opp.eligible_domains?.join(', ')} />
            <Row label="Eligible Stages" value={opp.eligible_stages?.map(s => s.replace('_',' ')).join(', ')} />
            <Row label="Locations" value={opp.eligible_locations?.join(', ')} />
            <Row label="Last Verified" value={opp.last_verified} />
          </div>
        </div>

        <div className="card" style={{ marginBottom: '1.5rem' }}>
          <h3 style={{ marginBottom: '0.75rem' }}>Eligibility Criteria</h3>
          <ul style={{ paddingLeft: '1.2rem', display: 'flex', flexDirection: 'column', gap: '0.4rem' }}>
            {opp.eligibility_criteria?.map((c, i) => <li key={i} style={{ fontSize: '0.9rem' }}>{c}</li>)}
          </ul>
          {opp.mandatory_conditions?.length > 0 && (
            <div style={{ marginTop: '1rem' }}>
              <div style={{ fontWeight: 600, color: 'var(--danger)', marginBottom: '0.4rem' }}>Mandatory Conditions</div>
              <ul style={{ paddingLeft: '1.2rem', display: 'flex', flexDirection: 'column', gap: '0.4rem' }}>
                {opp.mandatory_conditions.map((c, i) => <li key={i} style={{ fontSize: '0.9rem', color: 'var(--danger)' }}>{c}</li>)}
              </ul>
            </div>
          )}
        </div>

        <div className="card" style={{ marginBottom: '1.5rem' }}>
          <h3 style={{ marginBottom: '0.75rem' }}>Required Documents</h3>
          <ul style={{ paddingLeft: '1.2rem', display: 'flex', flexDirection: 'column', gap: '0.3rem' }}>
            {opp.required_documents?.map((d, i) => <li key={i} style={{ fontSize: '0.9rem' }}>{d}</li>)}
          </ul>
        </div>

        <div className="card">
          <h3 style={{ marginBottom: '0.75rem' }}>Source & Verification</h3>
          <Row label="Official Source" value={<a href={opp.official_source_url} target="_blank" rel="noreferrer">{opp.official_source_url}</a>} />
          <Row label="Application URL" value={<a href={opp.application_url} target="_blank" rel="noreferrer">{opp.application_url}</a>} />
          <Row label="Verified By" value={opp.verified_by} />
          <Row label="Verified On" value={opp.last_verified} />
          <div className="alert alert-warning" style={{ marginTop: '1rem', fontSize: '0.85rem' }}>
            Always verify details directly on the official website before applying.
          </div>
        </div>

        {user && (
          <div style={{ marginTop: '1.5rem', display: 'flex', gap: '0.75rem' }}>
            <a href={opp.application_url} target="_blank" rel="noreferrer" className="btn btn-primary">
              Apply on Official Website ↗
            </a>
            <Link to="/matching" className="btn btn-secondary">Check My Eligibility</Link>
          </div>
        )}
      </div>
    </div>
  )
}

function Row({ label, value }) {
  return (
    <div style={{ display: 'flex', justifyContent: 'space-between', padding: '0.3rem 0',
      borderBottom: '1px solid var(--border)', fontSize: '0.88rem' }}>
      <span style={{ color: 'var(--muted)' }}>{label}</span>
      <span style={{ fontWeight: 500, textAlign: 'right', maxWidth: '65%' }}>{value}</span>
    </div>
  )
}
