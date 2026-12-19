import { apiClient } from './api.ts'
import { ensureCsrfToken } from './auth'
import type {
  Project,
  ProjectActivity,
  ProjectCreatePayload,
  ProjectUpdatePayload,
} from '../types/project'

export async function listProjects(
  organizationId: string,
): Promise<Project[]> {
  const response = await apiClient.get<{
    results: Project[]
  }>('/projects/', {
    params: { organization_id: organizationId },
  })
  return response.data.results
}

export async function createProject(
  payload: ProjectCreatePayload,
): Promise<Project> {
  await ensureCsrfToken()
  const response = await apiClient.post<Project>(
    '/projects/',
    payload,
  )
  return response.data
}

export async function getProject(projectId: string): Promise<Project> {
  const response = await apiClient.get<Project>(
    `/projects/${projectId}/`,
  )
  return response.data
}

export async function updateProject(
  projectId: string,
  payload: ProjectUpdatePayload,
): Promise<Project> {
  await ensureCsrfToken()
  const response = await apiClient.patch<Project>(
    `/projects/${projectId}/`,
    payload,
  )
  return response.data
}

export async function archiveProject(
  projectId: string,
): Promise<Project> {
  await ensureCsrfToken()
  const response = await apiClient.post<Project>(
    `/projects/${projectId}/archive/`,
  )
  return response.data
}

export async function restoreProject(
  projectId: string,
): Promise<Project> {
  await ensureCsrfToken()
  const response = await apiClient.post<Project>(
    `/projects/${projectId}/restore/`,
  )
  return response.data
}

export async function deleteProject(projectId: string): Promise<void> {
  await ensureCsrfToken()
  await apiClient.delete(`/projects/${projectId}/`)
}

export async function listProjectActivities(
  projectId: string,
): Promise<ProjectActivity[]> {
  const response = await apiClient.get<{
    results: ProjectActivity[]
  }>(`/projects/${projectId}/activities/`)
  return response.data.results
}
