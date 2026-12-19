export interface AuthUser {
  id: string
  email: string
  username: string
  first_name: string
  last_name: string
  email_verified: boolean
  profile_picture_url: string | null
}

export interface AuthSession {
  access: string
  refresh: string
  user: AuthUser
}

export interface RegisterPayload {
  email: string
  username: string
  password: string
  password_confirm: string
}

export interface LoginPayload {
  email: string
  password: string
}

export interface EmailVerificationResponse {
  message: string
  user: AuthUser
}

export interface PasswordResetRequestPayload {
  email: string
}

export interface PasswordResetConfirmPayload {
  token: string
  password: string
  password_confirm: string
}

export interface PasswordResetResponse {
  message: string
}

export interface ProfileUpdatePayload {
  username: string
  first_name: string
  last_name: string
}

export interface PasswordChangePayload {
  current_password: string
  password: string
  password_confirm: string
}
