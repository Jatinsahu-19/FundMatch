// FundWise AI — Root App component with routing
import { BrowserRouter, Routes, Route, Navigate } from 'react-router-dom'
import { AuthProvider, useAuth } from './context/AuthContext'
import Navbar from './components/Navbar'

import LandingPage from './pages/LandingPage'
import RegisterPage from './pages/RegisterPage'
import LoginPage from './pages/LoginPage'
import OnboardingPage from './pages/OnboardingPage'
import DashboardPage from './pages/DashboardPage'
import OpportunitiesPage from './pages/OpportunitiesPage'
import OpportunityDetailPage from './pages/OpportunityDetailPage'
import MatchingPage from './pages/MatchingPage'
import ProposalsPage from './pages/ProposalsPage'
import ProposalDetailPage from './pages/ProposalDetailPage'
import DeadlinesPage from './pages/DeadlinesPage'

// Redirect unauthenticated users to /login
function PrivateRoute({ children }) {
  const { user, loading } = useAuth()
  if (loading) return null  // wait for auth check before rendering
  return user ? children : <Navigate to="/login" replace />
}

// Redirect already-logged-in users away from /login and /register
function PublicOnlyRoute({ children }) {
  const { user, loading } = useAuth()
  if (loading) return null
  return user ? <Navigate to="/dashboard" replace /> : children
}

function AppRoutes() {
  return (
    <>
      <Navbar />
      <Routes>
        {/* Public routes */}
        <Route path="/" element={<LandingPage />} />
        <Route path="/register" element={
          <PublicOnlyRoute><RegisterPage /></PublicOnlyRoute>
        } />
        <Route path="/login" element={
          <PublicOnlyRoute><LoginPage /></PublicOnlyRoute>
        } />

        {/* Protected routes */}
        <Route path="/onboarding" element={
          <PrivateRoute><OnboardingPage /></PrivateRoute>
        } />
        <Route path="/dashboard" element={
          <PrivateRoute><DashboardPage /></PrivateRoute>
        } />
        <Route path="/opportunities" element={
          <PrivateRoute><OpportunitiesPage /></PrivateRoute>
        } />
        <Route path="/opportunities/:id" element={
          <PrivateRoute><OpportunityDetailPage /></PrivateRoute>
        } />
        <Route path="/matching" element={
          <PrivateRoute><MatchingPage /></PrivateRoute>
        } />
        <Route path="/proposals" element={
          <PrivateRoute><ProposalsPage /></PrivateRoute>
        } />
        <Route path="/proposals/:id" element={
          <PrivateRoute><ProposalDetailPage /></PrivateRoute>
        } />
        <Route path="/deadlines" element={
          <PrivateRoute><DeadlinesPage /></PrivateRoute>
        } />

        {/* Catch-all */}
        <Route path="*" element={<Navigate to="/" replace />} />
      </Routes>
    </>
  )
}

export default function App() {
  return (
    <BrowserRouter>
      <AuthProvider>
        <AppRoutes />
      </AuthProvider>
    </BrowserRouter>
  )
}
