import { zodResolver } from '@hookform/resolvers/zod'
import axios from 'axios'
import { useState } from 'react'
import { useForm } from 'react-hook-form'
import { useNavigate } from 'react-router-dom'
import { z } from 'zod'

import { ensureCsrfToken, login, register } from '../../services/auth'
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

  const details = error.response?.data?.error?.details
  if (typeof details === 'string') {
    return details
  }
  if (details && typeof details === 'object') {
    const firstValue = Object.values(details)[0]
    if (Array.isArray(firstValue)) {
      return String(firstValue[0])
    }
    if (typeof firstValue === 'string') {
      return firstValue
    }
  }

  return error.response?.data?.error?.message ?? 'Unable to authenticate.'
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

      <button
        type="button"
        className="auth-link auth-inline-link"
        onClick={() => window.location.assign('/forgot-password')}
      >
        Forgot your password?
      </button>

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
  const setSession = useAuthStore((state) => state.setSession)
  const [serverError, setServerError] = useState('')
  const [submitting, setSubmitting] = useState(false)
  const isRegister = mode === 'register'

  async function onSubmit(values: LoginValues | RegisterValues) {
    setServerError('')
    setSubmitting(true)

    try {
      await ensureCsrfToken()
      const session = isRegister
        ? await register(values as RegisterValues)
        : await login(values as LoginValues)

      setSession(session.access, session.user)
      navigate('/', { replace: true })
    } catch (error) {
      setServerError(getErrorMessage(error))
    } finally {
      setSubmitting(false)
    }
  }

  return (
    <main className="auth-shell">
      <section className="auth-card glass-panel" aria-labelledby="auth-title">
        <div className="auth-brand">
          <span className="auth-brand-mark">P</span>
          <span>ProjectFlow</span>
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
            submitting={submitting}
            serverError={serverError}
            onSubmit={onSubmit}
          />
        ) : (
          <LoginForm
            submitting={submitting}
            serverError={serverError}
            onSubmit={onSubmit}
          />
        )}

        <p className="auth-switch">
          {isRegister ? 'Already have an account?' : 'New to ProjectFlow?'}{' '}
          <button
            type="button"
            className="auth-link"
            onClick={() =>
              navigate(isRegister ? '/login' : '/register')
            }
          >
            {isRegister ? 'Sign in' : 'Create an account'}
          </button>
        </p>
      </section>
    </main>
  )
}
