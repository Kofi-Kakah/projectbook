import { zodResolver } from '@hookform/resolvers/zod'
import axios from 'axios'
import { useState } from 'react'
import { useForm } from 'react-hook-form'
import { useNavigate, useSearchParams } from 'react-router-dom'
import { z } from 'zod'

import {
  confirmPasswordReset,
  requestPasswordReset,
} from '../../services/auth'

const requestSchema = z.object({
  email: z.email('Enter a valid email address'),
})

const confirmSchema = z
  .object({
    password: z
      .string()
      .min(8, 'Password must be at least 8 characters'),
    password_confirm: z.string().min(1, 'Confirm your password'),
  })
  .refine((data) => data.password === data.password_confirm, {
    message: 'Passwords do not match',
    path: ['password_confirm'],
  })

type RequestValues = z.infer<typeof requestSchema>
type ConfirmValues = z.infer<typeof confirmSchema>

function getErrorMessage(error: unknown): string {
  if (!axios.isAxiosError(error)) {
    return 'Unable to reset your password.'
  }

  const details = error.response?.data?.error?.details
  if (details && typeof details === 'object') {
    const firstValue = Object.values(details)[0]
    if (Array.isArray(firstValue)) {
      return String(firstValue[0])
    }
    if (typeof firstValue === 'string') {
      return firstValue
    }
  }

  return error.response?.data?.error?.message ??
    'Unable to reset your password.'
}

export function PasswordResetPage() {
  const navigate = useNavigate()
  const [searchParams] = useSearchParams()
  const token = searchParams.get('token')
  const [serverError, setServerError] = useState('')
  const [successMessage, setSuccessMessage] = useState('')
  const [submitting, setSubmitting] = useState(false)

  const requestForm = useForm<RequestValues>({
    resolver: zodResolver(requestSchema),
    defaultValues: { email: '' },
  })
  const confirmForm = useForm<ConfirmValues>({
    resolver: zodResolver(confirmSchema),
    defaultValues: {
      password: '',
      password_confirm: '',
    },
  })

  async function onRequest(values: RequestValues) {
    setServerError('')
    setSubmitting(true)
    try {
      const response = await requestPasswordReset(values)
      setSuccessMessage(response.message)
    } catch (error) {
      setServerError(getErrorMessage(error))
    } finally {
      setSubmitting(false)
    }
  }

  async function onConfirm(values: ConfirmValues) {
    if (!token) {
      setServerError('The reset link is missing its token.')
      return
    }

    setServerError('')
    setSubmitting(true)
    try {
      const response = await confirmPasswordReset({
        token,
        ...values,
      })
      setSuccessMessage(response.message)
    } catch (error) {
      setServerError(getErrorMessage(error))
    } finally {
      setSubmitting(false)
    }
  }

  return (
    <main className="auth-shell">
      <section className="auth-card glass-panel">
        <div className="auth-brand">
          <span className="auth-brand-mark">P</span>
          <span>ProjectFlow</span>
        </div>
        <h1>{token ? 'Choose a new password' : 'Reset your password'}</h1>
        <p className="auth-subtitle">
          {token
            ? 'Enter a new password for your account.'
            : 'Enter your email address to request a reset link.'}
        </p>

        {successMessage ? (
          <p className="auth-success" role="status">
            {successMessage}
          </p>
        ) : token ? (
          <form
            onSubmit={confirmForm.handleSubmit(onConfirm)}
            noValidate
          >
            <label className="label" htmlFor="password">
              New password
            </label>
            <input
              id="password"
              className="input"
              type="password"
              autoComplete="new-password"
              {...confirmForm.register('password')}
            />
            {confirmForm.formState.errors.password && (
              <p className="form-error">
                {confirmForm.formState.errors.password.message}
              </p>
            )}

            <label className="label" htmlFor="password_confirm">
              Confirm new password
            </label>
            <input
              id="password_confirm"
              className="input"
              type="password"
              autoComplete="new-password"
              {...confirmForm.register('password_confirm')}
            />
            {confirmForm.formState.errors.password_confirm && (
              <p className="form-error">
                {
                  confirmForm.formState.errors.password_confirm
                    .message
                }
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
              {submitting ? 'Please wait...' : 'Reset password'}
            </button>
          </form>
        ) : (
          <form
            onSubmit={requestForm.handleSubmit(onRequest)}
            noValidate
          >
            <label className="label" htmlFor="email">
              Email
            </label>
            <input
              id="email"
              className="input"
              type="email"
              autoComplete="email"
              {...requestForm.register('email')}
            />
            {requestForm.formState.errors.email && (
              <p className="form-error">
                {requestForm.formState.errors.email.message}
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
              {submitting ? 'Please wait...' : 'Send reset link'}
            </button>
          </form>
        )}

        <p className="auth-switch">
          <button
            type="button"
            className="auth-link"
            onClick={() => navigate('/login')}
          >
            Back to sign in
          </button>
        </p>
      </section>
    </main>
  )
}
