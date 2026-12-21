import axios from 'axios'
import { useEffect, useState } from 'react'
import { Link, useParams } from 'react-router-dom'

import { getOrganizationAdminOverview } from '../../services/organizations'
import type { OrganizationAdminOverview } from '../../types/organization'

function messageFor(error: unknown) {
  if (axios.isAxiosError(error)) {
    return error.response?.data?.error?.message ??
      'You may not have permission to view this administration summary.'
  }
  return 'Unable to load administration summary.'
}

export function OrganizationAdminPage() {
  const { organizationId } = useParams()
  const [overview, setOverview] = useState<OrganizationAdminOverview | null>(null)
  const [error, setError] = useState('')

  useEffect(() => {
    let active = true
    if (!organizationId) return
    getOrganizationAdminOverview(organizationId)
      .then((result) => { if (active) setOverview(result) })
      .catch((reason: unknown) => { if (active) setError(messageFor(reason)) })
    return () => { active = false }
  }, [organizationId])

  const countCards = overview ? [
    ['Members', overview.members.total],
    ['Projects', overview.projects.total],
    ['Tasks', overview.tasks.total],
    ['Stored files', overview.storage.files],
    ['Storage used', `${(overview.storage.bytes_used / 1024 / 1024).toFixed(2)} MB`],
    ['Pending invitations', overview.members.pending_invitations],
  ] : []

  return (
    <main className="auth-shell settings-shell">
      <section className="auth-card glass-panel admin-card">
        <div className="auth-brand"><span className="auth-brand-mark">P</span><span>ProjectFlow</span></div>
        <p className="auth-kicker">Workspace administration</p>
        <h1>Administration</h1>
        <p className="auth-subtitle">Organization activity and resource summary.</p>
        {error && <p className="auth-error" role="alert">{error}</p>}
        {!overview && !error && <p role="status">Loading administration summary…</p>}
        {overview && <>
          <div className="admin-stat-grid">
            {countCards.map(([label, value]) => <article className="glass-panel admin-stat" key={label}>
              <span>{label}</span><strong>{value}</strong>
            </article>)}
          </div>
          <div className="admin-breakdowns">
            <section><h2>Projects by status</h2>{Object.entries(overview.projects.by_status).map(([name, count]) => <p key={name}>{name.replaceAll('_', ' ')} <strong>{count}</strong></p>)}</section>
            <section><h2>Tasks by status</h2>{Object.entries(overview.tasks.by_status).map(([name, count]) => <p key={name}>{name.replaceAll('_', ' ')} <strong>{count}</strong></p>)}</section>
            <section><h2>Members by role</h2>{Object.entries(overview.members.by_role).map(([name, count]) => <p key={name}>{name.replaceAll('_', ' ')} <strong>{count}</strong></p>)}</section>
          </div>
        </>}
        <p className="auth-switch"><Link to={`/organizations/${organizationId}/members`}>Manage members</Link>{' · '}<Link to={`/organizations/${organizationId}/settings`}>Workspace settings</Link>{' · '}<Link to={`/organizations/${organizationId}/projects`}>Projects</Link>{' · '}<Link to={`/organizations/${organizationId}/audit-logs`}>Audit log</Link></p>
      </section>
    </main>
  )
}
