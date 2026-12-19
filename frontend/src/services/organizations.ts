import { apiClient } from './api.ts'
import { ensureCsrfToken } from './auth'
import type {
  Organization,
  OrganizationCreatePayload,
  OrganizationMember,
  OrganizationRole,
} from '../types/organization'

export async function createOrganization(
  payload: OrganizationCreatePayload,
): Promise<Organization> {
  await ensureCsrfToken()
  const response = await apiClient.post<Organization>(
    '/organizations/',
    payload,
  )
  return response.data
}

export async function listOrganizationMembers(
  organizationId: string,
): Promise<OrganizationMember[]> {
  const response = await apiClient.get<{
    results: OrganizationMember[]
  }>(`/organizations/${organizationId}/members/`)
  return response.data.results
}

export async function addOrganizationMember(
  organizationId: string,
  email: string,
  role: OrganizationRole,
): Promise<OrganizationMember> {
  await ensureCsrfToken()
  const response = await apiClient.post<OrganizationMember>(
    `/organizations/${organizationId}/members/`,
    { email, role },
  )
  return response.data
}

export async function updateOrganizationMemberRole(
  organizationId: string,
  userId: string,
  role: OrganizationRole,
): Promise<OrganizationMember> {
  await ensureCsrfToken()
  const response = await apiClient.patch<OrganizationMember>(
    `/organizations/${organizationId}/members/${userId}/`,
    { role },
  )
  return response.data
}

export async function removeOrganizationMember(
  organizationId: string,
  userId: string,
): Promise<void> {
  await ensureCsrfToken()
  await apiClient.delete(
    `/organizations/${organizationId}/members/${userId}/`,
  )
}

export async function transferOrganizationOwnership(
  organizationId: string,
  userId: string,
): Promise<OrganizationMember> {
  await ensureCsrfToken()
  const response = await apiClient.post<OrganizationMember>(
    `/organizations/${organizationId}/transfer-ownership/`,
    { user_id: userId },
  )
  return response.data
}
