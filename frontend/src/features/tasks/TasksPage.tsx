import axios from 'axios'
import { useEffect, useState } from 'react'
import { useNavigate, useParams } from 'react-router-dom'

import { listTasks } from '../../services/tasks'
import type { Task } from '../../types/project'

function getErrorMessage(error: unknown): string {
  if (!axios.isAxiosError(error)) {
    return 'Unable to load tasks.'
  }
  return error.response?.data?.error?.message ?? 'Unable to load tasks.'
}

export function TasksPage() {
  const navigate = useNavigate()
  const { organizationId, projectId } = useParams()
  const [tasks, setTasks] = useState<Task[]>([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')
  const [status, setStatus] = useState('')
  const [priority, setPriority] = useState('')
  const [search, setSearch] = useState('')

  async function loadTasks() {
    if (!projectId) {
      return
    }
    setLoading(true)
    try {
      setTasks(await listTasks(projectId, {
        status: status || undefined,
        priority: priority || undefined,
        search: search || undefined,
        ordering: '-created_at',
      }))
      setError('')
    } catch (loadError) {
      setError(getErrorMessage(loadError))
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => {
    let active = true
    if (!projectId) {
      return
    }
    listTasks(projectId)
      .then((result) => {
        if (active) {
          setTasks(result)
          setLoading(false)
        }
      })
      .catch((loadError) => {
        if (active) {
          setError(getErrorMessage(loadError))
          setLoading(false)
        }
      })
    return () => {
      active = false
    }
  }, [projectId])

  return (
    <main className="auth-shell settings-shell">
      <section className="auth-card glass-panel settings-card">
        <p className="auth-kicker">Project tasks</p>
        <h1>Tasks</h1>
        <p className="auth-subtitle">
          Search, filter, and manage project tasks.
        </p>

        {error && <p className="auth-error" role="alert">{error}</p>}

        <div className="task-filter-grid">
          <input
            className="input"
            placeholder="Search tasks"
            value={search}
            onChange={(event) => setSearch(event.target.value)}
          />
          <select
            className="input"
            value={status}
            onChange={(event) => setStatus(event.target.value)}
          >
            <option value="">All statuses</option>
            <option value="todo">To Do</option>
            <option value="in_progress">In Progress</option>
            <option value="in_review">In Review</option>
            <option value="completed">Completed</option>
          </select>
          <select
            className="input"
            value={priority}
            onChange={(event) => setPriority(event.target.value)}
          >
            <option value="">All priorities</option>
            <option value="low">Low</option>
            <option value="medium">Medium</option>
            <option value="high">High</option>
            <option value="urgent">Urgent</option>
          </select>
          <button
            className="btn btn-secondary"
            type="button"
            onClick={() => void loadTasks()}
          >
            Apply filters
          </button>
        </div>

        <button
          className="btn btn-primary auth-submit"
          type="button"
          onClick={() =>
            navigate(
              `/organizations/${organizationId}/projects/${projectId}/tasks/new`,
            )
          }
        >
          Create task
        </button>

        {loading ? (
          <p className="auth-subtitle">Loading tasks...</p>
        ) : tasks.length === 0 ? (
          <p className="auth-subtitle">No tasks match this view.</p>
        ) : (
          <div className="project-grid">
            {tasks.map((task) => (
              <article className="member-row" key={task.id}>
                <div>
                  <strong>{task.title}</strong>
                  <span>{task.key}</span>
                  <span>
                    {task.status.replace('_', ' ')} · {task.priority}
                  </span>
                </div>
                <button
                  className="btn btn-secondary"
                  type="button"
                  onClick={() =>
                    navigate(
                      `/organizations/${organizationId}/projects/${projectId}/tasks/${task.id}`,
                    )
                  }
                >
                  Open
                </button>
              </article>
            ))}
          </div>
        )}

        <p className="auth-switch">
          <button
            type="button"
            className="auth-link"
            onClick={() =>
              navigate(
                `/organizations/${organizationId}/projects/${projectId}`,
              )
            }
          >
            Back to project
          </button>
        </p>
      </section>
    </main>
  )
}
