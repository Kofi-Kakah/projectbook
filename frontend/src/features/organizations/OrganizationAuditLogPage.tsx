import axios from 'axios'
import { useState } from 'react'
import { useQuery } from '@tanstack/react-query'
import { Link, useParams } from 'react-router-dom'

import { listOrganizationAuditLogs } from '../../services/organizations'
import { LoadingSkeleton } from '../../components/ui/LoadingSkeleton'

export function OrganizationAuditLogPage() {
  const { organizationId } = useParams()
  const [page, setPage] = useState(1)
  const auditQuery = useQuery({
    queryKey: ['organization-audit-logs', organizationId, page],
    queryFn: () => listOrganizationAuditLogs(organizationId!, page),
    enabled: Boolean(organizationId),
    staleTime: 45_000,
    placeholderData: (previous) => previous,
    retry: false,
  })
  const entries = auditQuery.data?.results ?? []
  const error = auditQuery.error
    ? axios.isAxiosError(auditQuery.error)
      ? auditQuery.error.response?.data?.error?.message ?? 'Unable to load audit logs.'
      : 'Unable to load audit logs.'
    : ''

  return <main className="auth-shell settings-shell">
    <section className="auth-card glass-panel admin-card">
      <div className="auth-brand"><span className="auth-brand-mark">P</span><span>Projectbook</span></div>
      <p className="auth-kicker">Security and governance</p>
      <h1>Audit log</h1>
      <p className="auth-subtitle">Organization changes and resource activity, newest first.</p>
      {error && <p className="auth-error" role="alert">{error}</p>}
      {auditQuery.isPending && (
        <LoadingSkeleton variant="list" count={5} label="Loading audit log" />
      )}
      {!auditQuery.isPending && !error && entries.length === 0 && <p>No audit events have been recorded yet.</p>}
      <div className="audit-list">
        {entries.map((entry) => <article className="glass-panel audit-entry" key={entry.id}>
          <div><strong>{entry.action.replaceAll('_', ' ')}</strong><span>{entry.actor_username ?? 'System'} · {entry.target_type}</span></div>
          <time dateTime={entry.created_at}>{new Date(entry.created_at).toLocaleString()}</time>
          {Object.keys(entry.changes).length > 0 && <pre>{JSON.stringify(entry.changes, null, 2)}</pre>}
        </article>)}
      </div>
      {(auditQuery.data?.count ?? 0) > 20 && <nav className="audit-pagination" aria-label="Audit log pages">
        <button type="button" className="btn btn-secondary" disabled={page <= 1 || auditQuery.isFetching} onClick={() => setPage((current) => current - 1)}>Previous</button>
        <span>Page {page} of {Math.ceil((auditQuery.data?.count ?? 0) / 20)}</span>
        <button type="button" className="btn btn-secondary" disabled={page >= Math.ceil((auditQuery.data?.count ?? 0) / 20) || auditQuery.isFetching} onClick={() => setPage((current) => current + 1)}>Next</button>
      </nav>}
      <p className="auth-switch"><Link to={`/organizations/${organizationId}/admin`}>Administration summary</Link></p>
    </section>
  </main>
}
