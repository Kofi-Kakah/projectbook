import axios from 'axios'
import { useState } from 'react'
import { useMutation } from '@tanstack/react-query'
import { Link, useSearchParams } from 'react-router-dom'

import {
  acceptInvitation,
  rejectInvitation,
} from '../../services/auth'
import { LoadingSkeleton } from '../../components/ui/LoadingSkeleton'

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
  const invitationMutation = useMutation({
    mutationFn: () => {
      if (!token) throw new Error('The invitation link is missing its token.')
      return action === 'accept'
        ? acceptInvitation(token)
        : rejectInvitation(token)
    },
  })

  async function processInvitation() {
    setStatus('loading')
    setMessage('Processing invitation...')
    try {
      const invitation = await invitationMutation.mutateAsync()
      setStatus('success')
      setMessage(action === 'accept'
        ? `Invitation accepted for ${invitation.email}.`
        : `Invitation rejected for ${invitation.email}.`)
    } catch (error) {
      setStatus('error')
      setMessage(getErrorMessage(error))
    }
  }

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
            onClick={() => void processInvitation()}
          >
            {action === 'accept'
              ? 'Accept invitation'
              : 'Reject invitation'}
          </button>
        )}

        {invitationMutation.isPending && <LoadingSkeleton lines={2} label="Processing invitation" />}

        {status === 'success' && (
          <Link className="btn btn-secondary auth-submit" to="/">
            Continue
          </Link>
        )}
      </section>
    </main>
  )
}
