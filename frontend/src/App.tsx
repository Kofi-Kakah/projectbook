import {
  BrowserRouter,
  Navigate,
  Route,
  Routes,
  useLocation,
} from 'react-router-dom'

import { AuthPage } from './features/auth/AuthPage'
import { OrganizationCreatePage } from './features/organizations/OrganizationCreatePage'
import { InvitationPage } from './features/organizations/InvitationPage'
import { OrganizationMembersPage } from './features/organizations/OrganizationMembersPage'
import { AccountSettingsPage } from './features/auth/AccountSettingsPage'
import { PasswordResetPage } from './features/auth/PasswordResetPage'
import { VerifyEmailPage } from './features/auth/VerifyEmailPage'
import { logout } from './services/auth'
import { useAuthStore } from './stores/authStore'
import './App.css'

function AuthenticatedHome() {
  const location = useLocation()
  const user = useAuthStore((state) => state.user)
  const clearSession = useAuthStore((state) => state.clearSession)
  const organizationCreated = (
    location.state as { organizationCreated?: string } | null
  )?.organizationCreated

  if (!user) {
    return <Navigate to="/login" replace />
  }

  async function handleLogout() {
    try {
      await logout()
    } finally {
      clearSession()
    }
  }

  return (
    <main className="auth-shell">
      <section className="auth-card glass-panel">
        <p className="auth-kicker">Authentication complete</p>
        <h1>Welcome, {user.username}</h1>
        <p className="auth-subtitle">{user.email}</p>
        {organizationCreated && (
          <p className="auth-success" role="status">
            Organization "{organizationCreated}" created.
          </p>
        )}
        {!user.email_verified && (
          <p className="auth-error" role="alert">
            Check your email and open the verification link to finish
            setting up your account.
          </p>
        )}
        <button
          className="btn btn-primary"
          type="button"
          onClick={() => window.location.assign('/organizations/new')}
        >
          Create organization
        </button>
        <button
          className="btn btn-secondary"
          type="button"
          onClick={() => window.location.assign('/settings')}
        >
          Account settings
        </button>
        <button
          className="btn btn-secondary"
          type="button"
          onClick={handleLogout}
        >
          Sign out
        </button>
      </section>
    </main>
  )
}

function App() {
  return (
    <BrowserRouter>
      <Routes>
        <Route path="/" element={<AuthenticatedHome />} />
        <Route path="/login" element={<AuthPage mode="login" />} />
        <Route path="/register" element={<AuthPage mode="register" />} />
        <Route path="/verify-email" element={<VerifyEmailPage />} />
        <Route path="/settings" element={<AccountSettingsPage />} />
        <Route
          path="/organizations/new"
          element={<OrganizationCreatePage />}
        />
        <Route
          path="/organizations/:organizationId/members"
          element={<OrganizationMembersPage />}
        />
        <Route
          path="/invitations/accept"
          element={<InvitationPage action="accept" />}
        />
        <Route
          path="/invitations/reject"
          element={<InvitationPage action="reject" />}
        />
        <Route
          path="/forgot-password"
          element={<PasswordResetPage />}
        />
        <Route
          path="/reset-password"
          element={<PasswordResetPage />}
        />
        <Route path="*" element={<Navigate to="/login" replace />} />
      </Routes>
    </BrowserRouter>
  )
}

export default App
