import {
  BrowserRouter,
  Navigate,
  Route,
  Routes,
  useLocation,
  useNavigate,
} from 'react-router-dom'
import { useEffect, useState } from 'react'

import { AuthPage } from './features/auth/AuthPage'
import { OrganizationCreatePage } from './features/organizations/OrganizationCreatePage'
import { OrganizationSettingsPage } from './features/organizations/OrganizationSettingsPage'
import { ProjectCreatePage } from './features/projects/ProjectCreatePage'
import { ProjectDetailPage } from './features/projects/ProjectDetailPage'
import { TaskCreatePage } from './features/tasks/TaskCreatePage'
import { TaskDetailPage } from './features/tasks/TaskDetailPage'
import { TasksPage } from './features/tasks/TasksPage'
import { ProjectsPage } from './features/projects/ProjectsPage'
import { InvitationPage } from './features/organizations/InvitationPage'
import { OrganizationMembersPage } from './features/organizations/OrganizationMembersPage'
import { AccountSettingsPage } from './features/auth/AccountSettingsPage'
import { PasswordResetPage } from './features/auth/PasswordResetPage'
import { VerifyEmailPage } from './features/auth/VerifyEmailPage'
import { logout } from './services/auth'
import { listOrganizations } from './services/organizations'
import { useAuthStore } from './stores/authStore'
import type { Organization } from './types/organization'
import './App.css'

function AuthenticatedHome() {
  const location = useLocation()
  const navigate = useNavigate()
  const user = useAuthStore((state) => state.user)
  const clearSession = useAuthStore((state) => state.clearSession)
  const organizationCreated = (
    location.state as { organizationCreated?: string } | null
  )?.organizationCreated
  const [organizations, setOrganizations] = useState<Organization[]>([])
  const [organizationError, setOrganizationError] = useState('')

  useEffect(() => {
    let active = true
    listOrganizations()
      .then((result) => {
        if (active) {
          setOrganizations(result)
        }
      })
      .catch((error) => {
        if (active) {
          setOrganizationError(
            error instanceof Error
              ? error.message
              : 'Unable to load organizations.',
          )
        }
      })

    return () => {
      active = false
    }
  }, [])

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
        {organizationError && (
          <p className="auth-error" role="alert">
            {organizationError}
          </p>
        )}
        {organizations.length > 0 && (
          <>
            <label className="label" htmlFor="organization-switcher">
              Workspace
            </label>
            <select
              id="organization-switcher"
              className="input"
              defaultValue=""
              onChange={(event) => {
                const organizationId = event.target.value
                if (organizationId) {
                  navigate(
                    `/organizations/${organizationId}/settings`,
                  )
                }
              }}
            >
              <option value="">Choose an organization</option>
              {organizations.map((organization) => (
                <option key={organization.id} value={organization.id}>
                  {organization.name}
                </option>
              ))}
            </select>
          </>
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
          path="/organizations/:organizationId/settings"
          element={<OrganizationSettingsPage />}
        />
        <Route
          path="/organizations/:organizationId/projects"
          element={<ProjectsPage />}
        />
        <Route
          path="/organizations/:organizationId/projects/new"
          element={<ProjectCreatePage />}
        />
        <Route
          path="/organizations/:organizationId/projects/:projectId"
          element={<ProjectDetailPage />}
        />
        <Route
          path="/organizations/:organizationId/projects/:projectId/tasks"
          element={<TasksPage />}
        />
        <Route
          path="/organizations/:organizationId/projects/:projectId/tasks/new"
          element={<TaskCreatePage />}
        />
        <Route
          path="/organizations/:organizationId/projects/:projectId/tasks/:taskId"
          element={<TaskDetailPage />}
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
