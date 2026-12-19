import axios from 'axios'
import { useEffect, useState } from 'react'
import { useSearchParams } from 'react-router-dom'

import { verifyEmail } from '../../services/auth'
import { useAuthStore } from '../../stores/authStore'

function getErrorMessage(error: unknown): string {
  if (!axios.isAxiosError(error)) {
    return 'Unable to verify this email address.'
  }

  const details = error.response?.data?.error?.details
  if (details && typeof details === 'object') {
    const firstValue = Object.values(details)[0]
    if (Array.isArray(firstValue)) {
      return String(firstValue[0])
    }
  }

  return error.response?.data?.error?.message ??
    'Unable to verify this email address.'
}

export function VerifyEmailPage() {
  const [searchParams] = useSearchParams()
  const token = searchParams.get('token')
  const setUser = useAuthStore((state) => state.setUser)
  const [status, setStatus] = useState<
    'loading' | 'success' | 'error'
  >(token ? 'loading' : 'error')
  const [message, setMessage] = useState(
    token
      ? 'Verifying your email...'
      : 'The verification link is missing its token.',
  )

  useEffect(() => {
    let active = true
    if (!token) {
      return
    }

    verifyEmail(token)
      .then((response) => {
        if (!active) {
          return
        }
        setUser(response.user)
        setStatus('success')
        setMessage(response.message)
      })
      .catch((error) => {
        if (!active) {
          return
        }
        setStatus('error')
        setMessage(getErrorMessage(error))
      })

    return () => {
      active = false
    }
  }, [token, setUser])

  return (
    <main className="auth-shell">
      <section className="auth-card glass-panel">
        <p className="auth-kicker">Email verification</p>
        <h1>
          {status === 'success'
            ? 'Email verified'
            : status === 'error'
              ? 'Verification failed'
              : 'Please wait'}
        </h1>
        <p
          className={status === 'error' ? 'auth-error' : 'auth-subtitle'}
          role={status === 'error' ? 'alert' : undefined}
        >
          {message}
        </p>
      </section>
    </main>
  )
}
