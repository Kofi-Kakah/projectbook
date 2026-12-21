import {
  Building2,
  ChevronLeft,
  ChevronRight,
  ChevronDown,
  FolderKanban,
  Gauge,
  Home,
  ListTodo,
  ScrollText,
  Settings,
  Users,
  LogOut,
} from 'lucide-react'
import { useEffect, useRef, useState } from 'react'
import { useQuery, useQueryClient } from '@tanstack/react-query'
import { NavLink, useLocation, useNavigate } from 'react-router-dom'

import { Dropdown } from '../ui/Dropdown'
import {
  getOrganization,
  getOrganizationAdminOverview,
  listOrganizationAuditLogs,
  listOrganizationInvitations,
  listOrganizationMembers,
  listOrganizations,
} from '../../services/organizations'
import { listProjects } from '../../services/projects'
import { listTasks } from '../../services/tasks'
import { useAuthStore } from '../../stores/authStore'
import { LoadingSkeleton } from '../ui/LoadingSkeleton'

interface AppSidebarProps {
  collapsed: boolean
  onToggleCollapsed: () => void
  onNavigate: () => void
  onSignOut: () => void
}

function navClass({ isActive }: { isActive: boolean }) {
  return `app-nav-link${isActive ? ' is-active' : ''}`
}

function getInitials(name?: string | null) {
  const words = name?.trim().split(/\s+/).filter(Boolean) ?? []
  if (!words.length) return 'U'
  return words.length > 1
    ? `${words[0][0]}${words[words.length - 1][0]}`.toUpperCase()
    : words[0].slice(0, 2).toUpperCase()
}

