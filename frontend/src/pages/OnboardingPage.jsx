// Onboarding Page — collect startup profile
import { useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { api } from '../services/api'
import { ErrorAlert } from '../components/shared'

const DOMAINS = ['agritech','edtech','healthtech','fintech','cleantech','manufacturing','other']
const STAGES  = ['idea','validation','early_stage','growth','scale']
const INC     = ['not_incorporated','registered','dpiit_recognized']

const STAGE_LABELS = { idea: 'Idea', validation: 'Validation', early_stage: 'Early Stage', growth: 'Growth', scale: 'Scale' }
const INC_LABELS   = { not_incorporated: 'Not Incorporated', registered: 'Registered', dpiit_recognized: 'DPIIT Recognized' }

export default function OnboardingPage() {
  const navigate = useNavigate()
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState('')
  const [form, setForm] = useState({
    startup_name: '', domain: 'healthtech', stage: 'early_stage',
    city: '', state: '', funding_requirement_inr: '',
    business_description: '', team_size: '',
    incorporation_status: 'registered', dpiit_number: '',
    // Optional MSME fields for CGTMSE and other MSME schemes
    investment_in_plant_machinery_inr: '',
    annual_turnover_inr: '',
    udyam_registration_number: '',
  })

  const h = (e) => setForm({ ...form, [e.target.name]: e.target.value })

  const submit = async (e) => {
    e.preventDefault()
    setError('')
    setLoading(true)
    try {
      const payload = {
        startup_name: form.startup_name,
        domain: form.domain,
        stage: form.stage,
        location: { city: form.city, state: form.state, country: 'India' },
        funding_requirement_inr: parseInt(form.funding_requirement_inr),
        business_description: form.business_description,
        team_size: parseInt(form.team_size),
        incorporation_status: form.incorporation_status,
        dpiit_number: form.dpiit_number || null,
        // Optional MSME fields
        investment_in_plant_machinery_inr: form.investment_in_plant_machinery_inr ? parseInt(form.investment_in_plant_machinery_inr) : null,
        annual_turnover_inr: form.annual_turnover_inr ? parseInt(form.annual_turnover_inr) : null,
        udyam_registration_number: form.udyam_registration_number || null,
      }
      await api.createProfile(payload)
      navigate('/dashboard')
    } catch (err) {
      setError(err.message)
    } finally {
      setLoading(false)
    }
  }

  return (
    <div className="page">
      <div className="container" style={{ maxWidth: 720 }}>
        <div style={{ marginBottom: '1.5rem' }}>
          <h1>Set Up Your Startup Profile</h1>
          <p style={{ color: 'var(--muted)' }}>This information is used to match you with relevant funding opportunities.</p>
        </div>
        <div className="card">
          <ErrorAlert message={error} />
          <form onSubmit={submit}>
            <div className="form-group">
              <label>Startup Name *</label>
              <input name="startup_name" className="form-control" value={form.startup_name} onChange={h} required />
            </div>

            <div className="grid-2">
              <div className="form-group">
                <label>Domain *</label>
                <select name="domain" className="form-control" value={form.domain} onChange={h}>
                  {DOMAINS.map(d => <option key={d} value={d}>{d.charAt(0).toUpperCase() + d.slice(1)}</option>)}
                </select>
              </div>
              <div className="form-group">
                <label>Stage *</label>
                <select name="stage" className="form-control" value={form.stage} onChange={h}>
                  {STAGES.map(s => <option key={s} value={s}>{STAGE_LABELS[s]}</option>)}
                </select>
              </div>
            </div>

            <div className="grid-2">
              <div className="form-group">
                <label>City *</label>
                <input name="city" className="form-control" value={form.city} onChange={h} required />
              </div>
              <div className="form-group">
                <label>State *</label>
                <input name="state" className="form-control" value={form.state} onChange={h} required placeholder="e.g. Maharashtra" />
              </div>
            </div>

            <div className="grid-2">
              <div className="form-group">
                <label>Funding Required (₹) *</label>
                <input name="funding_requirement_inr" type="number" className="form-control"
                  value={form.funding_requirement_inr} onChange={h} required min={1} placeholder="e.g. 5000000" />
              </div>
              <div className="form-group">
                <label>Team Size *</label>
                <input name="team_size" type="number" className="form-control"
                  value={form.team_size} onChange={h} required min={1} />
              </div>
            </div>

            <div className="form-group">
              <label>Business Description * (50–2000 characters)</label>
              <textarea name="business_description" className="form-control" value={form.business_description}
                onChange={h} required minLength={50} maxLength={2000}
                placeholder="Describe your startup, what problem it solves, and your target market..." />
            </div>

            <div className="grid-2">
              <div className="form-group">
                <label>Incorporation Status *</label>
                <select name="incorporation_status" className="form-control" value={form.incorporation_status} onChange={h}>
                  {INC.map(i => <option key={i} value={i}>{INC_LABELS[i]}</option>)}
                </select>
              </div>
              <div className="form-group">
                <label>DPIIT Number (if recognized)</label>
                <input name="dpiit_number" className="form-control" value={form.dpiit_number} onChange={h}
                  placeholder="e.g. DIPP12345" />
              </div>
            </div>

            {/* Optional MSME Classification Section */}
            <hr style={{ margin: '1.5rem 0', borderColor: 'var(--border)' }} />
            <h3 style={{ marginBottom: '1rem', fontSize: '1.1rem' }}>MSME Classification (Optional)</h3>
            <p style={{ color: 'var(--muted)', fontSize: '0.9rem', marginBottom: '1rem' }}>
              Required for CGTMSE Credit Guarantee and other MSME-specific schemes.
              Per MSME Act 2020: Micro ≤ ₹1Cr investment & ₹5Cr turnover; Small ≤ ₹10Cr & ₹50Cr.
            </p>
            <div className="grid-2">
              <div className="form-group">
                <label>Investment in Plant & Machinery / Equipment (₹)</label>
                <input name="investment_in_plant_machinery_inr" type="number" className="form-control"
                  value={form.investment_in_plant_machinery_inr} onChange={h} min={0}
                  placeholder="e.g. 5000000" />
              </div>
              <div className="form-group">
                <label>Annual Turnover (₹)</label>
                <input name="annual_turnover_inr" type="number" className="form-control"
                  value={form.annual_turnover_inr} onChange={h} min={0}
                  placeholder="e.g. 20000000" />
              </div>
            </div>
            <div className="form-group">
              <label>Udyam Registration Number</label>
              <input name="udyam_registration_number" className="form-control"
                value={form.udyam_registration_number} onChange={h}
                placeholder="e.g. UDYAM-MH-12345678" />
            </div>

            <button type="submit" className="btn btn-primary btn-lg" style={{ width: '100%' }} disabled={loading}>
              {loading ? 'Saving...' : 'Save Profile & Continue →'}
            </button>
          </form>
        </div>
      </div>
    </div>
  )
}
