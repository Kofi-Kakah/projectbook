import axios from 'axios'
import { useEffect, useState } from 'react'
import { useNavigate, useParams } from 'react-router-dom'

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
import type { ProjectMember } from '../../types/project'
import type {
  Task,
  TaskActivity,
  TaskAssignee,
  TaskDependency,
  TaskPriority,
  TaskStatus,
} from '../../types/project'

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
  const { organizationId, projectId, taskId } = useParams()
  const [task, setTask] = useState<Task | null>(null)
  const [activities, setActivities] = useState<TaskActivity[]>([])
  const [assignees, setAssignees] = useState<TaskAssignee[]>([])
  const [projectMembers, setProjectMembers] = useState<
    ProjectMember[]
  >([])
  const [dependencies, setDependencies] = useState<
    TaskDependency[]
  >([])
  const [subtasks, setSubtasks] = useState<Task[]>([])
  const [availableTasks, setAvailableTasks] = useState<Task[]>([])
  const [dependencyId, setDependencyId] = useState('')
  const [subtaskTitle, setSubtaskTitle] = useState('')
  const [selectedAssignee, setSelectedAssignee] = useState('')
  const [error, setError] = useState('')
  const [success, setSuccess] = useState('')
  const [submitting, setSubmitting] = useState(false)

  useEffect(() => {
    let active = true
    if (!taskId || !projectId) {
      return
    }
    Promise.all([
      getTask(taskId),
      listTaskActivities(taskId),
      listTaskAssignees(taskId),
      listProjectMembers(projectId),
      listTaskDependencies(taskId),
      listTaskSubtasks(taskId),
      listTasks(projectId),
    ])
      .then(([
        taskResult,
        activitiesResult,
        assigneesResult,
        projectMembersResult,
        dependenciesResult,
        subtasksResult,
        availableTasksResult,
      ]) => {
        if (active) {
          setTask(taskResult)
          setActivities(activitiesResult)
          setAssignees(assigneesResult)
          setProjectMembers(projectMembersResult)
          setDependencies(dependenciesResult)
          setSubtasks(subtasksResult)
          setAvailableTasks(availableTasksResult)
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
  }, [projectId, taskId])

  async function onAddDependency() {
    if (!taskId || !dependencyId) {
      return
    }
    setSubmitting(true)
    setError('')
    setSuccess('')
    try {
      await addTaskDependency(taskId, dependencyId)
      setDependencyId('')
      setSuccess('Task dependency added.')
      setDependencies(await listTaskDependencies(taskId))
      setActivities(await listTaskActivities(taskId))
    } catch (dependencyError) {
      setError(getErrorMessage(dependencyError))
    } finally {
      setSubmitting(false)
    }
  }

  async function onRemoveDependency(dependency: TaskDependency) {
    if (!taskId) {
      return
    }
    setSubmitting(true)
    setError('')
    setSuccess('')
    try {
      await removeTaskDependency(taskId, dependency.depends_on)
      setSuccess('Task dependency removed.')
      setDependencies(await listTaskDependencies(taskId))
      setActivities(await listTaskActivities(taskId))
    } catch (dependencyError) {
      setError(getErrorMessage(dependencyError))
    } finally {
      setSubmitting(false)
    }
  }

  async function onCreateSubtask() {
    if (!taskId || !subtaskTitle.trim()) {
      return
    }
    setSubmitting(true)
    setError('')
    setSuccess('')
    try {
      await createTaskSubtask(taskId, {
        title: subtaskTitle,
        description: '',
        priority: 'medium',
      })
      setSubtaskTitle('')
      setSuccess('Subtask created.')
      setSubtasks(await listTaskSubtasks(taskId))
      setActivities(await listTaskActivities(taskId))
    } catch (subtaskError) {
      setError(getErrorMessage(subtaskError))
    } finally {
      setSubmitting(false)
    }
  }

  async function reloadAssignees() {
    if (!taskId) {
      return
    }
    setAssignees(await listTaskAssignees(taskId))
  }

  async function onAddAssignee() {
    if (!taskId || !selectedAssignee) {
      return
    }
    setSubmitting(true)
    setError('')
    setSuccess('')
    try {
      await addTaskAssignee(taskId, selectedAssignee)
      setSelectedAssignee('')
      setSuccess('Task assignee added.')
      await reloadAssignees()
      setActivities(await listTaskActivities(taskId))
    } catch (assignError) {
      setError(getErrorMessage(assignError))
    } finally {
      setSubmitting(false)
    }
  }

  async function onRemoveAssignee(assignee: TaskAssignee) {
    if (
      !taskId ||
      !window.confirm(`Remove ${assignee.username} from this task?`)
    ) {
      return
    }
    setSubmitting(true)
    setError('')
    setSuccess('')
    try {
      await removeTaskAssignee(taskId, assignee.user)
      setSuccess(`${assignee.username} removed from task.`)
      await reloadAssignees()
      setActivities(await listTaskActivities(taskId))
    } catch (removeError) {
      setError(getErrorMessage(removeError))
    } finally {
      setSubmitting(false)
    }
  }

  async function saveChanges(changes: {
    status?: TaskStatus
    priority?: TaskPriority
  }) {
    if (!taskId) {
      return
    }
    setSubmitting(true)
    setError('')
    setSuccess('')
    try {
      setTask(await updateTask(taskId, changes))
      setActivities(await listTaskActivities(taskId))
      setSuccess('Task updated.')
    } catch (updateError) {
      setError(getErrorMessage(updateError))
    } finally {
      setSubmitting(false)
    }
  }

  async function onDelete() {
    if (!taskId || !window.confirm('Delete this task?')) {
      return
    }
    setSubmitting(true)
    setError('')
    try {
      await deleteTask(taskId)
      navigate(
        `/organizations/${organizationId}/projects/${projectId}/tasks`,
      )
    } catch (deleteError) {
      setError(getErrorMessage(deleteError))
    } finally {
      setSubmitting(false)
    }
  }

  if (!task) {
    return (
      <main className="auth-shell">
        <section className="auth-card glass-panel">
          <p className="auth-subtitle">
            {error || 'Loading task...'}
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
        <select
          id="task-status"
          className="input"
          value={task.status}
          disabled={submitting}
          onChange={(event) =>
            void saveChanges({
              status: event.target.value as TaskStatus,
            })
          }
        >
          <option value="todo">To Do</option>
          <option value="in_progress">In Progress</option>
          <option value="in_review">In Review</option>
          <option value="completed">Completed</option>
        </select>

        <label className="label" htmlFor="task-priority">Priority</label>
        <select
          id="task-priority"
          className="input"
          value={task.priority}
          disabled={submitting}
          onChange={(event) =>
            void saveChanges({
              priority: event.target.value as TaskPriority,
            })
          }
        >
          <option value="low">Low</option>
          <option value="medium">Medium</option>
          <option value="high">High</option>
          <option value="urgent">Urgent</option>
        </select>

        <p className="auth-subtitle">
          Labels: {task.labels.join(', ') || 'None'}
        </p>

        <h2>Assignees</h2>
        <label className="label" htmlFor="task-assignee">
          Project member
        </label>
        <select
          id="task-assignee"
          className="input"
          value={selectedAssignee}
          disabled={submitting}
          onChange={(event) => setSelectedAssignee(event.target.value)}
        >
          <option value="">Choose a project member</option>
          {projectMembers
            .filter(
              (member) =>
                !assignees.some(
                  (assignee) => assignee.user === member.user,
                ),
            )
            .map((member) => (
              <option key={member.id} value={member.user}>
                {member.username} ({member.role})
              </option>
            ))}
        </select>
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
        <select
          id="task-dependency"
          className="input"
          value={dependencyId}
          disabled={submitting}
          onChange={(event) => setDependencyId(event.target.value)}
        >
          <option value="">Choose a task</option>
          {availableTasks
            .filter(
              (availableTask) =>
                availableTask.id !== task.id &&
                !dependencies.some(
                  (dependency) =>
                    dependency.depends_on === availableTask.id,
                ),
            )
            .map((availableTask) => (
              <option key={availableTask.id} value={availableTask.id}>
                {availableTask.key} - {availableTask.title}
              </option>
            ))}
        </select>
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
              <button
                className="btn btn-secondary"
                type="button"
                onClick={() =>
                  navigate(
                    `/organizations/${organizationId}/projects/${projectId}/tasks/${subtask.id}`,
                  )
                }
              >
                Open
              </button>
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
          <button
            type="button"
            className="auth-link"
            onClick={() =>
              navigate(
                `/organizations/${organizationId}/projects/${projectId}/tasks`,
              )
            }
          >
            Back to tasks
          </button>
        </p>
      </section>
    </main>
  )
}
