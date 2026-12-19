import axios from 'axios'
import { useEffect, useState } from 'react'
import { useNavigate, useParams } from 'react-router-dom'

import { listProjects } from '../../services/projects'
import type { Project } from '../../types/project'

function getErrorMessage(error: unknown): string {
  if (!axios.isAxiosError(error)) {
    return 'Unable to load projects.'
  }
  return error.response?.data?.error?.message ??
    'Unable to load projects.'
}

export function ProjectsPage() {
  const navigate = useNavigate()
  const { organizationId } = useParams()
  const [projects, setProjects] = useState<Project[]>([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')

  useEffect(() => {
    let active = true
    if (!organizationId) {
      return
    }

    listProjects(organizationId)
      .then((result) => {
        if (active) {
          setProjects(result)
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
  }, [organizationId])

  return (
    <main className="auth-shell settings-shell">
      <section className="auth-card glass-panel settings-card">
        <p className="auth-kicker">Organization projects</p>
        <h1>Projects</h1>
        <p className="auth-subtitle">
          Plan and track organization work.
        </p>

        {error && <p className="auth-error" role="alert">{error}</p>}

        <button
          className="btn btn-primary auth-submit"
          type="button"
          onClick={() =>
            navigate(`/organizations/${organizationId}/projects/new`)
          }
        >
          Create project
        </button>

        {loading ? (
          <p className="auth-subtitle">Loading projects...</p>
        ) : projects.length === 0 ? (
          <p className="auth-subtitle">
            No projects have been created yet.
          </p>
        ) : (
          <div className="project-grid">
            {projects.map((project) => (
              <article
                className="member-row project-row"
                key={project.id}
              >
                <div>
                  <strong>{project.name}</strong>
                  <span>{project.key}</span>
                  <span>
                    {project.status.replace('_', ' ')} ·{' '}
                    {project.progress_percentage}% complete
                  </span>
                </div>
                <button
                  className="btn btn-secondary"
                  type="button"
                  onClick={() =>
                    navigate(
                      `/organizations/${organizationId}/projects/${project.id}`,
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
            onClick={() => navigate('/')}
          >
            Back to workspace
          </button>
        </p>
      </section>
    </main>
  )
}
