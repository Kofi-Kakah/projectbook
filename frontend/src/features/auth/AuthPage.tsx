import { zodResolver } from '@hookform/resolvers/zod'
import axios from 'axios'
import { useMutation, useQueryClient } from '@tanstack/react-query'
import { useForm } from 'react-hook-form'
import { Link, useNavigate } from 'react-router-dom'
import { z } from 'zod'

import { login, register } from '../../services/auth'
import { useAuthStore } from '../../stores/authStore'

const loginSchema = z.object({
  email: z.email('Enter a valid email address'),
  password: z.string().min(1, 'Password is required'),
})

const registerSchema = z
  .object({
    email: z.email('Enter a valid email address'),
    username: z
      .string()
      .min(1, 'Username is required')
      .max(150, 'Username is too long')
      .regex(
        /^[\w.@+-]+$/,
        'Use only letters, numbers, and @/./+/-/_ characters',
      ),
    password: z
      .string()
      .min(8, 'Password must be at least 8 characters'),
    password_confirm: z.string().min(1, 'Confirm your password'),
  })
  .refine((data) => data.password === data.password_confirm, {
    message: 'Passwords do not match',
    path: ['password_confirm'],
  })

type LoginValues = z.infer<typeof loginSchema>
type RegisterValues = z.infer<typeof registerSchema>

interface AuthFormProps {
  submitting: boolean
  serverError: string
  onSubmit: (values: LoginValues | RegisterValues) => Promise<void>
}

function getErrorMessage(error: unknown): string {
  if (!axios.isAxiosError(error)) {
    return 'An unexpected error occurred.'
  }

  if (!error.response) {
    return 'Could not reach the server. Check that the backend is running and the API URL is correct.'
  }

  const data = error.response.data as {
    error?: { message?: string; details?: unknown }
    detail?: string
    message?: string
  } | undefined
  const details = data?.error?.details
  if (details && typeof details === 'object') {
    for (const [field, value] of Object.entries(details)) {
      if (typeof value === 'string') return value
      if (Array.isArray(value) && value.length > 0) {
        const detail = value.map(String).join(' ')
        return field === 'non_field_errors' ? detail : `${field}: ${detail}`
      }
    }
  }

  return data?.error?.message ?? data?.detail ?? data?.message ??
    `Request failed (${error.response.status}). Please try again.`
}

function LoginForm({ submitting, serverError, onSubmit }: AuthFormProps) {
  const {
    register,
    handleSubmit,
    formState: { errors },
  } = useForm<LoginValues>({
    resolver: zodResolver(loginSchema),
    defaultValues: {
      email: '',
      password: '',
    },
  })

  return (
    <form onSubmit={handleSubmit(onSubmit)} noValidate>
      <label className="label" htmlFor="email">
        Email
      </label>
      <input
        id="email"
        className="input"
        type="email"
        autoComplete="email"
        {...register('email')}
      />
      {errors.email && (
        <p className="form-error">{errors.email.message}</p>
      )}

      <label className="label" htmlFor="password">
        Password
      </label>
      <input
        id="password"
        className="input"
        type="password"
        autoComplete="current-password"
        {...register('password')}
      />
      {errors.password && (
        <p className="form-error">{errors.password.message}</p>
      )}

      <Link className="auth-link auth-inline-link" to="/forgot-password">
        Forgot your password?
      </Link>

      {serverError && (
        <p className="auth-error" role="alert">
          {serverError}
        </p>
      )}

      <button
        className="btn btn-primary auth-submit"
        type="submit"
        disabled={submitting}
      >
        {submitting ? 'Please wait...' : 'Sign in'}
      </button>
    </form>
  )
}

function RegisterForm({ submitting, serverError, onSubmit }: AuthFormProps) {
  const {
    register,
    handleSubmit,
    formState: { errors },
  } = useForm<RegisterValues>({
    resolver: zodResolver(registerSchema),
    defaultValues: {
      email: '',
      username: '',
      password: '',
      password_confirm: '',
    },
  })

  return (
    <form onSubmit={handleSubmit(onSubmit)} noValidate>
      <label className="label" htmlFor="email">
        Email
      </label>
      <input
        id="email"
        className="input"
        type="email"
        autoComplete="email"
        {...register('email')}
      />
      {errors.email && (
        <p className="form-error">{errors.email.message}</p>
      )}

      <label className="label" htmlFor="username">
        Username
      </label>
      <input
        id="username"
        className="input"
        autoComplete="username"
        {...register('username')}
      />
      {errors.username && (
        <p className="form-error">{errors.username.message}</p>
      )}

      <label className="label" htmlFor="password">
        Password
      </label>
      <input
        id="password"
        className="input"
        type="password"
        autoComplete="new-password"
        {...register('password')}
      />
      {errors.password && (
        <p className="form-error">{errors.password.message}</p>
      )}

      <label className="label" htmlFor="password_confirm">
        Confirm password
      </label>
      <input
        id="password_confirm"
        className="input"
        type="password"
        autoComplete="new-password"
        {...register('password_confirm')}
      />
      {errors.password_confirm && (
        <p className="form-error">
          {errors.password_confirm.message}
        </p>
      )}

      {serverError && (
        <p className="auth-error" role="alert">
          {serverError}
        </p>
      )}

      <button
        className="btn btn-primary auth-submit"
        type="submit"
        disabled={submitting}
      >
        {submitting ? 'Please wait...' : 'Create account'}
      </button>
    </form>
  )
}

export function AuthPage({ mode }: { mode: 'login' | 'register' }) {
  const navigate = useNavigate()
  const queryClient = useQueryClient()
  const setSession = useAuthStore((state) => state.setSession)
  const isRegister = mode === 'register'
  const authMutation = useMutation({
    mutationFn: (values: LoginValues | RegisterValues) =>
      isRegister
        ? register(values as RegisterValues)
        : login(values as LoginValues),
    onSuccess: (session) => {
      queryClient.clear()
      setSession(session.access, session.user)
      queryClient.setQueryData(['current-user'], session.user)
      navigate('/', { replace: true })
    },
  })
  const serverError = authMutation.error
    ? getErrorMessage(authMutation.error)
    : ''

  async function onSubmit(values: LoginValues | RegisterValues) {
    authMutation.reset()
    await authMutation.mutateAsync(values).catch(() => undefined)
  }

  return (
    <main className="auth-shell">
      <section className="auth-card glass-panel" aria-labelledby="auth-title">
        <div className="auth-brand">
          <span className="auth-brand-mark">P</span>
          <span>Projectbook</span>
        </div>

        <h1 id="auth-title">
          {isRegister ? 'Create your account' : 'Welcome back'}
        </h1>
        <p className="auth-subtitle">
          {isRegister
            ? 'Start organizing work across your teams.'
            : 'Sign in to continue to your workspace.'}
        </p>

        {isRegister ? (
          <RegisterForm
            submitting={authMutation.isPending}
            serverError={serverError}
            onSubmit={onSubmit}
          />
        ) : (
          <LoginForm
            submitting={authMutation.isPending}
            serverError={serverError}
            onSubmit={onSubmit}
          />
        )}

        <p className="auth-switch">
          {isRegister ? 'Already have an account?' : 'New to Projectbook?'}{' '}
          <Link
            className="auth-link"
            to={isRegister ? '/login' : '/register'}
          >
            {isRegister ? 'Sign in' : 'Create an account'}
          </Link>
        </p>
      </section>
    </main>
  )
}
