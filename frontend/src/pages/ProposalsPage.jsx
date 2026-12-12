// Proposals Page — AI Assistant (RAG + IBM Granite) + list of saved proposals
import { useState, useEffect } from 'react'
import { Link } from 'react-router-dom'
import { api } from '../services/api'
import { Spinner, ErrorAlert } from '../components/shared'

export default function ProposalsPage() {
  const [question, setQuestion] = useState('')
  const [answer, setAnswer] = useState(null)
  const [asking, setAsking] = useState(false)
  const [askError, setAskError] = useState('')

  const [proposals, setProposals] = useState([])
  const [loadingProposals, setLoadingProposals] = useState(true)

  const [genOpportunityId, setGenOpportunityId] = useState('')
  const [generating, setGenerating] = useState(false)
  const [genError, setGenError] = useState('')
  const [genSuccess, setGenSuccess] = useState('')
  const [startupId, setStartupId] = useState(null)

  useEffect(() => {
    // Fetch startup profile ID and proposals list in parallel
    Promise.all([
      api.getProfile().catch(() => null),
      api.listProposals().catch(() => ({ proposals: [] })),
    ]).then(([profile, list]) => {
      if (profile?._id) setStartupId(profile._id)
      else if (profile?.id) setStartupId(profile.id)
      setProposals(list.proposals || [])
    }).finally(() => setLoadingProposals(false))
  }, [])

  const handleAsk = async (e) => {
    e.preventDefault()
    if (!question.trim()) return
    setAsking(true)
    setAskError('')
    setAnswer(null)
    try {
      const r = await api.askQuestion(question.trim())
      if (r.answer?.startsWith('Unable to generate answer:')) {
        setAskError(r.answer.replace('Unable to generate answer:', '').trim())
      } else {
        setAnswer(r)
      }
    } catch (err) {
      setAskError(err.message)
    } finally {
      setAsking(false)
    }
  }

  const handleGenerate = async (e) => {
    e.preventDefault()
    if (!genOpportunityId.trim()) return
    if (!startupId) {
      setGenError('No startup profile found. Please complete your profile first.')
      return
    }
    setGenerating(true)
    setGenError('')
    setGenSuccess('')
    try {
      const r = await api.generateProposal(startupId, genOpportunityId.trim())
      const newId = r._id || r.application_id
      setGenSuccess(`Proposal created! ID: ${newId}`)
      // Refresh proposals list
      const list = await api.listProposals()
      setProposals(list.proposals || [])
      setGenOpportunityId('')
    } catch (err) {
      setGenError(err.message)
    } finally {
      setGenerating(false)
    }
  }

  // Normalize Ask sources for display. Backend returns objects
  // ({id, title, organization, url, score}) built from retrieved-document
  // metadata; tolerate legacy bare URL strings and fall back to
  // retrieved_opportunities so every retrieved document is shown and the
  // header count always equals the number of rows rendered. URLs are only
  // treated as links when they are real http(s) values from the backend —
  // nothing is invented here.
  const isValidUrl = (u) => typeof u === 'string' && /^https?:\/\//i.test(u)
  const answerSources = (() => {
    const raw = Array.isArray(answer?.sources) ? answer.sources : []
    if (raw.length > 0) {
      return raw.map((s) => (typeof s === 'string'
        ? { id: null, title: null, organization: null, url: isValidUrl(s) ? s : null }
        : { id: s.id || null, title: s.title || null, organization: s.organization || null, url: isValidUrl(s.url) ? s.url : null }))
    }
    const retrieved = Array.isArray(answer?.retrieved_opportunities) ? answer.retrieved_opportunities : []
    return retrieved.map((r) => ({
      id: r.id || null,
      title: r.title || null,
      organization: r.organization || null,
      url: isValidUrl(r.url) ? r.url : null,
    }))
  })()

  return (
    <div className="page">
      <div className="container">
        <div style={{ marginBottom: '2rem' }}>
          <h1>AI Proposal Assistant</h1>
          <p style={{ color: 'var(--muted)' }}>
            Ask questions about funding schemes · Generate application drafts · Review with AI
          </p>
        </div>

        {/* ── Ask AI (RAG + Granite) ─────────────────────────── */}
        <div className="card" style={{ marginBottom: '2rem' }}>
          <h2 style={{ marginBottom: '0.25rem' }}>Ask a Question</h2>
          <p style={{ color: 'var(--muted)', fontSize: '0.88rem', marginBottom: '1rem' }}>
            Your question is answered using Retrieval-Augmented Generation — relevant funding scheme
            data is retrieved first, then the watsonx.ai model generates a grounded answer with source references.
          </p>

          <form onSubmit={handleAsk} style={{ display: 'flex', gap: '0.75rem', flexWrap: 'wrap' }}>
            <input
              className="input"
              style={{ flex: 1, minWidth: 260 }}
              placeholder="e.g. What is the SISFS grant amount for pre-seed startups?"
              value={question}
              onChange={e => setQuestion(e.target.value)}
              disabled={asking}
            />
            <button type="submit" className="btn btn-primary" disabled={asking || !question.trim()}>
              {asking ? <><span className="spinner" style={{ width: 14, height: 14 }} /> Asking...</> : 'Ask AI'}
            </button>
          </form>

          <ErrorAlert message={askError} />

          {asking && <Spinner message="Retrieving relevant schemes and querying the watsonx.ai model..." />}

          {answer && (
            <div style={{ marginTop: '1.25rem' }}>
              <div style={{ background: 'var(--surface)', borderRadius: 'var(--radius)', padding: '1rem' }}>
                <p style={{ lineHeight: 1.7, whiteSpace: 'pre-wrap' }}>{answer.answer}</p>
              </div>

              {answerSources.length > 0 ? (
                <div style={{ marginTop: '0.75rem' }}>
                  <div style={{ fontSize: '0.8rem', color: 'var(--muted)', fontWeight: 600, marginBottom: '0.4rem' }}>
                    Sources used ({answerSources.length})
                  </div>
                  <div style={{ display: 'flex', flexDirection: 'column', gap: '0.4rem' }}>
                    {answerSources.map((s, i) => (
                      <div key={s.id || s.url || i} style={{
                        fontSize: '0.83rem', padding: '0.5rem 0.75rem',
                        background: 'var(--bg)', border: '1px solid var(--border)',
                        borderRadius: 'var(--radius)', display: 'flex', justifyContent: 'space-between',
                        alignItems: 'center', flexWrap: 'wrap', gap: '0.5rem'
                      }}>
                        <span>
                          <strong>{s.title || s.id || s.url || 'Untitled source'}</strong>
                          {s.organization ? ` · ${s.organization}` : ''}
                        </span>
                        {isValidUrl(s.url) && (
                          <a href={s.url} target="_blank" rel="noreferrer"
                            style={{ color: 'var(--accent)', fontSize: '0.78rem' }}>
                            Official source ↗
                          </a>
                        )}
                      </div>
                    ))}
                  </div>
                </div>
              ) : (
                <p style={{ marginTop: '0.75rem', fontSize: '0.82rem', color: 'var(--muted)' }}>
                  No sources were retrieved for this answer.
                </p>
              )}

              {answer.context_used && (
                <details style={{ marginTop: '0.75rem' }}>
                  <summary style={{ fontSize: '0.82rem', color: 'var(--muted)', cursor: 'pointer' }}>
                    View retrieved context
                  </summary>
                  <pre style={{
                    marginTop: '0.5rem', fontSize: '0.78rem', background: 'var(--surface)',
                    padding: '0.75rem', borderRadius: 'var(--radius)', overflowX: 'auto',
                    whiteSpace: 'pre-wrap', color: 'var(--muted)'
                  }}>
                    {answer.context_used}
                  </pre>
                </details>
              )}

              <p style={{ fontSize: '0.78rem', color: 'var(--muted)', marginTop: '0.75rem' }}>
                ⚠ AI-generated response. Always verify information at the official source before applying.
              </p>
            </div>
          )}
        </div>

        {/* ── Generate Application Draft ─────────────────────── */}
        <div className="card" style={{ marginBottom: '2rem' }}>
          <h2 style={{ marginBottom: '0.25rem' }}>Generate Application Draft</h2>
          <p style={{ color: 'var(--muted)', fontSize: '0.88rem', marginBottom: '1rem' }}>
            The watsonx.ai model will generate a customized draft using your startup profile and the scheme's
            requirements. <strong>Human review is required before use.</strong>
          </p>

          <form onSubmit={handleGenerate} style={{ display: 'flex', gap: '0.75rem', flexWrap: 'wrap' }}>
            <input
              className="input"
              style={{ flex: 1, minWidth: 220 }}
              placeholder="Opportunity ID (e.g. SISFS_001)"
              value={genOpportunityId}
              onChange={e => setGenOpportunityId(e.target.value)}
              disabled={generating}
            />
            <button type="submit" className="btn btn-primary" disabled={generating || !genOpportunityId.trim()}>
              {generating
                ? <><span className="spinner" style={{ width: 14, height: 14 }} /> Generating...</>
                : '✍️ Generate Draft'}
            </button>
          </form>

          <ErrorAlert message={genError} />
          {genSuccess && (
            <div className="alert alert-success" style={{ marginTop: '0.75rem' }}>
              {genSuccess} — <Link to="/proposals">View in proposals list →</Link>
            </div>
          )}

          <p style={{ marginTop: '0.75rem', fontSize: '0.82rem', color: 'var(--muted)' }}>
            Tip: Find opportunity IDs on the{' '}
            <Link to="/opportunities">Opportunities page</Link> or{' '}
            <Link to="/matching">Matching page</Link>.
          </p>
        </div>

        {/* ── Saved Proposals ───────────────────────────────── */}
        <div>
          <h2 style={{ marginBottom: '1rem' }}>Saved Proposals</h2>

          {loadingProposals && <Spinner message="Loading proposals..." />}

          {!loadingProposals && proposals.length === 0 && (
            <div className="empty-state card">
              <h3>No proposals yet</h3>
              <p>Generate your first application draft above.</p>
            </div>
          )}

          {proposals.length > 0 && (
            <div style={{ display: 'flex', flexDirection: 'column', gap: '0.75rem' }}>
              {proposals.map(p => (
                <ProposalRow key={p._id || p.application_id} proposal={p} />
              ))}
            </div>
          )}
        </div>
      </div>
    </div>
  )
}

