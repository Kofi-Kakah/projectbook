import axios from 'axios'
import { useQuery } from '@tanstack/react-query'
import { Link, useParams } from 'react-router-dom'

import { listProjects } from '../../services/projects'
import { LoadingSkeleton } from '../../components/ui/LoadingSkeleton'

function getErrorMessage(error: unknown): string {
  if (!axios.isAxiosError(error)) {
    return 'Unable to load projects.'
  }
  return error.response?.data?.error?.message ??
    'Unable to load projects.'
}

export function ProjectsPage() {
  const { organizationId } = useParams()
  const projectsQuery = useQuery({
    queryKey: ['projects', organizationId],
    queryFn: () => listProjects(organizationId!),
    enabled: Boolean(organizationId),
    staleTime: 30_000,
  })
  const projects = projectsQuery.data ?? []
  const error = projectsQuery.error ? getErrorMessage(projectsQuery.error) : ''

  return (
    <main className="auth-shell settings-shell">
      <section className="auth-card glass-panel settings-card">
        <p className="auth-kicker">Organization projects</p>
        <h1>Projects</h1>
        <p className="auth-subtitle">
          Plan and track organization work.
        </p>

        {error && <p className="auth-error" role="alert">{error}</p>}

        <Link
          className="btn btn-primary auth-submit"
          to={`/organizations/${organizationId}/projects/new`}
        >
          Create project
        </Link>

        {projectsQuery.isPending ? (
          <LoadingSkeleton variant="list" count={4} label="Loading projects" />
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
                <Link
                  className="btn btn-secondary"
                  to={`/organizations/${organizationId}/projects/${project.id}`}
                >
                  Open
                </Link>
              </article>
            ))}
          </div>
        )}

        <p className="auth-switch">
          <Link className="auth-link" to="/">
            Back to workspace
          </Link>
        </p>
      </section>
    </main>
  )
}
