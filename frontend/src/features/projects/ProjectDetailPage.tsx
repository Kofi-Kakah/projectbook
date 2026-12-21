import axios from 'axios'
import { useState } from 'react'
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { Link, useNavigate, useParams } from 'react-router-dom'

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
import { Dropdown } from '../../components/ui/Dropdown'
import type {
  ProjectMember,
  ProjectMemberRole,
  ProjectPriority,
  ProjectStatus,
} from '../../types/project'
import { LoadingSkeleton } from '../../components/ui/LoadingSkeleton'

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
  const queryClient = useQueryClient()
  const currentUser = useAuthStore((state) => state.user)
  const { organizationId, projectId } = useParams()
  const detailQuery = useQuery({
    queryKey: ['project-detail-bundle', organizationId, projectId],
    queryFn: async () => {
      const [projectResult, activitiesResult, membersResult, projectMembersResult] = await Promise.all([
        getProject(projectId!),
        listProjectActivities(projectId!),
        listOrganizationMembers(organizationId!),
        listProjectMembers(projectId!),
      ])
      return { projectResult, activitiesResult, membersResult, projectMembersResult }
    },
    enabled: Boolean(organizationId && projectId),
    staleTime: 30_000,
  })
  const project = detailQuery.data?.projectResult ?? null
  const activities = detailQuery.data?.activitiesResult ?? []
  const members = detailQuery.data?.membersResult ?? []
  const projectMembers = detailQuery.data?.projectMembersResult ?? []
  const [memberEmail, setMemberEmail] = useState('')
  const [memberRole, setMemberRole] =
    useState<ProjectMemberRole>('member')
  const [error, setError] = useState('')
  const [success, setSuccess] = useState('')

  const invalidateBundle = () =>
    queryClient.invalidateQueries({ queryKey: ['project-detail-bundle', organizationId, projectId] })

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

  const addMemberMutation = useMutation({
    mutationFn: () => addProjectMember(projectId!, memberEmail, memberRole),
    onMutate: () => {
      setError('')
      setSuccess('')
    },
    onSuccess: async () => {
      setMemberEmail('')
      setSuccess('Project member added.')
      await invalidateBundle()
    },
    onError: (addError) => setError(getErrorMessage(addError)),
  })

  const memberRoleMutation = useMutation({
    mutationFn: ({ member, role }: { member: ProjectMember; role: ProjectMemberRole }) =>
      updateProjectMemberRole(projectId!, member.user, role),
    onMutate: () => {
      setError('')
      setSuccess('')
    },
    onSuccess: async (_data, { member }) => {
      setSuccess(`${member.username}'s project role updated.`)
      await invalidateBundle()
    },
    onError: (updateError) => setError(getErrorMessage(updateError)),
  })

  const removeMemberMutation = useMutation({
    mutationFn: (member: ProjectMember) =>
      removeProjectMember(projectId!, member.user),
    onMutate: () => {
      setError('')
      setSuccess('')
    },
    onSuccess: async (_data, member) => {
      setSuccess(`${member.username} removed from project.`)
      await invalidateBundle()
    },
    onError: (removeError) => setError(getErrorMessage(removeError)),
  })

  const updateProjectMutation = useMutation({
    mutationFn: (changes: {
      status?: ProjectStatus
      priority?: ProjectPriority
      project_manager_id?: string | null
      progress_percentage?: number
    }) => updateProject(projectId!, changes),
    onMutate: () => {
      setError('')
      setSuccess('')
    },
    onSuccess: async () => {
      setSuccess('Project updated.')
      await Promise.all([
        invalidateBundle(),
        queryClient.invalidateQueries({ queryKey: ['projects', organizationId] }),
      ])
    },
    onError: (updateError) => setError(getErrorMessage(updateError)),
  })

  const archiveMutation = useMutation({
    mutationFn: () => archiveProject(projectId!),
    onMutate: () => {
      setError('')
      setSuccess('')
    },
    onSuccess: async () => {
      setSuccess('Project archived.')
      await Promise.all([
        invalidateBundle(),
        queryClient.invalidateQueries({ queryKey: ['projects', organizationId] }),
      ])
    },
    onError: (updateError) => setError(getErrorMessage(updateError)),
  })

  const restoreMutation = useMutation({
    mutationFn: () => restoreProject(projectId!),
    onMutate: () => {
      setError('')
      setSuccess('')
    },
    onSuccess: async () => {
      setSuccess('Project restored.')
      await Promise.all([
        invalidateBundle(),
        queryClient.invalidateQueries({ queryKey: ['projects', organizationId] }),
      ])
    },
    onError: (updateError) => setError(getErrorMessage(updateError)),
  })

  const deleteMutation = useMutation({
    mutationFn: () => deleteProject(projectId!),
    onMutate: () => setError(''),
    onSuccess: async () => {
      await queryClient.invalidateQueries({ queryKey: ['projects', organizationId] })
      navigate(`/organizations/${organizationId}/projects`)
    },
    onError: (deleteError) => setError(getErrorMessage(deleteError)),
  })

  const submitting =
    addMemberMutation.isPending ||
    memberRoleMutation.isPending ||
    removeMemberMutation.isPending ||
    updateProjectMutation.isPending ||
    archiveMutation.isPending ||
    restoreMutation.isPending ||
    deleteMutation.isPending

  async function onAddMember(event: React.FormEvent) {
    event.preventDefault()
    if (!projectId || !memberEmail) {
      return
    }
    await addMemberMutation.mutateAsync().catch(() => undefined)
  }

  async function onMemberRole(
    member: ProjectMember,
    role: ProjectMemberRole,
  ) {
    if (!projectId) {
      return
    }
    await memberRoleMutation.mutateAsync({ member, role }).catch(() => undefined)
  }

  async function onRemoveMember(member: ProjectMember) {
    if (
      !projectId ||
      !window.confirm(`Remove ${member.username} from this project?`)
    ) {
      return
    }
    await removeMemberMutation.mutateAsync(member).catch(() => undefined)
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
    await updateProjectMutation.mutateAsync(changes).catch(() => undefined)
  }

  async function onArchive() {
    if (!projectId) {
      return
    }
    await archiveMutation.mutateAsync().catch(() => undefined)
  }

  async function onRestore() {
    if (!projectId) {
      return
    }
    await restoreMutation.mutateAsync().catch(() => undefined)
  }

  async function onDelete() {
    if (
      !projectId ||
      !window.confirm('Delete this project?')
    ) {
      return
    }
    await deleteMutation.mutateAsync().catch(() => undefined)
  }

  if (!project) {
    if (detailQuery.isPending) {
      return (
        <main className="auth-shell settings-shell">
          <section className="auth-card glass-panel settings-card">
            <LoadingSkeleton variant="form" count={6} label="Loading project details" />
          </section>
        </main>
      )
    }
    return (
      <main className="auth-shell">
        <section className="auth-card glass-panel">
          <p className="auth-subtitle">
            {error || (detailQuery.error ? getErrorMessage(detailQuery.error) : 'Project not found.')}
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
        <Dropdown
          id="project-status"
          value={project.status}
          ariaLabel="Project status"
          options={[
            { value: 'planning', label: 'Planning' },
            { value: 'active', label: 'Active' },
            { value: 'on_hold', label: 'On Hold' },
            { value: 'completed', label: 'Completed' },
            { value: 'cancelled', label: 'Cancelled' },
          ]}
          disabled={submitting || !canManageProject}
          onChange={(value) =>
            void saveChanges({
              status: value as ProjectStatus,
            })
          }
        />

        <label className="label" htmlFor="project-priority">
          Priority
        </label>
        <Dropdown
          id="project-priority"
          value={project.priority}
          ariaLabel="Project priority"
          options={[
            { value: 'low', label: 'Low' },
            { value: 'medium', label: 'Medium' },
            { value: 'high', label: 'High' },
            { value: 'urgent', label: 'Urgent' },
          ]}
          disabled={submitting || !canManageProject}
          onChange={(value) =>
            void saveChanges({
              priority: value as ProjectPriority,
            })
          }
        />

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
        <Dropdown
          id="project-manager"
          value={project.project_manager ?? ''}
          ariaLabel="Project manager"
          options={[
            { value: '', label: 'Unassigned' },
            ...members.map((member) => ({
              value: member.user,
              label: `${member.username} (${member.role})`,
            })),
          ]}
          disabled={submitting || !canManageProject}
          onChange={(value) =>
            void saveChanges({
              project_manager_id: value || null,
            })
          }
        />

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

        <Link
          className="btn btn-primary auth-submit"
          to={`/organizations/${organizationId}/projects/${projectId}/tasks`}
        >
          View tasks
        </Link>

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
            <Dropdown
              id="project-member-role"
              value={memberRole}
              ariaLabel="Project member role"
              options={[
                { value: 'project_manager', label: 'Project Manager' },
                { value: 'member', label: 'Member' },
                { value: 'guest', label: 'Guest' },
              ]}
              onChange={(value) => setMemberRole(value as ProjectMemberRole)}
            />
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
                  <Dropdown
                    value={member.role}
                    ariaLabel={`Role for ${member.username}`}
                    options={[
                      { value: 'project_manager', label: 'Project Manager' },
                      { value: 'member', label: 'Member' },
                      { value: 'guest', label: 'Guest' },
                    ]}
                    disabled={submitting}
                    onChange={(value) =>
                      void onMemberRole(
                        member,
                        value as ProjectMemberRole,
                      )
                    }
                  />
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
          <Link
            className="auth-link"
            to={`/organizations/${organizationId}/projects`}
          >
            Back to projects
          </Link>
        </p>
      </section>
    </main>
  )
}