function ProposalRow({ proposal }) {
  const reviewed = proposal.generation_metadata?.human_reviewed
  const id = proposal._id || proposal.application_id

  return (
    <Link to={`/proposals/${id}`} style={{ textDecoration: 'none' }}>
      <div className="card" style={{
        display: 'flex', justifyContent: 'space-between', alignItems: 'center',
        flexWrap: 'wrap', gap: '0.75rem', cursor: 'pointer'
      }}>
        <div>
          <div style={{ fontWeight: 600 }}>{proposal.opportunity_id || 'Proposal'}</div>
          <div style={{ fontSize: '0.82rem', color: 'var(--muted)' }}>
            Created {new Date(proposal.created_at).toLocaleDateString('en-IN', {
              day: 'numeric', month: 'short', year: 'numeric'
            })}
          </div>
          {proposal.generation_metadata?.model_used && (
            <div style={{ fontSize: '0.78rem', color: 'var(--muted)' }}>
              Model: {proposal.generation_metadata.model_used}
            </div>
          )}
        </div>
        <div style={{ display: 'flex', gap: '0.5rem', alignItems: 'center' }}>
          <span className={`badge ${reviewed ? 'badge-success' : 'badge-warning'}`}>
            {reviewed ? '✓ Reviewed' : 'Draft — needs review'}
          </span>
          <span style={{ fontSize: '0.82rem', color: 'var(--accent)' }}>View →</span>
        </div>
      </div>
    </Link>
  )
}
