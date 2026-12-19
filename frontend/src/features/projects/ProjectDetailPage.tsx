import axios from 'axios'
import { useEffect, useState } from 'react'
import { useNavigate, useParams } from 'react-router-dom'

import { listOrganizationMembers } from '../../services/organizations'
import {
  archiveProject,
  deleteProject,
  getProject,
  listProjectActivities,
  restoreProject,
  updateProject,
} from '../../services/projects'
import type { OrganizationMember } from '../../types/organization'
import type {
  Project,
  ProjectActivity,
  ProjectPriority,
  ProjectStatus,
} from '../../types/project'

function getErrorMessage(error: unknown): string {
  if (!axios.isAxiosError(error)) {
    return 'Unable to manage this project.'
  }
  const details = error.response?.data?.error?.details
  if (details && typeof details === 'object') {
    const firstValue = Object.values(details)[0]
    if (Array.isArray(firstValue)) {
      return String(firstValue[0])
    }
    if (typeof firstValue === 'string') {
      return firstValue
    }
  }
  return error.response?.data?.error?.message ??
    'Unable to manage this project.'
}

export function ProjectDetailPage() {
  const navigate = useNavigate()
  const { organizationId, projectId } = useParams()
  const [project, setProject] = useState<Project | null>(null)
  const [activities, setActivities] = useState<ProjectActivity[]>([])
  const [members, setMembers] = useState<OrganizationMember[]>([])
  const [error, setError] = useState('')
  const [success, setSuccess] = useState('')
  const [submitting, setSubmitting] = useState(false)

  useEffect(() => {
    let active = true
    if (!projectId || !organizationId) {
      return
    }

    Promise.all([
      getProject(projectId),
      listProjectActivities(projectId),
      listOrganizationMembers(organizationId),
    ])
      .then(([projectResult, activitiesResult, membersResult]) => {
        if (active) {
          setProject(projectResult)
          setActivities(activitiesResult)
          setMembers(membersResult)
        }
      })
      .catch((loadError) => {
        if (active) {
          setError(getErrorMessage(loadError))
        }
      })

    return () => {
      active = false
    }
  }, [organizationId, projectId])

  async function saveChanges(
    changes: {
      status?: ProjectStatus
      priority?: ProjectPriority
      project_manager_id?: string | null
      progress_percentage?: number
    },
  ) {
    if (!projectId) {
      return
    }
    setSubmitting(true)
    setError('')
    setSuccess('')
    try {
      const updated = await updateProject(projectId, changes)
      setProject(updated)
      setActivities(await listProjectActivities(projectId))
      setSuccess('Project updated.')
    } catch (updateError) {
      setError(getErrorMessage(updateError))
    } finally {
      setSubmitting(false)
    }
  }

  async function onArchive() {
    if (!projectId) {
      return
    }
    setSubmitting(true)
    setError('')
    setSuccess('')
    try {
      setProject(await archiveProject(projectId))
      setActivities(await listProjectActivities(projectId))
      setSuccess('Project archived.')
    } catch (updateError) {
      setError(getErrorMessage(updateError))
    } finally {
      setSubmitting(false)
    }
  }

  async function onRestore() {
    if (!projectId) {
      return
    }
    setSubmitting(true)
    setError('')
    setSuccess('')
    try {
      setProject(await restoreProject(projectId))
      setActivities(await listProjectActivities(projectId))
      setSuccess('Project restored.')
    } catch (updateError) {
      setError(getErrorMessage(updateError))
    } finally {
      setSubmitting(false)
    }
  }

  async function onDelete() {
    if (
      !projectId ||
      !window.confirm('Delete this project?')
    ) {
      return
    }
    setSubmitting(true)
    setError('')
    try {
      await deleteProject(projectId)
      navigate(`/organizations/${organizationId}/projects`)
    } catch (deleteError) {
      setError(getErrorMessage(deleteError))
    } finally {
      setSubmitting(false)
    }
  }

  if (!project) {
    return (
      <main className="auth-shell">
        <section className="auth-card glass-panel">
          <p className="auth-subtitle">
            {error || 'Loading project...'}
          </p>
        </section>
      </main>
    )
  }

  return (
    <main className="auth-shell settings-shell">
      <section className="auth-card glass-panel settings-card">
        <p className="auth-kicker">{project.key}</p>
        <h1>{project.name}</h1>
        <p className="auth-subtitle">{project.description}</p>

        {error && <p className="auth-error" role="alert">{error}</p>}
        {success && (
          <p className="auth-success" role="status">{success}</p>
        )}

        <label className="label" htmlFor="project-status">
          Status
        </label>
        <select
          id="project-status"
          className="input"
          value={project.status}
          disabled={submitting}
          onChange={(event) =>
            void saveChanges({
              status: event.target.value as ProjectStatus,
            })
          }
        >
          <option value="planning">Planning</option>
          <option value="active">Active</option>
          <option value="on_hold">On Hold</option>
          <option value="completed">Completed</option>
          <option value="cancelled">Cancelled</option>
        </select>

        <label className="label" htmlFor="project-priority">
          Priority
        </label>
        <select
          id="project-priority"
          className="input"
          value={project.priority}
          disabled={submitting}
          onChange={(event) =>
            void saveChanges({
              priority: event.target.value as ProjectPriority,
            })
          }
        >
          <option value="low">Low</option>
          <option value="medium">Medium</option>
          <option value="high">High</option>
          <option value="urgent">Urgent</option>
        </select>

        <label className="label" htmlFor="project-progress">
          Progress ({project.progress_percentage}%)
        </label>
        <input
          id="project-progress"
          className="input"
          type="range"
          min="0"
          max="100"
          value={project.progress_percentage}
          disabled={
            submitting ||
            project.status === 'completed' ||
            project.status === 'planning' ||
            project.status === 'cancelled'
          }
          onChange={(event) =>
            void saveChanges({
              progress_percentage: Number(event.target.value),
            })
          }
        />

        <label className="label" htmlFor="project-manager">
          Project manager
        </label>
        <select
          id="project-manager"
          className="input"
          value={project.project_manager ?? ''}
          disabled={submitting}
          onChange={(event) =>
            void saveChanges({
              project_manager_id: event.target.value || null,
            })
          }
        >
          <option value="">Unassigned</option>
          {members.map((member) => (
            <option key={member.id} value={member.user}>
              {member.username} ({member.role})
            </option>
          ))}
        </select>

        <div className="project-actions">
          {project.archived_at ? (
            <button
              className="btn btn-secondary"
              type="button"
              disabled={submitting}
              onClick={() => void onRestore()}
            >
              Restore
            </button>
          ) : (
            <button
              className="btn btn-secondary"
              type="button"
              disabled={submitting}
              onClick={() => void onArchive()}
            >
              Archive
            </button>
          )}
          <button
            className="btn btn-danger"
            type="button"
            disabled={submitting}
            onClick={() => void onDelete()}
          >
            Delete
          </button>
        </div>

        <h2>Activity</h2>
        <div className="member-list">
          {activities.map((activity) => (
            <article className="member-row" key={activity.id}>
              <div>
                <strong>{activity.action}</strong>
                <span>
                  {new Date(activity.created_at).toLocaleString()}
                </span>
              </div>
            </article>
          ))}
        </div>

        <p className="auth-switch">
          <button
            type="button"
            className="auth-link"
            onClick={() =>
              navigate(`/organizations/${organizationId}/projects`)
            }
          >
            Back to projects
          </button>
        </p>
      </section>
    </main>
  )
}
