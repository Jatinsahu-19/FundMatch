// Dashboard Page
import { useState, useEffect } from 'react'
import { Link } from 'react-router-dom'
import { api } from '../services/api'
import { useAuth } from '../context/AuthContext'
import { Spinner, formatINR } from '../components/shared'

export default function DashboardPage() {
  const { user } = useAuth()
  const [profile, setProfile] = useState(null)
  const [deadlines, setDeadlines] = useState(null)
  const [proposals, setProposals] = useState([])
  const [loading, setLoading] = useState(true)

  useEffect(() => {
    Promise.all([
      api.getProfile().catch(() => null),
      api.getDeadlineSummary().catch(() => null),
      api.listProposals().catch(() => ({ proposals: [] })),
    ]).then(([p, d, pr]) => {
      setProfile(p)
      setDeadlines(d)
      setProposals(pr?.proposals || [])
    }).finally(() => setLoading(false))
  }, [])

  if (loading) return <div className="page"><div className="container"><Spinner /></div></div>

  return (
    <div className="page">
      <div className="container">
        <div style={{ marginBottom: '2rem' }}>
          <h1>Welcome, {user?.name}</h1>
          <p style={{ color: 'var(--muted)' }}>Your funding intelligence dashboard</p>
        </div>

        {/* Profile status */}
        {!profile ? (
          <div className="alert alert-warning">
            <strong>Complete your startup profile</strong> to get personalized funding matches.{' '}
            <Link to="/onboarding">Set up profile →</Link>
          </div>
        ) : (
          <div className="card" style={{ marginBottom: '1.5rem', display: 'flex', justifyContent: 'space-between', alignItems: 'center', flexWrap: 'wrap', gap: '1rem' }}>
            <div>
              <div style={{ fontWeight: 700, fontSize: '1.1rem' }}>{profile.startup_name}</div>
              <div style={{ color: 'var(--muted)', fontSize: '0.9rem' }}>
                {profile.domain} · {profile.stage.replace('_', ' ')} · {profile.location?.city}, {profile.location?.state}
              </div>
            </div>
            <div style={{ display: 'flex', gap: '0.75rem', alignItems: 'center' }}>
              <span style={{ color: 'var(--muted)', fontSize: '0.9rem' }}>
                Funding needed: <strong>{formatINR(profile.funding_requirement_inr)}</strong>
              </span>
              <Link to="/onboarding" className="btn btn-secondary btn-sm">Edit Profile</Link>
            </div>
          </div>
        )}

        {/* Quick actions */}
        <div className="grid-3" style={{ marginBottom: '2rem' }}>
          <Link to="/matching" style={{ textDecoration: 'none' }}>
            <div className="card" style={{ cursor: 'pointer', borderColor: 'var(--accent)' }}>
              <div style={{ fontSize: '1.5rem', marginBottom: '0.5rem' }}>🎯</div>
              <h3>Run Matching</h3>
              <p style={{ color: 'var(--muted)', fontSize: '0.85rem', marginTop: '0.3rem' }}>
                Score and rank all funding opportunities for your startup
              </p>
            </div>
          </Link>
          <Link to="/opportunities" style={{ textDecoration: 'none' }}>
            <div className="card" style={{ cursor: 'pointer' }}>
              <div style={{ fontSize: '1.5rem', marginBottom: '0.5rem' }}>🔍</div>
              <h3>Browse Schemes</h3>
              <p style={{ color: 'var(--muted)', fontSize: '0.85rem', marginTop: '0.3rem' }}>
                Explore all 6 verified government funding schemes
              </p>
            </div>
          </Link>
          <Link to="/proposals" style={{ textDecoration: 'none' }}>
            <div className="card" style={{ cursor: 'pointer' }}>
              <div style={{ fontSize: '1.5rem', marginBottom: '0.5rem' }}>✍️</div>
              <h3>Ask AI Assistant</h3>
              <p style={{ color: 'var(--muted)', fontSize: '0.85rem', marginTop: '0.3rem' }}>
                Ask questions about funding schemes using RAG + IBM Granite
              </p>
            </div>
          </Link>
        </div>

        {/* Deadline summary */}
        {deadlines && (
          <div style={{ marginBottom: '2rem' }}>
            <h2 style={{ marginBottom: '1rem' }}>Deadline Overview</h2>
            <div className="grid-3">
              {[
                { label: 'Expiring Soon', value: deadlines.summary?.expiring_soon || 0, color: 'var(--danger)' },
                { label: 'Upcoming (30 days)', value: deadlines.summary?.upcoming || 0, color: 'var(--warning)' },
                { label: 'Rolling (Apply Anytime)', value: deadlines.summary?.rolling || 0, color: 'var(--success)' },
              ].map(d => (
                <div key={d.label} className="card" style={{ textAlign: 'center' }}>
                  <div style={{ fontSize: '2rem', fontWeight: 700, color: d.color }}>{d.value}</div>
                  <div style={{ color: 'var(--muted)', fontSize: '0.85rem', marginTop: '0.25rem' }}>{d.label}</div>
                </div>
              ))}
            </div>
          </div>
        )}

        {/* Recent proposals */}
        {proposals.length > 0 && (
          <div>
            <h2 style={{ marginBottom: '1rem' }}>Recent Proposals</h2>
            <div style={{ display: 'flex', flexDirection: 'column', gap: '0.75rem' }}>
              {proposals.slice(0, 3).map(p => (
                <Link key={p._id} to={`/proposals/${p._id}`} style={{ textDecoration: 'none' }}>
                  <div className="card" style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                    <div>
                      <div style={{ fontWeight: 500 }}>{p.opportunity_id}</div>
                      <div style={{ fontSize: '0.82rem', color: 'var(--muted)' }}>
                        Created {new Date(p.created_at).toLocaleDateString()}
                      </div>
                    </div>
                    <span className={`badge ${p.generation_metadata?.human_reviewed ? 'badge-success' : 'badge-warning'}`}>
                      {p.generation_metadata?.human_reviewed ? 'Reviewed' : 'Draft'}
                    </span>
                  </div>
                </Link>
              ))}
            </div>
            <Link to="/proposals" className="btn btn-secondary btn-sm" style={{ marginTop: '0.75rem' }}>
              View All Proposals
            </Link>
          </div>
        )}
      </div>
    </div>
  )
}
