import axios from 'axios'
import { useEffect, useState } from 'react'
import { useNavigate, useParams } from 'react-router-dom'

import {
  deleteTask,
  getTask,
  listTaskActivities,
  updateTask,
} from '../../services/tasks'
import type {
  Task,
  TaskActivity,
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
  const [error, setError] = useState('')
  const [success, setSuccess] = useState('')
  const [submitting, setSubmitting] = useState(false)

  useEffect(() => {
    let active = true
    if (!taskId) {
      return
    }
    Promise.all([
      getTask(taskId),
      listTaskActivities(taskId),
    ])
      .then(([taskResult, activitiesResult]) => {
        if (active) {
          setTask(taskResult)
          setActivities(activitiesResult)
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
  }, [taskId])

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
