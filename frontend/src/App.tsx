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
import { OrganizationAdminPage } from './features/organizations/OrganizationAdminPage'
import { OrganizationAuditLogPage } from './features/organizations/OrganizationAuditLogPage'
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
import { apiClient } from './services/api.ts'
import { listOrganizations } from './services/organizations'
import { useAuthStore } from './stores/authStore'
import type { Organization } from './types/organization'
import './App.css'

interface RealtimeNotification {
  id: string
  title: string
  message: string
  event_type: string
}

function RealtimeNotifications({ accessToken }: { accessToken: string | null }) {
  const [items, setItems] = useState<RealtimeNotification[]>([])

  useEffect(() => {
    if (!accessToken) {
      return
    }

    let active = true
    let socket: WebSocket | undefined
    let reconnectTimer: number | undefined
    let reconnectAttempts = 0
    const websocketBase = import.meta.env.VITE_WS_URL ?? 'ws://localhost:8000'
    const websocketUrl = `${websocketBase.replace(/\/$/, '')}/ws/notifications/`

    function addNotification(notification: RealtimeNotification) {
      setItems((current) => [notification, ...current].slice(0, 3))
    }

    function connect() {
      if (!active) return
      socket = new WebSocket(websocketUrl, [`jwt.${accessToken}`])
      socket.onopen = () => {
        reconnectAttempts = 0
      }
      socket.onmessage = (event) => {
        try {
          const payload = JSON.parse(event.data) as {
            type: string
            notifications?: RealtimeNotification[]
            notification?: RealtimeNotification
          }
          if (payload.type === 'notifications.unread') {
            payload.notifications?.slice(0, 3).forEach(addNotification)
          } else if (
            payload.type === 'notification.created' && payload.notification
          ) {
            addNotification(payload.notification)
          }
        } catch {
          // Ignore malformed frames and keep the socket available.
        }
      }
      socket.onclose = (event) => {
        if (!active) return
        if (event.code === 4401) {
          apiClient
            .post<{ access: string }>('/auth/token/refresh/', {})
            .then((response) => {
              useAuthStore.setState({ accessToken: response.data.access })
            })
            .catch(() => useAuthStore.getState().clearSession())
          return
        }
        const delay = Math.min(1000 * 2 ** reconnectAttempts, 30000)
        reconnectAttempts += 1
        reconnectTimer = window.setTimeout(connect, delay)
      }
    }

    connect()
    return () => {
      active = false
      if (reconnectTimer) window.clearTimeout(reconnectTimer)
      socket?.close()
    }
  }, [accessToken])

  return (
    <div className="realtime-notification-stack" aria-live="polite">
      {items.map((notification) => (
        <article className="realtime-notification glass-panel" key={notification.id}>
          <div>
            <strong>{notification.title}</strong>
            <p>{notification.message}</p>
          </div>
          <button
            type="button"
            aria-label="Dismiss notification"
            onClick={() => setItems((current) =>
              current.filter((item) => item.id !== notification.id))}
          >
            ×
          </button>
        </article>
      ))}
    </div>
  )
}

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
  const accessToken = useAuthStore((state) => state.accessToken)

  return (
    <BrowserRouter>
      <RealtimeNotifications
        key={accessToken ?? 'signed-out'}
        accessToken={accessToken}
      />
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
          path="/organizations/:organizationId/admin"
          element={<OrganizationAdminPage />}
        />
        <Route
          path="/organizations/:organizationId/audit-logs"
          element={<OrganizationAuditLogPage />}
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
