import { apiClient } from './api.ts'
import type {
  AuthSession,
  EmailVerificationResponse,
  LoginPayload,
  PasswordResetConfirmPayload,
  PasswordResetRequestPayload,
  PasswordResetResponse,
  RegisterPayload,
} from '../types/auth'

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
