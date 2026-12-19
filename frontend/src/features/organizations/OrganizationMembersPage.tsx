import axios from 'axios'
import { useCallback, useEffect, useState } from 'react'
import { useLocation, useNavigate, useParams } from 'react-router-dom'

import {
  addOrganizationMember,
  createOrganizationInvitation,
  listOrganizationInvitations,
  listOrganizationMembers,
  removeOrganizationMember,
  transferOrganizationOwnership,
  updateOrganizationMemberRole,
  revokeOrganizationInvitation,
} from '../../services/organizations'
import { useAuthStore } from '../../stores/authStore'
import type {
  OrganizationMember,
  OrganizationInvitation,
  OrganizationRole,
} from '../../types/organization'

const roleLabels: Record<OrganizationRole, string> = {
  owner: 'Owner',
  admin: 'Admin',
  project_manager: 'Project Manager',
  member: 'Member',
  guest: 'Guest',
}

const assignableRoles: OrganizationRole[] = [
  'admin',
  'project_manager',
  'member',
  'guest',
]

function getErrorMessage(error: unknown): string {
  if (!axios.isAxiosError(error)) {
    return 'Unable to manage organization members.'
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
    'Unable to manage organization members.'
}

export function OrganizationMembersPage() {
  const navigate = useNavigate()
  const location = useLocation()
  const { organizationId } = useParams()
  const currentUser = useAuthStore((state) => state.user)
  const [members, setMembers] = useState<OrganizationMember[]>([])
  const [invitations, setInvitations] = useState<
    OrganizationInvitation[]
  >([])
  const [email, setEmail] = useState('')
  const [role, setRole] = useState<OrganizationRole>('member')
  const [invitationEmail, setInvitationEmail] = useState('')
  const [invitationRole, setInvitationRole] =
    useState<OrganizationRole>('member')
  const [loading, setLoading] = useState(true)
  const [submitting, setSubmitting] = useState(false)
  const [error, setError] = useState('')
  const [success, setSuccess] = useState('')
  const organizationName = (
    location.state as { organizationName?: string } | null
  )?.organizationName

  const loadMembers = useCallback(async () => {
    if (!organizationId) {
      return
    }
    try {
      const result = await listOrganizationMembers(organizationId)
      setMembers(result)
      setError('')
    } catch (loadError) {
      setError(getErrorMessage(loadError))
    } finally {
      setLoading(false)
    }
  }, [organizationId])

  const loadInvitations = useCallback(async () => {
    if (!organizationId) {
      return
    }
    try {
      const result = await listOrganizationInvitations(organizationId)
      setInvitations(result)
    } catch (loadError) {
      if (!axios.isAxiosError(loadError) ||
        loadError.response?.status !== 403) {
        setError(getErrorMessage(loadError))
      }
    }
  }, [organizationId])

  useEffect(() => {
    let active = true
    if (!organizationId) {
      return
    }

    listOrganizationMembers(organizationId)
      .then((result) => {
        if (active) {
          setMembers(result)
          setError('')
          setLoading(false)
        }
      })
      .catch((loadError) => {
        if (active) {
          setError(getErrorMessage(loadError))
          setLoading(false)
        }
      })

    listOrganizationInvitations(organizationId)
      .then((result) => {
        if (active) {
          setInvitations(result)
        }
      })
      .catch((loadError) => {
        if (
          active &&
          (!axios.isAxiosError(loadError) ||
            loadError.response?.status !== 403)
        ) {
          setError(getErrorMessage(loadError))
        }
      })

    return () => {
      active = false
    }
  }, [organizationId, loadInvitations])

  const currentMembership = members.find(
    (member) => member.user === currentUser?.id,
  )
  const canManage =
    currentMembership?.role === 'owner' ||
    currentMembership?.role === 'admin'
  const isOwner = currentMembership?.role === 'owner'

  async function onAdd(event: React.FormEvent) {
    event.preventDefault()
    if (!organizationId || !email) {
      return
    }

    setSubmitting(true)
    setError('')
    setSuccess('')
    try {
      await addOrganizationMember(organizationId, email, role)
      setEmail('')
      setSuccess('Organization member added.')
      await loadMembers()
    } catch (submitError) {
      setError(getErrorMessage(submitError))
    } finally {
      setSubmitting(false)
    }
  }

  async function onInvite(event: React.FormEvent) {
    event.preventDefault()
    if (!organizationId || !invitationEmail) {
      return
    }
    setSubmitting(true)
    setError('')
    setSuccess('')
    try {
      await createOrganizationInvitation(
        organizationId,
        invitationEmail,
        invitationRole,
      )
      setInvitationEmail('')
      setSuccess('Invitation sent.')
      await loadInvitations()
    } catch (submitError) {
      setError(getErrorMessage(submitError))
    } finally {
      setSubmitting(false)
    }
  }

  async function onRevoke(invitation: OrganizationInvitation) {
    if (
      !organizationId ||
      !window.confirm(`Revoke invitation for ${invitation.email}?`)
    ) {
      return
    }
    setSubmitting(true)
    setError('')
    setSuccess('')
    try {
      await revokeOrganizationInvitation(
        organizationId,
        invitation.id,
      )
      setSuccess(`Invitation for ${invitation.email} revoked.`)
      await loadInvitations()
    } catch (submitError) {
      setError(getErrorMessage(submitError))
    } finally {
      setSubmitting(false)
    }
  }

  async function onRoleChange(
    member: OrganizationMember,
    nextRole: OrganizationRole,
  ) {
    if (!organizationId) {
      return
    }
    setSubmitting(true)
    setError('')
    setSuccess('')
    try {
      await updateOrganizationMemberRole(
        organizationId,
        member.user,
        nextRole,
      )
      setSuccess(`${member.username}'s role updated.`)
      await loadMembers()
    } catch (submitError) {
      setError(getErrorMessage(submitError))
    } finally {
      setSubmitting(false)
    }
  }

  async function onRemove(member: OrganizationMember) {
    if (
      !organizationId ||
      !window.confirm(`Remove ${member.username} from this organization?`)
    ) {
      return
    }
    setSubmitting(true)
    setError('')
    setSuccess('')
    try {
      await removeOrganizationMember(organizationId, member.user)
      setSuccess(`${member.username} removed.`)
      await loadMembers()
    } catch (submitError) {
      setError(getErrorMessage(submitError))
    } finally {
      setSubmitting(false)
    }
  }

  async function onTransfer(member: OrganizationMember) {
    if (
      !organizationId ||
      !window.confirm(
        `Transfer organization ownership to ${member.username}?`,
      )
    ) {
      return
    }
    setSubmitting(true)
    setError('')
    setSuccess('')
    try {
      await transferOrganizationOwnership(
        organizationId,
        member.user,
      )
      setSuccess(`Ownership transferred to ${member.username}.`)
      await loadMembers()
    } catch (submitError) {
      setError(getErrorMessage(submitError))
    } finally {
      setSubmitting(false)
    }
  }

  return (
    <main className="auth-shell settings-shell">
      <section className="auth-card glass-panel settings-card">
        <div className="auth-brand">
          <span className="auth-brand-mark">P</span>
          <span>ProjectFlow</span>
        </div>
        <p className="auth-kicker">Organization</p>
        <h1>{organizationName ?? 'Members'}</h1>
        <p className="auth-subtitle">
          Manage organization members and roles.
        </p>

        {error && <p className="auth-error" role="alert">{error}</p>}
        {success && (
          <p className="auth-success" role="status">{success}</p>
        )}

        {canManage && (
          <form className="member-add-form" onSubmit={onAdd}>
            <label className="label" htmlFor="member-email">
              Existing user email
            </label>
            <input
              id="member-email"
              className="input"
              type="email"
              value={email}
              onChange={(event) => setEmail(event.target.value)}
            />
            <label className="label" htmlFor="member-role">Role</label>
            <select
              id="member-role"
              className="input"
              value={role}
              onChange={(event) =>
                setRole(event.target.value as OrganizationRole)
              }
            >
              {assignableRoles.map((option) => (
                <option key={option} value={option}>
                  {roleLabels[option]}
                </option>
              ))}
            </select>
            <button
              className="btn btn-primary auth-submit"
              type="submit"
              disabled={submitting}
            >
              Add member
            </button>
          </form>
        )}

        {canManage && (
          <>
            <h2>Invite by email</h2>
            <form className="member-add-form" onSubmit={onInvite}>
              <label className="label" htmlFor="invitation-email">
                Invitee email
              </label>
              <input
                id="invitation-email"
                className="input"
                type="email"
                value={invitationEmail}
                onChange={(event) =>
                  setInvitationEmail(event.target.value)
                }
              />
              <label className="label" htmlFor="invitation-role">
                Role
              </label>
              <select
                id="invitation-role"
                className="input"
                value={invitationRole}
                onChange={(event) =>
                  setInvitationRole(
                    event.target.value as OrganizationRole,
                  )
                }
              >
                {assignableRoles.map((option) => (
                  <option key={option} value={option}>
                    {roleLabels[option]}
                  </option>
                ))}
              </select>
              <button
                className="btn btn-primary auth-submit"
                type="submit"
                disabled={submitting}
              >
                Send invitation
              </button>
            </form>

            <h2>Pending invitations</h2>
            <div className="member-list">
              {invitations
                .filter((invitation) => invitation.status === 'pending')
                .map((invitation) => (
                  <article
                    className="member-row"
                    key={invitation.id}
                  >
                    <div>
                      <strong>{invitation.email}</strong>
                      <span>{roleLabels[invitation.role]}</span>
                    </div>
                    <button
                      className="btn btn-danger"
                      type="button"
                      disabled={submitting}
                      onClick={() => void onRevoke(invitation)}
                    >
                      Revoke
                    </button>
                  </article>
                ))}
            </div>
          </>
        )}

        {loading ? (
          <p className="auth-subtitle">Loading members...</p>
        ) : (
          <div className="member-list">
            {members.map((member) => (
              <article className="member-row" key={member.id}>
                <div>
                  <strong>{member.username}</strong>
                  <span>{member.user_email}</span>
                </div>
                {canManage && member.role !== 'owner' ? (
                  <div className="member-actions">
                    <select
                      className="input"
                      value={member.role}
                      disabled={submitting}
                      onChange={(event) =>
                        void onRoleChange(
                          member,
                          event.target.value as OrganizationRole,
                        )
                      }
                    >
                      {assignableRoles.map((option) => (
                        <option key={option} value={option}>
                          {roleLabels[option]}
                        </option>
                      ))}
                    </select>
                    <button
                      className="btn btn-danger"
                      type="button"
                      disabled={submitting}
                      onClick={() => void onRemove(member)}
                    >
                      Remove
                    </button>
                    {isOwner && (
                      <button
                        className="btn btn-secondary"
                        type="button"
                        disabled={submitting}
                        onClick={() => void onTransfer(member)}
                      >
                        Make owner
                      </button>
                    )}
                  </div>
                ) : (
                  <span className="member-role">
                    {roleLabels[member.role]}
                  </span>
                )}
              </article>
            ))}
          </div>
        )}

        <p className="auth-switch">
          <button
            type="button"
            className="auth-link"
            onClick={() => navigate('/')}
          >
            Back to workspace
          </button>
        </p>
      </section>
    </main>
  )
}
