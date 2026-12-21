import axios from 'axios'
import { useState } from 'react'
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { Link, useNavigate, useParams } from 'react-router-dom'

import {
  addTaskAssignee,
  addTaskDependency,
  createTaskSubtask,
  deleteTask,
  getTask,
  listTaskActivities,
  listTaskAssignees,
  listTaskDependencies,
  listTaskSubtasks,
  listTasks,
  removeTaskAssignee,
  removeTaskDependency,
  updateTask,
} from '../../services/tasks'
import { listProjectMembers } from '../../services/projects'
import { Dropdown } from '../../components/ui/Dropdown'
import type {
  TaskAssignee,
  TaskDependency,
  TaskPriority,
  TaskStatus,
} from '../../types/project'
import { LoadingSkeleton } from '../../components/ui/LoadingSkeleton'

function getErrorMessage(error: unknown): string {
  if (!axios.isAxiosError(error)) {
    return 'Unable to manage this task.'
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
    'Unable to manage this task.'
}

export function TaskDetailPage() {
  const navigate = useNavigate()
  const queryClient = useQueryClient()
  const { organizationId, projectId, taskId } = useParams()
  const detailQuery = useQuery({
    queryKey: ['task-detail-bundle', organizationId, projectId, taskId],
    queryFn: async () => {
      const [taskResult, activitiesResult, assigneesResult, projectMembersResult, dependenciesResult, subtasksResult, availableTasksResult] = await Promise.all([
        getTask(taskId!),
        listTaskActivities(taskId!),
        listTaskAssignees(taskId!),
        listProjectMembers(projectId!),
        listTaskDependencies(taskId!),
        listTaskSubtasks(taskId!),
        listTasks(projectId!),
      ])
      return { taskResult, activitiesResult, assigneesResult, projectMembersResult, dependenciesResult, subtasksResult, availableTasksResult }
    },
    enabled: Boolean(taskId && projectId && organizationId),
    staleTime: 30_000,
  })
  const task = detailQuery.data?.taskResult ?? null
  const activities = detailQuery.data?.activitiesResult ?? []
  const assignees = detailQuery.data?.assigneesResult ?? []
  const projectMembers = detailQuery.data?.projectMembersResult ?? []
  const dependencies = detailQuery.data?.dependenciesResult ?? []
  const subtasks = detailQuery.data?.subtasksResult ?? []
  const availableTasks = detailQuery.data?.availableTasksResult ?? []
  const [dependencyId, setDependencyId] = useState('')
  const [subtaskTitle, setSubtaskTitle] = useState('')
  const [selectedAssignee, setSelectedAssignee] = useState('')
  const [error, setError] = useState('')
  const [success, setSuccess] = useState('')

  const invalidateBundle = () =>
    queryClient.invalidateQueries({ queryKey: ['task-detail-bundle', organizationId, projectId, taskId] })

  const addDependencyMutation = useMutation({
    mutationFn: () => addTaskDependency(taskId!, dependencyId),
    onMutate: () => {
      setError('')
      setSuccess('')
    },
    onSuccess: async () => {
      setDependencyId('')
      setSuccess('Task dependency added.')
      await invalidateBundle()
    },
    onError: (dependencyError) => setError(getErrorMessage(dependencyError)),
  })

  const removeDependencyMutation = useMutation({
    mutationFn: (dependency: TaskDependency) =>
      removeTaskDependency(taskId!, dependency.depends_on),
    onMutate: () => {
      setError('')
      setSuccess('')
    },
    onSuccess: async () => {
      setSuccess('Task dependency removed.')
      await invalidateBundle()
    },
    onError: (dependencyError) => setError(getErrorMessage(dependencyError)),
  })

  const createSubtaskMutation = useMutation({
    mutationFn: () =>
      createTaskSubtask(taskId!, {
        title: subtaskTitle,
        description: '',
        priority: 'medium',
      }),
    onMutate: () => {
      setError('')
      setSuccess('')
    },
    onSuccess: async () => {
      setSubtaskTitle('')
      setSuccess('Subtask created.')
      await Promise.all([
        invalidateBundle(),
        queryClient.invalidateQueries({ queryKey: ['tasks', projectId] }),
      ])
    },
    onError: (subtaskError) => setError(getErrorMessage(subtaskError)),
  })

  const addAssigneeMutation = useMutation({
    mutationFn: () => addTaskAssignee(taskId!, selectedAssignee),
    onMutate: () => {
      setError('')
      setSuccess('')
    },
    onSuccess: async () => {
      setSelectedAssignee('')
      setSuccess('Task assignee added.')
      await Promise.all([
        invalidateBundle(),
        queryClient.invalidateQueries({ queryKey: ['tasks', projectId] }),
      ])
    },
    onError: (assignError) => setError(getErrorMessage(assignError)),
  })

  const removeAssigneeMutation = useMutation({
    mutationFn: (assignee: TaskAssignee) =>
      removeTaskAssignee(taskId!, assignee.user),
    onMutate: () => {
      setError('')
      setSuccess('')
    },
    onSuccess: async (_data, assignee) => {
      setSuccess(`${assignee.username} removed from task.`)
      await Promise.all([
        invalidateBundle(),
        queryClient.invalidateQueries({ queryKey: ['tasks', projectId] }),
      ])
    },
    onError: (removeError) => setError(getErrorMessage(removeError)),
  })

  const updateTaskMutation = useMutation({
    mutationFn: (changes: { status?: TaskStatus; priority?: TaskPriority }) =>
      updateTask(taskId!, changes),
    onMutate: () => {
      setError('')
      setSuccess('')
    },
    onSuccess: async () => {
      setSuccess('Task updated.')
      await Promise.all([
        invalidateBundle(),
        queryClient.invalidateQueries({ queryKey: ['tasks', projectId] }),
      ])
    },
    onError: (updateError) => setError(getErrorMessage(updateError)),
  })

  const deleteTaskMutation = useMutation({
    mutationFn: () => deleteTask(taskId!),
    onMutate: () => setError(''),
    onSuccess: async () => {
      await queryClient.invalidateQueries({ queryKey: ['tasks', projectId] })
      navigate(
        `/organizations/${organizationId}/projects/${projectId}/tasks`,
      )
    },
    onError: (deleteError) => setError(getErrorMessage(deleteError)),
  })

  const submitting =
    addDependencyMutation.isPending ||
    removeDependencyMutation.isPending ||
    createSubtaskMutation.isPending ||
    addAssigneeMutation.isPending ||
    removeAssigneeMutation.isPending ||
    updateTaskMutation.isPending ||
    deleteTaskMutation.isPending

  async function onAddDependency() {
    if (!taskId || !dependencyId) {
      return
    }
    await addDependencyMutation.mutateAsync().catch(() => undefined)
  }

  async function onRemoveDependency(dependency: TaskDependency) {
    if (!taskId) {
      return
    }
    await removeDependencyMutation.mutateAsync(dependency).catch(() => undefined)
  }

  async function onCreateSubtask() {
    if (!taskId || !subtaskTitle.trim()) {
      return
    }
    await createSubtaskMutation.mutateAsync().catch(() => undefined)
  }

  async function onAddAssignee() {
    if (!taskId || !selectedAssignee) {
      return
    }
    await addAssigneeMutation.mutateAsync().catch(() => undefined)
  }

  async function onRemoveAssignee(assignee: TaskAssignee) {
    if (
      !taskId ||
      !window.confirm(`Remove ${assignee.username} from this task?`)
    ) {
      return
    }
    await removeAssigneeMutation.mutateAsync(assignee).catch(() => undefined)
  }

  async function saveChanges(changes: {
    status?: TaskStatus
    priority?: TaskPriority
  }) {
    if (!taskId) {
      return
    }
    await updateTaskMutation.mutateAsync(changes).catch(() => undefined)
  }

  async function onDelete() {
    if (!taskId || !window.confirm('Delete this task?')) {
      return
    }
    await deleteTaskMutation.mutateAsync().catch(() => undefined)
  }

  if (!task) {
    if (detailQuery.isPending) {
      return (
        <main className="auth-shell settings-shell">
          <section className="auth-card glass-panel settings-card">
            <LoadingSkeleton variant="form" count={7} label="Loading task details" />
          </section>
        </main>
      )
    }
    return (
      <main className="auth-shell">
        <section className="auth-card glass-panel">
          <p className="auth-subtitle">
            {error || (detailQuery.error ? getErrorMessage(detailQuery.error) : 'Task not found.')}
          </p>
        </section>
      </main>
    )
  }

  return (
    <main className="auth-shell settings-shell">
      <section className="auth-card glass-panel settings-card">
        <p className="auth-kicker">{task.key}</p>
        <h1>{task.title}</h1>
        <p className="auth-subtitle">{task.description}</p>

        {error && <p className="auth-error" role="alert">{error}</p>}
        {success && (
          <p className="auth-success" role="status">{success}</p>
        )}

        <label className="label" htmlFor="task-status">Status</label>
        <Dropdown
          id="task-status"
          value={task.status}
          ariaLabel="Task status"
          options={[
            { value: 'todo', label: 'To Do' },
            { value: 'in_progress', label: 'In Progress' },
            { value: 'in_review', label: 'In Review' },
            { value: 'completed', label: 'Completed' },
          ]}
          disabled={submitting}
          onChange={(value) =>
            void saveChanges({
              status: value as TaskStatus,
            })
          }
        />

        <label className="label" htmlFor="task-priority">Priority</label>
        <Dropdown
          id="task-priority"
          value={task.priority}
          ariaLabel="Task priority"
          options={[
            { value: 'low', label: 'Low' },
            { value: 'medium', label: 'Medium' },
            { value: 'high', label: 'High' },
            { value: 'urgent', label: 'Urgent' },
          ]}
          disabled={submitting}
          onChange={(value) =>
            void saveChanges({
              priority: value as TaskPriority,
            })
          }
        />

        <p className="auth-subtitle">
          Labels: {task.labels.join(', ') || 'None'}
        </p>

        <h2>Assignees</h2>
        <label className="label" htmlFor="task-assignee">
          Project member
        </label>
        <Dropdown
          id="task-assignee"
          value={selectedAssignee}
          ariaLabel="Choose project member to assign"
          options={[
            { value: '', label: 'Choose a project member' },
            ...projectMembers
              .filter((member) => !assignees.some((assignee) => assignee.user === member.user))
              .map((member) => ({ value: member.user, label: `${member.username} (${member.role})` })),
          ]}
          disabled={submitting}
          onChange={setSelectedAssignee}
        />
        <button
          className="btn btn-primary auth-submit"
          type="button"
          disabled={submitting || !selectedAssignee}
          onClick={() => void onAddAssignee()}
        >
          Add assignee
        </button>

        <div className="member-list">
          {assignees.map((assignee) => (
            <article className="member-row" key={assignee.id}>
              <div>
                <strong>{assignee.username}</strong>
                <span>{assignee.user_email}</span>
              </div>
              <button
                className="btn btn-danger"
                type="button"
                disabled={submitting}
                onClick={() => void onRemoveAssignee(assignee)}
              >
                Remove
              </button>
            </article>
          ))}
        </div>

        <h2>Dependencies</h2>
        <label className="label" htmlFor="task-dependency">
          Depends on task
        </label>
        <Dropdown
          id="task-dependency"
          value={dependencyId}
          ariaLabel="Choose task dependency"
          options={[
            { value: '', label: 'Choose a task' },
            ...availableTasks
              .filter((candidate) => candidate.id !== task.id && !dependencies.some((dependency) => dependency.depends_on === candidate.id))
              .map((candidate) => ({ value: candidate.id, label: `${candidate.key} - ${candidate.title}` })),
          ]}
          disabled={submitting}
          onChange={setDependencyId}
        />
        <button
          className="btn btn-primary auth-submit"
          type="button"
          disabled={submitting || !dependencyId}
          onClick={() => void onAddDependency()}
        >
          Add dependency
        </button>

        <div className="member-list">
          {dependencies.map((dependency) => {
            const dependencyTask = availableTasks.find(
              (availableTask) =>
                availableTask.id === dependency.depends_on,
            )
            return (
              <article className="member-row" key={dependency.id}>
                <div>
                  <strong>
                    {dependencyTask?.key ?? dependency.depends_on}
                  </strong>
                  <span>{dependencyTask?.title ?? 'Task dependency'}</span>
                </div>
                <button
                  className="btn btn-danger"
                  type="button"
                  disabled={submitting}
                  onClick={() => void onRemoveDependency(dependency)}
                >
                  Remove
                </button>
              </article>
            )
          })}
        </div>

        <h2>Subtasks</h2>
        <label className="label" htmlFor="subtask-title">
          Subtask title
        </label>
        <input
          id="subtask-title"
          className="input"
          value={subtaskTitle}
          onChange={(event) => setSubtaskTitle(event.target.value)}
        />
        <button
          className="btn btn-primary auth-submit"
          type="button"
          disabled={submitting || !subtaskTitle.trim()}
          onClick={() => void onCreateSubtask()}
        >
          Create subtask
        </button>

        <div className="member-list">
          {subtasks.map((subtask) => (
            <article className="member-row" key={subtask.id}>
              <div>
                <strong>{subtask.title}</strong>
                <span>{subtask.key}</span>
              </div>
              <Link
                className="btn btn-secondary"
                to={`/organizations/${organizationId}/projects/${projectId}/tasks/${subtask.id}`}
              >
                Open
              </Link>
            </article>
          ))}
        </div>

        <button
          className="btn btn-danger auth-submit"
          type="button"
          disabled={submitting}
          onClick={() => void onDelete()}
        >
          Delete task
        </button>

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
            to={`/organizations/${organizationId}/projects/${projectId}/tasks`}
          >
            Back to tasks
          </Link>
        </p>
      </section>
    </main>
  )
}
