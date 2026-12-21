import axios from 'axios'
import { useEffect, useState } from 'react'
import { Link, useParams } from 'react-router-dom'

import { listOrganizationAuditLogs } from '../../services/organizations'
import type { OrganizationAuditEntry } from '../../types/organization'

export function OrganizationAuditLogPage() {
  const { organizationId } = useParams()
  const [entries, setEntries] = useState<OrganizationAuditEntry[]>([])
  const [error, setError] = useState('')
  const [loading, setLoading] = useState(true)

  useEffect(() => {
    let active = true
    if (!organizationId) return
    listOrganizationAuditLogs(organizationId)
      .then((result) => { if (active) setEntries(result) })
      .catch((reason: unknown) => {
        if (active) setError(axios.isAxiosError(reason)
          ? reason.response?.data?.error?.message ?? 'Unable to load audit logs.'
          : 'Unable to load audit logs.')
      })
      .finally(() => { if (active) setLoading(false) })
    return () => { active = false }
  }, [organizationId])

  return <main className="auth-shell settings-shell">
    <section className="auth-card glass-panel admin-card">
      <div className="auth-brand"><span className="auth-brand-mark">P</span><span>ProjectFlow</span></div>
      <p className="auth-kicker">Security and governance</p>
      <h1>Audit log</h1>
      <p className="auth-subtitle">Organization changes and resource activity, newest first.</p>
      {error && <p className="auth-error" role="alert">{error}</p>}
      {loading && <p role="status">Loading audit log…</p>}
      {!loading && !error && entries.length === 0 && <p>No audit events have been recorded yet.</p>}
      <div className="audit-list">
        {entries.map((entry) => <article className="glass-panel audit-entry" key={entry.id}>
          <div><strong>{entry.action.replaceAll('_', ' ')}</strong><span>{entry.actor_username ?? 'System'} · {entry.target_type}</span></div>
          <time dateTime={entry.created_at}>{new Date(entry.created_at).toLocaleString()}</time>
          {Object.keys(entry.changes).length > 0 && <pre>{JSON.stringify(entry.changes, null, 2)}</pre>}
        </article>)}
      </div>
      <p className="auth-switch"><Link to={`/organizations/${organizationId}/admin`}>Administration summary</Link></p>
    </section>
  </main>
}
