import { apiClient } from './api.ts'
import type {
  AuthUser,
  AuthSession,
  EmailVerificationResponse,
  LoginPayload,
  PasswordResetConfirmPayload,
  PasswordResetRequestPayload,
  PasswordResetResponse,
  PasswordChangePayload,
  ProfileUpdatePayload,
  RegisterPayload,
} from '../types/auth'
import type { OrganizationInvitation } from '../types/organization'

export async function ensureCsrfToken(): Promise<void> {
  await apiClient.get('/auth/csrf/')
}

export async function register(
  payload: RegisterPayload,
): Promise<AuthSession> {
  const response = await apiClient.post<AuthSession>(
    '/auth/register/',
    payload,
  )
  return response.data
}

export async function login(payload: LoginPayload): Promise<AuthSession> {
  const response = await apiClient.post<AuthSession>(
    '/auth/login/',
    payload,
  )
  return response.data
}

export async function logout(): Promise<void> {
  await apiClient.post('/auth/logout/', {})
}

export async function verifyEmail(
  token: string,
): Promise<EmailVerificationResponse> {
  await ensureCsrfToken()
  const response = await apiClient.post<EmailVerificationResponse>(
    '/auth/verify-email/',
    { token },
  )
  return response.data
}

export async function requestPasswordReset(
  payload: PasswordResetRequestPayload,
): Promise<PasswordResetResponse> {
  await ensureCsrfToken()
  const response = await apiClient.post<PasswordResetResponse>(
    '/auth/password/reset/',
    payload,
  )
  return response.data
}

export async function confirmPasswordReset(
  payload: PasswordResetConfirmPayload,
): Promise<PasswordResetResponse> {
  await ensureCsrfToken()
  const response = await apiClient.post<PasswordResetResponse>(
    '/auth/password/reset/confirm/',
    payload,
  )
  return response.data
}

export async function acceptInvitation(
  token: string,
): Promise<OrganizationInvitation> {
  await ensureCsrfToken()
  const response = await apiClient.post<OrganizationInvitation>(
    '/invitations/accept/',
    { token },
  )
  return response.data
}

export async function rejectInvitation(
  token: string,
): Promise<OrganizationInvitation> {
  await ensureCsrfToken()
  const response = await apiClient.post<OrganizationInvitation>(
    '/invitations/reject/',
    { token },
  )
  return response.data
}

export async function getCurrentUser(): Promise<AuthUser> {
  const response = await apiClient.get<AuthUser>('/users/me/')
  return response.data
}

export async function updateProfile(
  payload: ProfileUpdatePayload,
): Promise<AuthUser> {
  await ensureCsrfToken()
  const response = await apiClient.patch<AuthUser>(
    '/users/me/',
    payload,
  )
  return response.data
}

export async function uploadProfilePicture(
  file: File,
): Promise<AuthUser> {
  await ensureCsrfToken()
  const formData = new FormData()
  formData.append('profile_picture', file)
  const response = await apiClient.patch<AuthUser>(
    '/users/me/profile-picture/',
    formData,
  )
  return response.data
}

export async function changePassword(
  payload: PasswordChangePayload,
): Promise<PasswordResetResponse> {
  await ensureCsrfToken()
  const response = await apiClient.post<PasswordResetResponse>(
    '/users/me/password/',
    payload,
  )
  return response.data
}

export async function deleteAccount(
  password: string,
): Promise<PasswordResetResponse> {
  await ensureCsrfToken()
  const response = await apiClient.delete<PasswordResetResponse>(
    '/users/me/',
    { data: { password } },
  )
  return response.data
}
