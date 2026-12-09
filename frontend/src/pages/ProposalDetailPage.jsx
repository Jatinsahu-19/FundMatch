// Proposal Detail Page — view, edit and mark a generated proposal as reviewed
import { useState, useEffect } from 'react'
import { useParams, useNavigate, Link } from 'react-router-dom'
import { api } from '../services/api'
import { Spinner, ErrorAlert } from '../components/shared'

export default function ProposalDetailPage() {
  const { id } = useParams()
  const navigate = useNavigate()

  const [proposal, setProposal] = useState(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')

  // Edit state
  const [editing, setEditing] = useState(false)
  const [editContent, setEditContent] = useState({})
  const [saving, setSaving] = useState(false)
  const [saveMsg, setSaveMsg] = useState('')

  useEffect(() => {
    api.getProposal(id)
      .then(r => {
        setProposal(r)
        // backend stores content in proposal_content; sections is an alias
        setEditContent(r.sections || r.proposal_content || {})
      })
      .catch(err => setError(err.message))
      .finally(() => setLoading(false))
  }, [id])

  const handleSave = async () => {
    setSaving(true)
    setSaveMsg('')
    try {
      const updated = await api.updateProposal(id, { sections: editContent })
      setProposal(updated)
      setEditing(false)
      setSaveMsg('Saved successfully.')
    } catch (err) {
      setSaveMsg(`Error: ${err.message}`)
    } finally {
      setSaving(false)
    }
  }

  const markReviewed = async () => {
    setSaving(true)
    setSaveMsg('')
    try {
      const updated = await api.updateProposal(id, {
        generation_metadata: {
          ...(proposal.generation_metadata || {}),
          human_reviewed: true,
          reviewed_at: new Date().toISOString(),
        }
      })
      setProposal(updated)
      setSaveMsg('Marked as reviewed.')
    } catch (err) {
      setSaveMsg(`Error: ${err.message}`)
    } finally {
      setSaving(false)
    }
  }

  if (loading) return <div className="page"><div className="container"><Spinner /></div></div>
  if (error) return (
    <div className="page"><div className="container">
      <ErrorAlert message={error} />
      <Link to="/proposals" className="btn btn-secondary btn-sm" style={{ marginTop: '1rem' }}>
        ← Back to Proposals
      </Link>
    </div></div>
  )

  const sections = proposal?.sections || {}
  const reviewed = proposal?.generation_metadata?.human_reviewed
  const sectionLabels = {
    startup_summary: 'Startup Summary',
    problem_statement: 'Problem Statement',
    proposed_solution: 'Proposed Solution',
    project_description: 'Project Description',
    funding_proposal: 'Funding Proposal',
    application_draft: 'Application Draft',
  }

  return (
    <div className="page">
      <div className="container">

        {/* Header */}
        <div style={{ display: 'flex', alignItems: 'flex-start', justifyContent: 'space-between', marginBottom: '1.5rem', flexWrap: 'wrap', gap: '1rem' }}>
          <div>
            <Link to="/proposals" style={{ color: 'var(--muted)', fontSize: '0.85rem', textDecoration: 'none' }}>
              ← Back to Proposals
            </Link>
            <h1 style={{ marginTop: '0.4rem' }}>{proposal.opportunity_id || 'Proposal Draft'}</h1>
            <div style={{ color: 'var(--muted)', fontSize: '0.88rem', marginTop: '0.25rem' }}>
              Created {new Date(proposal.created_at).toLocaleDateString('en-IN', {
                day: 'numeric', month: 'long', year: 'numeric'
              })}
              {proposal.generation_metadata?.model_used && ` · ${proposal.generation_metadata.model_used}`}
            </div>
          </div>

          <div style={{ display: 'flex', gap: '0.5rem', alignItems: 'center', flexWrap: 'wrap' }}>
            <span className={`badge ${reviewed ? 'badge-success' : 'badge-warning'}`}>
              {reviewed ? '✓ Reviewed' : 'Needs review'}
            </span>
            {!reviewed && (
              <button onClick={markReviewed} className="btn btn-primary btn-sm" disabled={saving}>
                Mark as Reviewed
              </button>
            )}
            <button
              onClick={() => { setEditing(!editing); setSaveMsg('') }}
              className="btn btn-secondary btn-sm"
            >
              {editing ? 'Cancel Edit' : 'Edit'}
            </button>
          </div>
        </div>

        {/* AI disclaimer */}
        {!reviewed && (
          <div className="alert alert-warning" style={{ marginBottom: '1.5rem' }}>
            <strong>AI-generated draft.</strong> Review and edit all sections carefully before using this
            content in an official application. Verify all facts at the official source.
          </div>
        )}

        {saveMsg && (
          <div className={`alert ${saveMsg.startsWith('Error') ? 'alert-error' : 'alert-success'}`} style={{ marginBottom: '1rem' }}>
            {saveMsg}
          </div>
        )}

        {/* Sections */}
        {Object.keys(editContent).length === 0 ? (
          <div className="empty-state card">
            <h3>No sections found</h3>
            <p>This proposal may not have been generated successfully. Try generating a new one.</p>
          </div>
        ) : (
          <div style={{ display: 'flex', flexDirection: 'column', gap: '1.25rem' }}>
            {Object.entries(editContent).map(([key, content]) => (
              <div key={key} className="card">
                <h3 style={{ marginBottom: '0.75rem', color: 'var(--accent)' }}>
                  {sectionLabels[key] || key.replace(/_/g, ' ')}
                </h3>

                {editing ? (
                  <textarea
                    className="input"
                    style={{
                      width: '100%', minHeight: 160, resize: 'vertical',
                      fontFamily: 'inherit', fontSize: '0.9rem', lineHeight: 1.6
                    }}
                    value={editContent[key] || ''}
                    onChange={e => setEditContent(prev => ({ ...prev, [key]: e.target.value }))}
                  />
                ) : (
                  <p style={{ lineHeight: 1.75, whiteSpace: 'pre-wrap', color: 'var(--text)' }}>
                    {content}
                  </p>
                )}
              </div>
            ))}
          </div>
        )}

        {/* Save button (edit mode) */}
        {editing && (
          <div style={{ display: 'flex', gap: '0.75rem', marginTop: '1.5rem' }}>
            <button onClick={handleSave} className="btn btn-primary" disabled={saving}>
              {saving ? 'Saving...' : 'Save Changes'}
            </button>
            <button onClick={() => { setEditing(false); setEditContent(proposal.sections || {}) }}
              className="btn btn-secondary">
              Discard
            </button>
          </div>
        )}

        {/* Metadata footer */}
        {proposal.generation_metadata && (
          <div style={{ marginTop: '2rem', padding: '1rem', background: 'var(--surface)', borderRadius: 'var(--radius)', fontSize: '0.82rem', color: 'var(--muted)' }}>
            <strong>Generation metadata</strong>
            <div style={{ marginTop: '0.5rem', display: 'flex', gap: '1.5rem', flexWrap: 'wrap' }}>
              {proposal.generation_metadata.model_used && (
                <span>Model: {proposal.generation_metadata.model_used}</span>
              )}
              {proposal.generation_metadata.human_reviewed && (
                <span>Reviewed: {new Date(proposal.generation_metadata.reviewed_at).toLocaleString('en-IN')}</span>
              )}
              {proposal.generation_metadata.sections_generated && (
                <span>Sections: {proposal.generation_metadata.sections_generated}</span>
              )}
            </div>
          </div>
        )}
      </div>
    </div>
  )
}
