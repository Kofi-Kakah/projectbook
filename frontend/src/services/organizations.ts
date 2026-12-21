import { apiClient } from './api.ts'
import { ensureCsrfToken } from './auth'
import type {
  Organization,
  OrganizationCreatePayload,
  OrganizationSettingsPayload,
  OrganizationMember,
  OrganizationInvitation,
  OrganizationRole,
  OrganizationAdminOverview,
  OrganizationAuditEntry,
} from '../types/organization'

export async function getOrganizationAdminOverview(
  organizationId: string,
): Promise<OrganizationAdminOverview> {
  const response = await apiClient.get<OrganizationAdminOverview>(
    `/organizations/${organizationId}/admin/overview/`,
  )
  return response.data
}

export async function listOrganizationAuditLogs(
  organizationId: string,
  page = 1,
): Promise<{
  count: number
  next: string | null
  previous: string | null
  results: OrganizationAuditEntry[]
}> {
  const response = await apiClient.get<{
    count: number
    next: string | null
    previous: string | null
    results: OrganizationAuditEntry[]
  }>(
    `/organizations/${organizationId}/audit-logs/`,
    { params: { page, page_size: 20 } },
  )
  return response.data
}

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

export async function listOrganizations(): Promise<Organization[]> {
  const response = await apiClient.get<{
    results: Organization[]
  }>('/organizations/')
  return response.data.results
}

export async function getOrganization(
  organizationId: string,
): Promise<Organization> {
  const response = await apiClient.get<Organization>(
    `/organizations/${organizationId}/`,
  )
  return response.data
}

export async function updateOrganization(
  organizationId: string,
  payload: OrganizationSettingsPayload,
): Promise<Organization> {
  await ensureCsrfToken()
  const response = await apiClient.patch<Organization>(
    `/organizations/${organizationId}/`,
    payload,
  )
  return response.data
}

export async function uploadOrganizationLogo(
  organizationId: string,
  file: File,
): Promise<Organization> {
  await ensureCsrfToken()
  const formData = new FormData()
  formData.append('logo', file)
  const response = await apiClient.patch<Organization>(
    `/organizations/${organizationId}/logo/`,
    formData,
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

export async function listOrganizationInvitations(
  organizationId: string,
): Promise<OrganizationInvitation[]> {
  const response = await apiClient.get<{
    results: OrganizationInvitation[]
  }>(`/organizations/${organizationId}/invitations/`)
  return response.data.results
}

export async function createOrganizationInvitation(
  organizationId: string,
  email: string,
  role: OrganizationRole,
): Promise<OrganizationInvitation> {
  await ensureCsrfToken()
  const response = await apiClient.post<OrganizationInvitation>(
    `/organizations/${organizationId}/invitations/`,
    { email, role },
  )
  return response.data
}

export async function revokeOrganizationInvitation(
  organizationId: string,
  invitationId: string,
): Promise<OrganizationInvitation> {
  await ensureCsrfToken()
  const response = await apiClient.post<OrganizationInvitation>(
    `/organizations/${organizationId}/invitations/${invitationId}/revoke/`,
  )
  return response.data
}
