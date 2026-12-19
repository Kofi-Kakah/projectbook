import axios from 'axios'
import { useEffect, useState } from 'react'
import { useNavigate, useSearchParams } from 'react-router-dom'

import {
  acceptInvitation,
  rejectInvitation,
} from '../../services/auth'

function getErrorMessage(error: unknown): string {
  if (!axios.isAxiosError(error)) {
    return 'Unable to process this invitation.'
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
    'Unable to process this invitation.'
}

export function InvitationPage({ action }: {
  action: 'accept' | 'reject'
}) {
  const navigate = useNavigate()
  const [searchParams] = useSearchParams()
  const token = searchParams.get('token')
  const [status, setStatus] = useState<
    'ready' | 'loading' | 'success' | 'error'
  >(token ? 'ready' : 'error')
  const [message, setMessage] = useState(
    token
      ? 'Review this organization invitation.'
      : 'The invitation link is missing its token.',
  )

  useEffect(() => {
    if (status !== 'loading') {
      return
    }
    let active = true
    const operation = action === 'accept'
      ? acceptInvitation
      : rejectInvitation

    if (!token) {
      return
    }

    operation(token)
      .then((invitation) => {
        if (active) {
          setStatus('success')
          setMessage(
            action === 'accept'
              ? `Invitation accepted for ${invitation.email}.`
              : `Invitation rejected for ${invitation.email}.`,
          )
        }
      })
      .catch((error) => {
        if (active) {
          setStatus('error')
          setMessage(getErrorMessage(error))
        }
      })

    return () => {
      active = false
    }
  }, [action, status, token])

  return (
    <main className="auth-shell">
      <section className="auth-card glass-panel">
        <p className="auth-kicker">Organization invitation</p>
        <h1>
          {status === 'success'
            ? 'Invitation updated'
            : action === 'accept'
              ? 'Join organization'
              : 'Reject invitation'}
        </h1>
        <p
          className={status === 'error' ? 'auth-error' : 'auth-subtitle'}
          role={status === 'error' ? 'alert' : undefined}
        >
          {message}
        </p>

        {status === 'ready' && (
          <button
            className="btn btn-primary auth-submit"
            type="button"
            onClick={() => {
              setStatus('loading')
              setMessage('Processing invitation...')
            }}
          >
            {action === 'accept'
              ? 'Accept invitation'
              : 'Reject invitation'}
          </button>
        )}

        {status === 'success' && (
          <button
            className="btn btn-secondary auth-submit"
            type="button"
            onClick={() => navigate('/')}
          >
            Continue
          </button>
        )}
      </section>
    </main>
  )
}
