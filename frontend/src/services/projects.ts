import { apiClient } from './api.ts'
import { ensureCsrfToken } from './auth'
import type {
  Project,
  ProjectActivity,
  ProjectCreatePayload,
  ProjectMember,
  ProjectMemberRole,
  ProjectUpdatePayload,
} from '../types/project'

// The sidebar and projects page request the same organization list on mount.
// Share pending requests, including React StrictMode's development remount.
const projectListRequests = new Map<string, Promise<Project[]>>()

export async function listProjects(
  organizationId: string,
): Promise<Project[]> {
  const pending = projectListRequests.get(organizationId)
  if (pending) return pending

  const request = apiClient.get<{ results: Project[] }>('/projects/', {
    params: { organization_id: organizationId },
  }).then((response) => response.data.results)
  projectListRequests.set(organizationId, request)
  try {
    return await request
  } finally {
    if (projectListRequests.get(organizationId) === request) {
      projectListRequests.delete(organizationId)
    }
  }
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

export async function listProjectMembers(
  projectId: string,
): Promise<ProjectMember[]> {
  const response = await apiClient.get<{
    results: ProjectMember[]
  }>(`/projects/${projectId}/members/`)
  return response.data.results
}

export async function addProjectMember(
  projectId: string,
  email: string,
  role: ProjectMemberRole,
): Promise<ProjectMember> {
  await ensureCsrfToken()
  const response = await apiClient.post<ProjectMember>(
    `/projects/${projectId}/members/`,
    { email, role },
  )
  return response.data
}

export async function updateProjectMemberRole(
  projectId: string,
  userId: string,
  role: ProjectMemberRole,
): Promise<ProjectMember> {
  await ensureCsrfToken()
  const response = await apiClient.patch<ProjectMember>(
    `/projects/${projectId}/members/${userId}/`,
    { role },
  )
  return response.data
}

export async function removeProjectMember(
  projectId: string,
  userId: string,
): Promise<void> {
  await ensureCsrfToken()
  await apiClient.delete(
    `/projects/${projectId}/members/${userId}/`,
  )
}
