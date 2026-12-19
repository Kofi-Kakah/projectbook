import axios from 'axios'
import { useEffect, useState } from 'react'
import { useNavigate, useParams } from 'react-router-dom'

import { listOrganizationMembers } from '../../services/organizations'
import {
  archiveProject,
  deleteProject,
  getProject,
  listProjectActivities,
  listProjectMembers,
  restoreProject,
  addProjectMember,
  removeProjectMember,
  updateProject,
  updateProjectMemberRole,
} from '../../services/projects'
import { useAuthStore } from '../../stores/authStore'
import type { OrganizationMember } from '../../types/organization'
import type {
  Project,
  ProjectActivity,
  ProjectMember,
  ProjectMemberRole,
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
  const currentUser = useAuthStore((state) => state.user)
  const { organizationId, projectId } = useParams()
  const [project, setProject] = useState<Project | null>(null)
  const [activities, setActivities] = useState<ProjectActivity[]>([])
  const [members, setMembers] = useState<OrganizationMember[]>([])
  const [projectMembers, setProjectMembers] = useState<
    ProjectMember[]
  >([])
  const [memberEmail, setMemberEmail] = useState('')
  const [memberRole, setMemberRole] =
    useState<ProjectMemberRole>('member')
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
      listProjectMembers(projectId),
    ])
      .then(([
        projectResult,
        activitiesResult,
        membersResult,
        projectMembersResult,
      ]) => {
        if (active) {
          setProject(projectResult)
          setActivities(activitiesResult)
          setMembers(membersResult)
          setProjectMembers(projectMembersResult)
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

  const currentOrganizationMember = members.find(
    (member) => member.user === currentUser?.id,
  )
  const currentProjectMember = projectMembers.find(
    (member) => member.user === currentUser?.id,
  )
  const canManageProject =
    currentOrganizationMember?.role === 'owner' ||
    currentOrganizationMember?.role === 'admin' ||
    currentOrganizationMember?.role === 'project_manager' ||
    project?.project_manager === currentUser?.id ||
    currentProjectMember?.role === 'project_manager'
  const canManageMembers =
    currentOrganizationMember?.role === 'owner' ||
    currentOrganizationMember?.role === 'admin' ||
    currentOrganizationMember?.role === 'project_manager' ||
    project?.project_manager === currentUser?.id ||
    currentProjectMember?.role === 'project_manager'

  async function reloadProjectMembers() {
    if (!projectId) {
      return
    }
    setProjectMembers(await listProjectMembers(projectId))
  }

  async function onAddMember(event: React.FormEvent) {
    event.preventDefault()
    if (!projectId || !memberEmail) {
      return
    }
    setSubmitting(true)
    setError('')
    setSuccess('')
    try {
      await addProjectMember(projectId, memberEmail, memberRole)
      setMemberEmail('')
      setSuccess('Project member added.')
      await reloadProjectMembers()
    } catch (addError) {
      setError(getErrorMessage(addError))
    } finally {
      setSubmitting(false)
    }
  }

  async function onMemberRole(
    member: ProjectMember,
    role: ProjectMemberRole,
  ) {
    if (!projectId) {
      return
    }
    setSubmitting(true)
    setError('')
    setSuccess('')
    try {
      await updateProjectMemberRole(projectId, member.user, role)
      setSuccess(`${member.username}'s project role updated.`)
      await reloadProjectMembers()
    } catch (updateError) {
      setError(getErrorMessage(updateError))
    } finally {
      setSubmitting(false)
    }
  }

  async function onRemoveMember(member: ProjectMember) {
    if (
      !projectId ||
      !window.confirm(`Remove ${member.username} from this project?`)
    ) {
      return
    }
    setSubmitting(true)
    setError('')
    setSuccess('')
    try {
      await removeProjectMember(projectId, member.user)
      setSuccess(`${member.username} removed from project.`)
      await reloadProjectMembers()
    } catch (removeError) {
      setError(getErrorMessage(removeError))
    } finally {
      setSubmitting(false)
    }
  }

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
          disabled={submitting || !canManageProject}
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
          disabled={submitting || !canManageProject}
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
            !canManageProject ||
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
          disabled={submitting || !canManageProject}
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
              disabled={submitting || !canManageProject}
              onClick={() => void onRestore()}
            >
              Restore
            </button>
          ) : (
            <button
              className="btn btn-secondary"
              type="button"
              disabled={submitting || !canManageProject}
              onClick={() => void onArchive()}
            >
              Archive
            </button>
          )}
          <button
            className="btn btn-danger"
            type="button"
            disabled={submitting || !canManageProject}
            onClick={() => void onDelete()}
          >
            Delete
          </button>
        </div>

        <button
          className="btn btn-primary auth-submit"
          type="button"
          onClick={() =>
            navigate(
              `/organizations/${organizationId}/projects/${projectId}/tasks`,
            )
          }
        >
          View tasks
        </button>

        <h2>Project members</h2>
        {canManageMembers && (
          <form className="member-add-form" onSubmit={onAddMember}>
            <label className="label" htmlFor="project-member-email">
              Organization member email
            </label>
            <input
              id="project-member-email"
              className="input"
              type="email"
              value={memberEmail}
              onChange={(event) => setMemberEmail(event.target.value)}
            />
            <label className="label" htmlFor="project-member-role">
              Project role
            </label>
            <select
              id="project-member-role"
              className="input"
              value={memberRole}
              onChange={(event) =>
                setMemberRole(
                  event.target.value as ProjectMemberRole,
                )
              }
            >
              <option value="project_manager">Project Manager</option>
              <option value="member">Member</option>
              <option value="guest">Guest</option>
            </select>
            <button
              className="btn btn-primary auth-submit"
              type="submit"
              disabled={submitting}
            >
              Add project member
            </button>
          </form>
        )}

        <div className="member-list">
          {projectMembers.map((member) => (
            <article className="member-row" key={member.id}>
              <div>
                <strong>{member.username}</strong>
                <span>{member.user_email}</span>
              </div>
              {canManageMembers &&
              member.user !== project.project_manager ? (
                <div className="member-actions">
                  <select
                    className="input"
                    value={member.role}
                    disabled={submitting}
                    onChange={(event) =>
                      void onMemberRole(
                        member,
                        event.target.value as ProjectMemberRole,
                      )
                    }
                  >
                    <option value="project_manager">
                      Project Manager
                    </option>
                    <option value="member">Member</option>
                    <option value="guest">Guest</option>
                  </select>
                  <button
                    className="btn btn-danger"
                    type="button"
                    disabled={submitting}
                    onClick={() => void onRemoveMember(member)}
                  >
                    Remove
                  </button>
                </div>
              ) : (
                <span className="member-role">{member.role}</span>
              )}
            </article>
          ))}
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
