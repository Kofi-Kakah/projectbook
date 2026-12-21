import {
  BrowserRouter,
  Navigate,
  Link,
  Route,
  Routes,
  useLocation,
  useNavigate,
} from 'react-router-dom'
import { lazy, Suspense, useEffect, useState } from 'react'
import { useMutation, useQueries, useQuery, useQueryClient } from '@tanstack/react-query'
import { Building2, Menu, X } from 'lucide-react'

import { AppSidebar } from './components/layout/AppSidebar'
import { LoadingSkeleton, type SkeletonVariant } from './components/ui/LoadingSkeleton'
import { listOrganizationMembers, listOrganizations } from './services/organizations'
import { logout } from './services/auth'
import { apiClient, setUnauthorizedHandler } from './services/api.ts'
import { useAuthStore } from './stores/authStore'
import './App.css'

const AuthPage = lazy(() =>
  import('./features/auth/AuthPage').then((m) => ({ default: m.AuthPage })),
)
const OrganizationCreatePage = lazy(() =>
  import('./features/organizations/OrganizationCreatePage').then((m) => ({
    default: m.OrganizationCreatePage,
  })),
)
const OrganizationSettingsPage = lazy(() =>
  import('./features/organizations/OrganizationSettingsPage').then((m) => ({
    default: m.OrganizationSettingsPage,
  })),
)
const OrganizationAdminPage = lazy(() =>
  import('./features/organizations/OrganizationAdminPage').then((m) => ({
    default: m.OrganizationAdminPage,
  })),
)
const OrganizationAuditLogPage = lazy(() =>
  import('./features/organizations/OrganizationAuditLogPage').then((m) => ({
    default: m.OrganizationAuditLogPage,
  })),
)
const ProjectCreatePage = lazy(() =>
  import('./features/projects/ProjectCreatePage').then((m) => ({
    default: m.ProjectCreatePage,
  })),
)
const ProjectDetailPage = lazy(() =>
  import('./features/projects/ProjectDetailPage').then((m) => ({
    default: m.ProjectDetailPage,
  })),
)
const TaskCreatePage = lazy(() =>
  import('./features/tasks/TaskCreatePage').then((m) => ({
    default: m.TaskCreatePage,
  })),
)
const TaskDetailPage = lazy(() =>
  import('./features/tasks/TaskDetailPage').then((m) => ({
    default: m.TaskDetailPage,
  })),
)
const TasksPage = lazy(() =>
  import('./features/tasks/TasksPage').then((m) => ({ default: m.TasksPage })),
)
const ProjectsPage = lazy(() =>
  import('./features/projects/ProjectsPage').then((m) => ({
    default: m.ProjectsPage,
  })),
)
const InvitationPage = lazy(() =>
  import('./features/organizations/InvitationPage').then((m) => ({
    default: m.InvitationPage,
  })),
)
const OrganizationMembersPage = lazy(() =>
  import('./features/organizations/OrganizationMembersPage').then((m) => ({
    default: m.OrganizationMembersPage,
  })),
)
const AccountSettingsPage = lazy(() =>
  import('./features/auth/AccountSettingsPage').then((m) => ({
    default: m.AccountSettingsPage,
  })),
)
const PasswordResetPage = lazy(() =>
  import('./features/auth/PasswordResetPage').then((m) => ({
    default: m.PasswordResetPage,
  })),
)
const VerifyEmailPage = lazy(() =>
  import('./features/auth/VerifyEmailPage').then((m) => ({
    default: m.VerifyEmailPage,
  })),
)