export function AppSidebar({
  collapsed,
  onToggleCollapsed,
  onNavigate,
  onSignOut,
}: AppSidebarProps) {
  const location = useLocation()
  const navigate = useNavigate()
  const queryClient = useQueryClient()
  const user = useAuthStore((state) => state.user)
  const organizationId = location.pathname.match(/\/organizations\/([^/]+)/)?.[1]
  const [userMenuOpen, setUserMenuOpen] = useState(false)
  const profileMenuRef = useRef<HTMLDivElement>(null)
  const displayName = [user?.first_name, user?.last_name].filter(Boolean).join(' ') || user?.username
  const organizationsQuery = useQuery({
    queryKey: ['organizations'],
    queryFn: listOrganizations,
    staleTime: 60_000,
  })
  const organizations = organizationsQuery.data ?? []
  const projectsQuery = useQuery({
    queryKey: ['projects', organizationId],
    queryFn: () => listProjects(organizationId!),
    enabled: Boolean(organizationId && organizationId !== 'new'),
    staleTime: 30_000,
  })
  const membersQuery = useQuery({
    queryKey: ['organization-members', organizationId],
    queryFn: () => listOrganizationMembers(organizationId!),
    enabled: Boolean(organizationId && organizationId !== 'new'),
    staleTime: 60_000,
  })
  const projects = (projectsQuery.data ?? []).filter((project) => !project.archived_at)
  const membership = membersQuery.data?.find((member) => member.user === user?.id)
  const activeOrganization = organizations.find((item) => item.id === organizationId)
  const canAdminister = membership?.role === 'owner' || membership?.role === 'admin'

  useEffect(() => {
    if (!userMenuOpen) return
    function closeMenu(event: PointerEvent) {
      if (!profileMenuRef.current?.contains(event.target as Node)) setUserMenuOpen(false)
    }
    function closeOnEscape(event: KeyboardEvent) {
      if (event.key === 'Escape') {
        setUserMenuOpen(false)
        profileMenuRef.current?.querySelector<HTMLButtonElement>('.app-sidebar-profile')?.focus()
      }
    }
    document.addEventListener('pointerdown', closeMenu)
    document.addEventListener('keydown', closeOnEscape)
    return () => {
      document.removeEventListener('pointerdown', closeMenu)
      document.removeEventListener('keydown', closeOnEscape)
    }
  }, [userMenuOpen])

  function prefetchOverview(orgId: string) {
    void queryClient.prefetchQuery({
      queryKey: ['organization-admin-overview', orgId],
      queryFn: () => getOrganizationAdminOverview(orgId),
      staleTime: 45_000,
    })
  }

  function prefetchSettings(orgId: string) {
    void queryClient.prefetchQuery({
      queryKey: ['organization', orgId],
      queryFn: () => getOrganization(orgId),
      staleTime: 45_000,
    })
  }

  function prefetchMembers(orgId: string) {
    void queryClient.prefetchQuery({
      queryKey: ['organization-members', orgId],
      queryFn: () => listOrganizationMembers(orgId),
      staleTime: 60_000,
    })
    void queryClient.prefetchQuery({
      queryKey: ['organization-invitations', orgId],
      queryFn: () => listOrganizationInvitations(orgId),
      staleTime: 30_000,
    })
  }

  function prefetchAuditLogs(orgId: string) {
    void queryClient.prefetchQuery({
      queryKey: ['organization-audit-logs', orgId, 1],
      queryFn: () => listOrganizationAuditLogs(orgId, 1),
      staleTime: 45_000,
    })
  }

  function prefetchBoard(projId: string) {
    void queryClient.prefetchQuery({
      queryKey: ['tasks', projId, { ordering: 'position' }],
      queryFn: () => listTasks(projId, { ordering: 'position' }),
      staleTime: 30_000,
    })
  }

  function chooseOrganization(id: string) {
    if (id) navigate(`/organizations/${id}/projects`)
    onNavigate()
  }

  return (
    <aside className={`app-sidebar glass-panel${collapsed ? ' is-collapsed' : ''}`} aria-label="Main navigation">
      <div className="app-sidebar-brand">
        <span className="auth-brand-mark">P</span>
        {!collapsed && <span className="app-wordmark">Projectbook</span>}
      </div>

      {!collapsed && <span className="app-workspace-label">WORKSPACE</span>}
      {organizationsQuery.isPending && !collapsed && (
        <LoadingSkeleton variant="inline" count={2} label="Loading workspaces" />
      )}
      <div className="app-workspace-select-wrap">
        <span className="app-workspace-avatar" aria-hidden="true">
          {activeOrganization ? getInitials(activeOrganization.name) : <Building2 size={18} />}
        </span>
        <Dropdown
          id="app-workspace"
          className="app-workspace-dropdown"
          ariaLabel="Choose workspace"
          title={activeOrganization?.name ?? 'Choose workspace'}
          value={activeOrganization?.id ?? ''}
          options={[
            { value: '', label: 'Choose workspace' },
            ...organizations.map((organization) => ({ value: organization.id, label: organization.name })),
          ]}
          searchable={organizations.length > 5}
          onChange={chooseOrganization}
          footerLabel="+ Create workspace"
          onFooterAction={() => {
            navigate('/organizations/new')
            onNavigate()
          }}
        />
      </div>

      <nav className="app-nav">
        <NavLink to="/" end className={navClass} title="Home" onClick={onNavigate}>
            <Home size={20} aria-hidden="true" />{!collapsed && <span>Home</span>}
        </NavLink>
        {activeOrganization && <>
          {!collapsed && <p className="app-nav-heading">{activeOrganization.name}</p>}
          {canAdminister && <NavLink
            to={`/organizations/${activeOrganization.id}/admin`}
            className={navClass}
            title="Administration overview"
            onMouseEnter={() => prefetchOverview(activeOrganization.id)}
            onFocus={() => prefetchOverview(activeOrganization.id)}
            onClick={onNavigate}
          >
            <Gauge size={20} aria-hidden="true" />{!collapsed && <span>Overview</span>}
          </NavLink>}
          <NavLink to={`/organizations/${activeOrganization.id}/projects`} className={navClass} title="Projects" onClick={onNavigate}>
            <FolderKanban size={20} aria-hidden="true" />{!collapsed && <span>Projects</span>}
          </NavLink>
          <NavLink
            to={`/organizations/${activeOrganization.id}/members`}
            className={navClass}
            title="Members and invitations"
            onMouseEnter={() => prefetchMembers(activeOrganization.id)}
            onFocus={() => prefetchMembers(activeOrganization.id)}
            onClick={onNavigate}
          >
            <Users size={20} aria-hidden="true" />{!collapsed && <span>Members</span>}
          </NavLink>
          {canAdminister && <NavLink
            to={`/organizations/${activeOrganization.id}/settings`}
            className={navClass}
            title="Workspace settings"
            onMouseEnter={() => prefetchSettings(activeOrganization.id)}
            onFocus={() => prefetchSettings(activeOrganization.id)}
            onClick={onNavigate}
          >
            <Settings size={20} aria-hidden="true" />{!collapsed && <span>Settings</span>}
          </NavLink>}
          {canAdminister && <NavLink
            to={`/organizations/${activeOrganization.id}/audit-logs`}
            className={navClass}
            title="Audit log"
            onMouseEnter={() => prefetchAuditLogs(activeOrganization.id)}
            onFocus={() => prefetchAuditLogs(activeOrganization.id)}
            onClick={onNavigate}
          >
            <ScrollText size={20} aria-hidden="true" />{!collapsed && <span>Audit log</span>}
          </NavLink>}
          {!collapsed && <p className="app-nav-heading app-nav-heading-projects">Your projects</p>}
          {projectsQuery.isPending && !collapsed && (
            <LoadingSkeleton variant="inline" count={3} label="Loading projects" />
          )}
          {!projectsQuery.isPending && projects.filter((project) => project.organization === activeOrganization.id).map((project) => <div className="app-project-nav-group" key={project.id}>
            <NavLink to={`/organizations/${activeOrganization.id}/projects/${project.id}`} className={navClass} title={project.name} onClick={onNavigate}>
              <FolderKanban size={20} aria-hidden="true" />{!collapsed && <span>{project.name}</span>}
            </NavLink>
            {!collapsed && <NavLink
              to={`/organizations/${activeOrganization.id}/projects/${project.id}/tasks`}
              className="app-subnav-link"
              onMouseEnter={() => prefetchBoard(project.id)}
              onFocus={() => prefetchBoard(project.id)}
              onClick={onNavigate}
            >
              <ListTodo size={20} aria-hidden="true" /><span>Board</span>
            </NavLink>}
          </div>)}
          {!projectsQuery.isPending && projects.filter((project) => project.organization === activeOrganization.id).length === 0 && !collapsed && <p className="app-nav-empty">No active projects</p>}
        </>}
      </nav>

      {organizationsQuery.error && !collapsed && <p className="app-nav-error" role="status">Workspaces could not be loaded.</p>}
      <div className="app-sidebar-footer">
        <div className="app-sidebar-footer-row">
          <div className="app-profile-menu-anchor" ref={profileMenuRef}>
            <button
              className="app-sidebar-profile"
              type="button"
              onClick={() => setUserMenuOpen((open) => !open)}
              aria-label={`${user?.username ?? 'User'} profile menu`}
              aria-haspopup="menu"
              aria-expanded={userMenuOpen}
              title={collapsed ? `${user?.username ?? 'Account'} account menu` : undefined}
            >
              <span className="app-sidebar-avatar" aria-hidden="true">{getInitials(displayName)}</span>
              {!collapsed && <span className="app-sidebar-user-info"><strong>{user?.username ?? 'Account'}</strong><small>{user?.email ?? ''}</small></span>}
              {!collapsed && <ChevronDown className="app-profile-chevron" size={16} aria-hidden="true" />}
            </button>
            {userMenuOpen && <div className="app-profile-menu" role="menu" aria-label="User menu">
              <NavLink role="menuitem" to="/settings" onClick={() => { setUserMenuOpen(false); onNavigate() }}>
                <Settings size={17} aria-hidden="true" /><span>Account settings</span>
              </NavLink>
              <button role="menuitem" type="button" onClick={onSignOut}>
                <LogOut size={17} aria-hidden="true" /><span>Sign out</span>
              </button>
            </div>}
          </div>
          <button
            className="app-collapse-button"
            type="button"
            onClick={onToggleCollapsed}
            aria-label={collapsed ? 'Expand sidebar' : 'Collapse sidebar'}
            title={collapsed ? 'Expand sidebar' : 'Collapse sidebar'}
            aria-expanded={!collapsed}
          >
            {collapsed ? <ChevronRight size={20} aria-hidden="true" /> : <ChevronLeft size={20} aria-hidden="true" />}
          </button>
        </div>
      </div>
    </aside>
  )
}
