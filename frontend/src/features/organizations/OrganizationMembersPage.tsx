import axios from 'axios'
import { useState } from 'react'
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { Link, useLocation, useParams } from 'react-router-dom'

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
import { Dropdown } from '../../components/ui/Dropdown'
import { LoadingSkeleton } from '../../components/ui/LoadingSkeleton'
import type {
  OrganizationInvitation,
  OrganizationMember,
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
  const location = useLocation()
  const { organizationId } = useParams()
  const currentUser = useAuthStore((state) => state.user)
  const queryClient = useQueryClient()
  const membersQuery = useQuery({
    queryKey: ['organization-members', organizationId],
    queryFn: () => listOrganizationMembers(organizationId!),
    enabled: Boolean(organizationId),
    staleTime: 60_000,
  })
  const invitationsQuery = useQuery({
    queryKey: ['organization-invitations', organizationId],
    queryFn: () => listOrganizationInvitations(organizationId!),
    enabled: Boolean(organizationId),
    staleTime: 30_000,
    retry: false,
  })
  const members = membersQuery.data ?? []
  const invitations = invitationsQuery.data ?? []
  const [email, setEmail] = useState('')
  const [role, setRole] = useState<OrganizationRole>('member')
  const [invitationEmail, setInvitationEmail] = useState('')
  const [invitationRole, setInvitationRole] =
    useState<OrganizationRole>('member')
  const [error, setError] = useState('')
  const [success, setSuccess] = useState('')
  const organizationName = (
    location.state as { organizationName?: string } | null
  )?.organizationName

  const loadMembers = () => queryClient.invalidateQueries({
    queryKey: ['organization-members', organizationId],
  })
  const loadInvitations = () => queryClient.invalidateQueries({
    queryKey: ['organization-invitations', organizationId],
  })

  const currentMembership = members.find(
    (member) => member.user === currentUser?.id,
  )
  const canManage =
    currentMembership?.role === 'owner' ||
    currentMembership?.role === 'admin'
  const isOwner = currentMembership?.role === 'owner'

  const addMemberMutation = useMutation({
    mutationFn: () => addOrganizationMember(organizationId!, email, role),
    onMutate: () => {
      setError('')
      setSuccess('')
    },
    onSuccess: async () => {
      setEmail('')
      setSuccess('Organization member added.')
      await loadMembers()
    },
    onError: (submitError) => setError(getErrorMessage(submitError)),
  })

  const inviteMutation = useMutation({
    mutationFn: () =>
      createOrganizationInvitation(organizationId!, invitationEmail, invitationRole),
    onMutate: () => {
      setError('')
      setSuccess('')
    },
    onSuccess: async () => {
      setInvitationEmail('')
      setSuccess('Invitation sent.')
      await loadInvitations()
    },
    onError: (submitError) => setError(getErrorMessage(submitError)),
  })

  const revokeMutation = useMutation({
    mutationFn: (invitation: OrganizationInvitation) =>
      revokeOrganizationInvitation(organizationId!, invitation.id),
    onMutate: () => {
      setError('')
      setSuccess('')
    },
    onSuccess: async (_data, invitation) => {
      setSuccess(`Invitation for ${invitation.email} revoked.`)
      await loadInvitations()
    },
    onError: (submitError) => setError(getErrorMessage(submitError)),
  })

  const roleChangeMutation = useMutation({
    mutationFn: ({ member, nextRole }: { member: OrganizationMember; nextRole: OrganizationRole }) =>
      updateOrganizationMemberRole(organizationId!, member.user, nextRole),
    onMutate: () => {
      setError('')
      setSuccess('')
    },
    onSuccess: async (_data, { member }) => {
      setSuccess(`${member.username}'s role updated.`)
      await loadMembers()
    },
    onError: (submitError) => setError(getErrorMessage(submitError)),
  })

  const removeMemberMutation = useMutation({
    mutationFn: (member: OrganizationMember) =>
      removeOrganizationMember(organizationId!, member.user),
    onMutate: () => {
      setError('')
      setSuccess('')
    },
    onSuccess: async (_data, member) => {
      setSuccess(`${member.username} removed.`)
      await loadMembers()
    },
    onError: (submitError) => setError(getErrorMessage(submitError)),
  })

  const transferOwnershipMutation = useMutation({
    mutationFn: (member: OrganizationMember) =>
      transferOrganizationOwnership(organizationId!, member.user),
    onMutate: () => {
      setError('')
      setSuccess('')
    },
    onSuccess: async (_data, member) => {
      setSuccess(`Ownership transferred to ${member.username}.`)
      await loadMembers()
    },
    onError: (submitError) => setError(getErrorMessage(submitError)),
  })

  const submitting =
    addMemberMutation.isPending ||
    inviteMutation.isPending ||
    revokeMutation.isPending ||
    roleChangeMutation.isPending ||
    removeMemberMutation.isPending ||
    transferOwnershipMutation.isPending

  async function onAdd(event: React.FormEvent) {
    event.preventDefault()
    if (!organizationId || !email) {
      return
    }
    await addMemberMutation.mutateAsync().catch(() => undefined)
  }

  async function onInvite(event: React.FormEvent) {
    event.preventDefault()
    if (!organizationId || !invitationEmail) {
      return
    }
    await inviteMutation.mutateAsync().catch(() => undefined)
  }

  async function onRevoke(invitation: OrganizationInvitation) {
    if (
      !organizationId ||
      !window.confirm(`Revoke invitation for ${invitation.email}?`)
    ) {
      return
    }
    await revokeMutation.mutateAsync(invitation).catch(() => undefined)
  }

  async function onRoleChange(
    member: OrganizationMember,
    nextRole: OrganizationRole,
  ) {
    if (!organizationId) {
      return
    }
    await roleChangeMutation.mutateAsync({ member, nextRole }).catch(() => undefined)
  }

  async function onRemove(member: OrganizationMember) {
    if (
      !organizationId ||
      !window.confirm(`Remove ${member.username} from this organization?`)
    ) {
      return
    }
    await removeMemberMutation.mutateAsync(member).catch(() => undefined)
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
    await transferOwnershipMutation.mutateAsync(member).catch(() => undefined)
  }

  return (
    <main className="auth-shell settings-shell">
      <section className="auth-card glass-panel settings-card">
        <div className="auth-brand">
          <span className="auth-brand-mark">P</span>
          <span>Projectbook</span>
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
            <Dropdown
              id="member-role"
              value={role}
              ariaLabel="Member role"
              options={assignableRoles.map((option) => ({ value: option, label: roleLabels[option] }))}
              onChange={(value) => setRole(value as OrganizationRole)}
            />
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
              <Dropdown
                id="invitation-role"
                value={invitationRole}
                ariaLabel="Invitation role"
                options={assignableRoles.map((option) => ({ value: option, label: roleLabels[option] }))}
                onChange={(value) => setInvitationRole(value as OrganizationRole)}
              />
              <button
                className="btn btn-primary auth-submit"
                type="submit"
                disabled={submitting}
              >
                Send invitation
              </button>
            </form>

            <h2>Pending invitations</h2>
            {invitationsQuery.isPending ? (
              <LoadingSkeleton variant="list" count={2} label="Loading pending invitations" />
            ) : (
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
            )}
          </>
        )}

        {membersQuery.error && <p className="auth-error" role="alert">{getErrorMessage(membersQuery.error)}</p>}
        {membersQuery.isPending ? (
          <LoadingSkeleton variant="list" count={5} label="Loading organization members" />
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
                    <Dropdown
                      value={member.role}
                      ariaLabel={`Role for ${member.username}`}
                      options={assignableRoles.map((option) => ({ value: option, label: roleLabels[option] }))}
                      disabled={submitting}
                      onChange={(value) => void onRoleChange(member, value as OrganizationRole)}
                    />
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
          <Link className="auth-link" to="/">
            Back to workspace
          </Link>
        </p>
      </section>
    </main>
  )
}
