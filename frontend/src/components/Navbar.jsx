// Navbar component
import { Link, useNavigate } from 'react-router-dom'
import { useAuth } from '../context/AuthContext'

export default function Navbar() {
  const { user, logout } = useAuth()
  const navigate = useNavigate()

  const handleLogout = () => {
    logout()
    navigate('/')
  }

  return (
    <nav style={{
      borderBottom: '1px solid var(--border)',
      background: 'var(--bg)',
      position: 'sticky', top: 0, zIndex: 100,
    }}>
      <div className="container" style={{ display: 'flex', alignItems: 'center', height: 56, gap: '1.5rem' }}>
        <Link to="/" style={{ fontWeight: 700, fontSize: '1.1rem', color: 'var(--text)', textDecoration: 'none' }}>
          FundWise AI
        </Link>

        <div style={{ flex: 1 }} />

        {user ? (
          <>
            <Link to="/dashboard" className="btn btn-secondary btn-sm">Dashboard</Link>
            <Link to="/opportunities" className="btn btn-secondary btn-sm">Opportunities</Link>
            <Link to="/matching" className="btn btn-secondary btn-sm">Match</Link>
            <Link to="/deadlines" className="btn btn-secondary btn-sm">Deadlines</Link>
            <Link to="/proposals" className="btn btn-secondary btn-sm">Proposals</Link>
            <button onClick={handleLogout} className="btn btn-secondary btn-sm">Logout</button>
          </>
        ) : (
          <>
            <Link to="/login" className="btn btn-secondary btn-sm">Login</Link>
            <Link to="/register" className="btn btn-primary btn-sm">Get Started</Link>
          </>
        )}
      </div>
    </nav>
  )
}
