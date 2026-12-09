// FundWise AI — Auth Context
// Provides login state and user info to the whole app.
import { createContext, useContext, useState, useEffect } from 'react'
import { api } from '../services/api'

const AuthContext = createContext(null)

export function AuthProvider({ children }) {
  const [user, setUser] = useState(null)
  const [loading, setLoading] = useState(true)

  useEffect(() => {
    const token = localStorage.getItem('fw_token')
    if (token) {
      api.me()
        .then(setUser)
        .catch(() => localStorage.removeItem('fw_token'))
        .finally(() => setLoading(false))
    } else {
      setLoading(false)
    }
  }, [])

  const login = async (email, password) => {
    const res = await api.login({ email, password })
    localStorage.setItem('fw_token', res.access_token)
    const me = await api.me()
    setUser(me)
    return me
  }

  const logout = () => {
    localStorage.removeItem('fw_token')
    setUser(null)
  }

  return (
    <AuthContext.Provider value={{ user, loading, login, logout }}>
      {children}
    </AuthContext.Provider>
  )
}

export function useAuth() {
  return useContext(AuthContext)
}
