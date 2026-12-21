import axios from 'axios'
import { useEffect } from 'react'
import { useQuery } from '@tanstack/react-query'
import { useSearchParams } from 'react-router-dom'

import { verifyEmail } from '../../services/auth'
import { useAuthStore } from '../../stores/authStore'
import { LoadingSkeleton } from '../../components/ui/LoadingSkeleton'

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
  const verificationQuery = useQuery({
    queryKey: ['verify-email', token],
    queryFn: () => verifyEmail(token!),
    enabled: Boolean(token),
    staleTime: Infinity,
    retry: false,
  })
  const status = !token ? 'error' : verificationQuery.isPending ? 'loading' : verificationQuery.error ? 'error' : 'success'
  const message = !token
    ? 'The verification link is missing its token.'
    : verificationQuery.error
      ? getErrorMessage(verificationQuery.error)
      : verificationQuery.data?.message ?? 'Verifying your email...'
  useEffect(() => {
    if (verificationQuery.data) setUser(verificationQuery.data.user)
  }, [setUser, verificationQuery.data])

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
        {verificationQuery.isPending && <LoadingSkeleton lines={2} label="Verifying email address" />}
      </section>
    </main>
  )
}
