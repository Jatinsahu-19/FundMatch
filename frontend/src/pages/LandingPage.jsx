// Landing Page
import { Link } from 'react-router-dom'
import { useAuth } from '../context/AuthContext'

export default function LandingPage() {
  const { user } = useAuth()

  return (
    <div>
      {/* Hero */}
      <section style={{ background: 'var(--surface)', borderBottom: '1px solid var(--border)', padding: '4rem 0' }}>
        <div className="container" style={{ maxWidth: 760, textAlign: 'center' }}>
          <span className="badge badge-info" style={{ marginBottom: '1rem' }}>AICTE 2026 · Problem Statement #18</span>
          <h1 style={{ marginBottom: '1rem', lineHeight: 1.2 }}>
            Discover Indian Government Funding for Your Startup
          </h1>
          <p style={{ fontSize: '1.1rem', color: 'var(--muted)', marginBottom: '2rem', lineHeight: 1.7 }}>
            FundWise AI uses IBM Granite and agentic AI to match your startup profile against
            verified government grants, evaluate your eligibility, and generate customized
            proposal drafts — with human review at every step.
          </p>
          <div style={{ display: 'flex', gap: '1rem', justifyContent: 'center', flexWrap: 'wrap' }}>
            {user ? (
              <Link to="/dashboard" className="btn btn-primary btn-lg">Go to Dashboard</Link>
            ) : (
              <>
                <Link to="/register" className="btn btn-primary btn-lg">Get Started Free</Link>
                <Link to="/opportunities" className="btn btn-secondary btn-lg">Browse Schemes</Link>
              </>
            )}
          </div>
        </div>
      </section>

      {/* Features */}
      <section style={{ padding: '3rem 0' }}>
        <div className="container">
          <h2 style={{ textAlign: 'center', marginBottom: '2rem' }}>How It Works</h2>
          <div className="grid-3">
            {[
              { n: '1', title: 'Create Your Profile', desc: 'Tell us about your startup — domain, stage, location, and funding needs.' },
              { n: '2', title: 'AI Matching', desc: 'Our 5 specialized agents score and rank all relevant government schemes for your profile.' },
              { n: '3', title: 'Generate Proposals', desc: 'IBM Granite drafts customized application sections. You review, edit, and approve.' },
            ].map(f => (
              <div key={f.n} className="card">
                <div style={{
                  width: 36, height: 36, borderRadius: '50%',
                  background: 'var(--accent)', color: '#fff',
                  display: 'flex', alignItems: 'center', justifyContent: 'center',
                  fontWeight: 700, marginBottom: '0.75rem',
                }}>{f.n}</div>
                <h3 style={{ marginBottom: '0.4rem' }}>{f.title}</h3>
                <p style={{ color: 'var(--muted)', fontSize: '0.9rem' }}>{f.desc}</p>
              </div>
            ))}
          </div>
        </div>
      </section>

      {/* Schemes */}
      <section style={{ background: 'var(--surface)', borderTop: '1px solid var(--border)', padding: '3rem 0' }}>
        <div className="container">
          <h2 style={{ marginBottom: '1.5rem' }}>Verified Funding Schemes</h2>
          <div className="grid-2">
            {[
              { name: 'Startup India Seed Fund Scheme', org: 'DPIIT', amt: '₹20L – ₹50L', type: 'Grant' },
              { name: 'DST NIDHI PRAYAS', org: 'Department of Science & Technology', amt: '₹10L – ₹15L', type: 'Grant' },
              { name: 'BIRAC BIONEST', org: 'Biotechnology Industry Research Assistance Council', amt: 'Up to ₹50L', type: 'Incubation' },
              { name: 'CGTMSE Credit Guarantee', org: 'Ministry of MSME', amt: '₹1L – ₹5Cr', type: 'Loan' },
              { name: 'Atal New India Challenge', org: 'AIM, NITI Aayog', amt: '₹50L – ₹10Cr', type: 'Grant' },
              { name: 'TDB Startup Technology Grant', org: 'Technology Development Board', amt: '₹50L – ₹10Cr', type: 'Grant' },
            ].map(s => (
              <div key={s.name} className="card" style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start' }}>
                <div>
                  <div style={{ fontWeight: 600, marginBottom: 2 }}>{s.name}</div>
                  <div style={{ fontSize: '0.82rem', color: 'var(--muted)' }}>{s.org}</div>
                </div>
                <div style={{ textAlign: 'right', flexShrink: 0, marginLeft: '1rem' }}>
                  <div style={{ fontWeight: 600, color: 'var(--accent)' }}>{s.amt}</div>
                  <span className="badge badge-info" style={{ marginTop: 2 }}>{s.type}</span>
                </div>
              </div>
            ))}
          </div>
          <div style={{ textAlign: 'center', marginTop: '1.5rem' }}>
            <Link to="/opportunities" className="btn btn-secondary">View All Schemes →</Link>
          </div>
        </div>
      </section>

      {/* Disclaimer */}
      <section style={{ padding: '2rem 0' }}>
        <div className="container">
          <div className="alert alert-warning" style={{ maxWidth: 760, margin: '0 auto' }}>
            <strong>Important:</strong> FundWise AI is an intelligent assistant, not an official government portal.
            All AI-generated eligibility assessments and proposal drafts require human review before use.
            Funding data is sourced from official government websites and verified manually.
            Always confirm details directly with the official scheme portal before applying.
          </div>
        </div>
      </section>

      {/* Footer */}
      <footer style={{ borderTop: '1px solid var(--border)', padding: '1.5rem 0', textAlign: 'center', color: 'var(--muted)', fontSize: '0.85rem' }}>
        FundWise AI · Built with IBM Granite and IBM Cloud · AICTE 2026
      </footer>
    </div>
  )
}