function RouteFallback({
  variant = 'form',
  count = 5,
  label = 'Loading page',
}: {
  variant?: SkeletonVariant
  count?: number
  label?: string
}) {
  if (variant === 'board') {
    return (
      <main className="kanban-page">
        <LoadingSkeleton variant="board" count={4} label={label} />
      </main>
    )
  }
  return (
    <main className="auth-shell settings-shell">
      <section className="auth-card glass-panel settings-card">
        <LoadingSkeleton variant={variant} count={count} label={label} />
      </section>
    </main>
  )
}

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
    let openedAt = 0
    const websocketBase = import.meta.env.VITE_WS_URL ?? 'ws://localhost:8000'
    const websocketUrl = `${websocketBase.replace(/\/$/, '')}/ws/notifications/`

    function addNotification(notification: RealtimeNotification) {
      setItems((current) => [notification, ...current].slice(0, 3))
    }

    function connect() {
      if (!active) return
      openedAt = 0
      socket = new WebSocket(websocketUrl, [`jwt.${accessToken}`])
      socket.onopen = () => {
        openedAt = Date.now()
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
        // Reset only after a stable session; a flapping server must continue
        // backing off instead of retrying every second after each brief open.
        if (openedAt && Date.now() - openedAt >= 30000) {
          reconnectAttempts = 0
        }
        const ceiling = Math.min(1000 * 2 ** reconnectAttempts, 30000)
        const delay = Math.round(ceiling * (0.8 + Math.random() * 0.4))
        reconnectAttempts += 1
        reconnectTimer = window.setTimeout(connect, delay)
      }
      socket.onerror = () => socket?.close()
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

function AuthSessionBridge() {
  const navigate = useNavigate()
  const queryClient = useQueryClient()

  useEffect(() => {
    setUnauthorizedHandler(() => {
      queryClient.clear()
      navigate('/login', { replace: true })
    })
    return () => setUnauthorizedHandler(null)
  }, [navigate, queryClient])

  return null
}

function AuthenticatedHome() {
  const location = useLocation()
  const user = useAuthStore((state) => state.user)
  const organizationCreated = (
    location.state as { organizationCreated?: string } | null
  )?.organizationCreated
  const organizationsQuery = useQuery({
    queryKey: ['organizations'],
    queryFn: listOrganizations,
    staleTime: 60_000,
  })
  const organizations = organizationsQuery.data ?? []
  const membershipQueries = useQueries({
    queries: organizations.map((organization) => ({
      queryKey: ['organization-members', organization.id],
      queryFn: () => listOrganizationMembers(organization.id),
      staleTime: 60_000,
    })),
  })
  const organizationSummaries = organizations.map((organization, index) => {
    const members = membershipQueries[index]?.data ?? []
    const membership = members.find((member) => member.user === user?.id)
    return {
      organization,
      memberCount: members.length,
      role: membership?.role ?? 'Member',
    }
  })
  const organizationError = organizationsQuery.error
    ? 'Unable to load organizations.'
    : ''

  if (!user) {
    return <Navigate to="/login" replace />
  }

  return (
    <main className="welcome-page">
      <section className="welcome-content">
        <header className="welcome-header">
          <p className="welcome-eyebrow">Your workspace</p>
          <h1>Welcome, {user.username}</h1>
          <p className="welcome-email">{user.email}</p>
        </header>
        {organizationCreated && (
          <p className="auth-success welcome-notice" role="status">
            Organization "{organizationCreated}" created.
          </p>
        )}
        {!user.email_verified && (
          <p className="auth-error welcome-notice" role="alert">
            Check your email and open the verification link to finish
            setting up your account.
          </p>
        )}
        {organizationError && (
          <p className="auth-error" role="alert">
            {organizationError}
          </p>
        )}
        {organizationsQuery.isPending ? (
          <LoadingSkeleton variant="cards" count={3} label="Loading workspaces" />
        ) : organizations.length === 0 ? (
          <section className="welcome-empty glass-panel">
            <img src="/projectbook-icon.svg" alt="Projectbook open book icon" />
            <div>
              <h2>Create your first organization to start planning projects.</h2>
              <p>Bring your team, projects, and tasks together in one workspace.</p>
              <Link className="btn btn-primary" to="/organizations/new">Create your first organization</Link>
            </div>
          </section>
        ) : (
          <section className="welcome-workspaces" aria-labelledby="workspaces-title">
            <div className="welcome-section-heading">
              <div><p className="welcome-eyebrow">Workspaces</p><h2 id="workspaces-title">Your organizations</h2></div>
            </div>
            <div className="welcome-workspace-grid">
              {organizationSummaries.map(({ organization, memberCount, role }) => (
                <Link className="welcome-workspace-card glass-panel" key={organization.id} to={`/organizations/${organization.id}/projects`}>
                  <div className="welcome-workspace-icon"><Building2 size={20} aria-hidden="true" /></div>
                  <h3>{organization.name}</h3>
                  <p>{organization.description || 'Your team workspace'}</p>
                  <div className="welcome-workspace-meta"><span>{memberCount} {memberCount === 1 ? 'member' : 'members'}</span><span>{role.replaceAll('_', ' ')}</span></div>
                </Link>
              ))}
              <Link className="welcome-workspace-card welcome-new-card" to="/organizations/new">
                <span className="welcome-new-mark" aria-hidden="true">+</span>
                <strong>New organization</strong>
                <span>Set up another workspace</span>
              </Link>
            </div>
          </section>
        )}
        <div className="welcome-footer-actions">
          <Link className="btn btn-secondary" to="/settings">Account settings</Link>
        </div>
      </section>
    </main>
  )
}

function AppContent() {
  const navigate = useNavigate()
  const queryClient = useQueryClient()
  const accessToken = useAuthStore((state) => state.accessToken)
  const clearSession = useAuthStore((state) => state.clearSession)
  const [collapsed, setCollapsed] = useState(() =>
    window.localStorage.getItem('projectflow.sidebar.collapsed') === 'true',
  )
  const [mobileOpen, setMobileOpen] = useState(false)
  const logoutMutation = useMutation({
    mutationFn: logout,
    onSettled: () => {
      clearSession()
      queryClient.clear()
      navigate('/login', { replace: true })
    },
  })

  function toggleSidebar() {
    setCollapsed((current) => {
      const next = !current
      window.localStorage.setItem('projectflow.sidebar.collapsed', String(next))
      return next
    })
  }

  function handleSignOut() {
    if (logoutMutation.isPending) return
    logoutMutation.mutate()
  }

  return (
    <>
      <AuthSessionBridge />
      <RealtimeNotifications
        key={accessToken ?? 'signed-out'}
        accessToken={accessToken}
      />
      <div className={`app-layout${accessToken ? ' has-sidebar' : ''}${collapsed ? ' sidebar-collapsed' : ''}${mobileOpen ? ' mobile-sidebar-open' : ''}`}>
      {accessToken && <>
        <AppSidebar
          collapsed={collapsed}
          onToggleCollapsed={toggleSidebar}
          onNavigate={() => setMobileOpen(false)}
          onSignOut={handleSignOut}
        />
        {mobileOpen && <button
          type="button"
          className="app-sidebar-backdrop"
          aria-label="Close navigation"
          onClick={() => setMobileOpen(false)}
        />}
      </>}
      <div className="app-main">
        {accessToken && <header className="app-mobile-header">
          <button
            type="button"
            className="app-mobile-menu-button"
            aria-label={mobileOpen ? 'Close navigation menu' : 'Open navigation menu'}
            aria-expanded={mobileOpen}
            onClick={() => setMobileOpen((open) => !open)}
          >
            {mobileOpen ? <X size={20} /> : <Menu size={20} />}
          </button>
          <strong>Projectbook</strong>
        </header>}
      <Suspense fallback={<RouteFallback variant="form" count={5} label="Loading page" />}>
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
          element={
            <Suspense fallback={<RouteFallback variant="list" count={5} label="Loading organization members" />}>
              <OrganizationMembersPage />
            </Suspense>
          }
        />
        <Route
          path="/organizations/:organizationId/settings"
          element={<OrganizationSettingsPage />}
        />
        <Route
          path="/organizations/:organizationId/admin"
          element={
            <Suspense fallback={<RouteFallback variant="stats" count={6} label="Loading administration summary" />}>
              <OrganizationAdminPage />
            </Suspense>
          }
        />
        <Route
          path="/organizations/:organizationId/audit-logs"
          element={
            <Suspense fallback={<RouteFallback variant="list" count={5} label="Loading audit log" />}>
              <OrganizationAuditLogPage />
            </Suspense>
          }
        />
        <Route
          path="/organizations/:organizationId/projects"
          element={
            <Suspense fallback={<RouteFallback variant="list" count={4} label="Loading projects" />}>
              <ProjectsPage />
            </Suspense>
          }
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
          element={
            <Suspense fallback={<RouteFallback variant="board" label="Loading task board" />}>
              <TasksPage />
            </Suspense>
          }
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
      </Suspense>
      </div>
      </div>
    </>
  )
}

function App() {
  return (
    <BrowserRouter>
      <AppContent />
    </BrowserRouter>
  )
}

export default App
