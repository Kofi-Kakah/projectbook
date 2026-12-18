export interface AuthUser {
  id: string
  email: string
  username: string
  first_name: string
  last_name: string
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
