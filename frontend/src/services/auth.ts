import { apiClient } from './api.ts'
import type {
  AuthSession,
  LoginPayload,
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
