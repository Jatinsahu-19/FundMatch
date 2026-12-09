// Register Page
import { useState } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import { api } from '../services/api'
import { useAuth } from '../context/AuthContext'
import { ErrorAlert } from '../components/shared'

export default function RegisterPage() {
  const [form, setForm] = useState({ name: '', email: '', password: '' })
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState('')
  const { login } = useAuth()
  const navigate = useNavigate()

  const handle = (e) => setForm({ ...form, [e.target.name]: e.target.value })

  const submit = async (e) => {
    e.preventDefault()
    setError('')
    if (form.password.length < 8) return setError('Password must be at least 8 characters.')
    setLoading(true)
    try {
      await api.register(form)
      await login(form.email, form.password)
      navigate('/onboarding')
    } catch (err) {
      setError(err.message)
    } finally {
      setLoading(false)
    }
  }

  return (
    <div className="page">
      <div className="container" style={{ maxWidth: 440 }}>
        <div className="card">
          <h2 style={{ marginBottom: '0.25rem' }}>Create Your Account</h2>
          <p style={{ color: 'var(--muted)', marginBottom: '1.5rem', fontSize: '0.9rem' }}>
            Start discovering funding opportunities for your startup.
          </p>
          <ErrorAlert message={error} />
          <form onSubmit={submit}>
            <div className="form-group">
              <label>Full Name</label>
              <input name="name" className="form-control" value={form.name} onChange={handle} required />
            </div>
            <div className="form-group">
              <label>Email</label>
              <input name="email" type="email" className="form-control" value={form.email} onChange={handle} required />
            </div>
            <div className="form-group">
              <label>Password</label>
              <input name="password" type="password" className="form-control" value={form.password} onChange={handle} required minLength={8} />
              <small style={{ color: 'var(--muted)' }}>Minimum 8 characters</small>
            </div>
            <button type="submit" className="btn btn-primary" style={{ width: '100%' }} disabled={loading}>
              {loading ? 'Creating account...' : 'Create Account'}
            </button>
          </form>
          <p style={{ marginTop: '1rem', textAlign: 'center', fontSize: '0.9rem', color: 'var(--muted)' }}>
            Already have an account? <Link to="/login">Login</Link>
          </p>
        </div>
      </div>
    </div>
  )
}
