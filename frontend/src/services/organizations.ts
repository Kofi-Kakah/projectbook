import { apiClient } from './api.ts'
import { ensureCsrfToken } from './auth'
import type {
  Organization,
  OrganizationCreatePayload,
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
