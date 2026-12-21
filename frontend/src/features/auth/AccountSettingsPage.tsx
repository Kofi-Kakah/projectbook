import { zodResolver } from '@hookform/resolvers/zod'
import axios from 'axios'
import { useEffect, useState } from 'react'
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { useForm } from 'react-hook-form'
import { useNavigate } from 'react-router-dom'
import { z } from 'zod'

import {
  changePassword,
  deleteAccount,
  getCurrentUser,
  updateProfile,
  uploadProfilePicture,
} from '../../services/auth'
import { useAuthStore } from '../../stores/authStore'
import { LoadingSkeleton } from '../../components/ui/LoadingSkeleton'

const profileSchema = z.object({
  username: z
    .string()
    .min(1, 'Username is required')
    .max(150, 'Username is too long')
    .regex(
      /^[\w.@+-]+$/,
      'Use only letters, numbers, and @/./+/-/_ characters',
    ),
  first_name: z.string().max(150, 'First name is too long'),
  last_name: z.string().max(150, 'Last name is too long'),
})

const passwordSchema = z
  .object({
    current_password: z.string().min(1, 'Current password is required'),
    password: z
      .string()
      .min(8, 'Password must be at least 8 characters'),
    password_confirm: z.string().min(1, 'Confirm your password'),
  })
  .refine((data) => data.password === data.password_confirm, {
    message: 'Passwords do not match',
    path: ['password_confirm'],
  })

type ProfileValues = z.infer<typeof profileSchema>
type PasswordValues = z.infer<typeof passwordSchema>

function getErrorMessage(error: unknown): string {
  if (!axios.isAxiosError(error)) {
    return 'Unable to update account settings.'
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
    'Unable to update account settings.'
}

export function AccountSettingsPage() {
  const navigate = useNavigate()
  const queryClient = useQueryClient()
  const storeUser = useAuthStore((state) => state.user)
  const setUser = useAuthStore((state) => state.setUser)
  const clearSession = useAuthStore((state) => state.clearSession)
  const userQuery = useQuery({
    queryKey: ['current-user'],
    queryFn: getCurrentUser,
    staleTime: 60_000,
  })
  const [serverError, setServerError] = useState('')
  const [successMessage, setSuccessMessage] = useState('')
  const [deletePassword, setDeletePassword] = useState('')

  const profileForm = useForm<ProfileValues>({
    resolver: zodResolver(profileSchema),
    defaultValues: {
      username: storeUser?.username ?? '',
      first_name: storeUser?.first_name ?? '',
      last_name: storeUser?.last_name ?? '',
    },
  })
  const passwordForm = useForm<PasswordValues>({
    resolver: zodResolver(passwordSchema),
    defaultValues: {
      current_password: '',
      password: '',
      password_confirm: '',
    },
  })

  useEffect(() => {
    const user = userQuery.data
    if (!user) return
    setUser(user)
    profileForm.reset({
      username: user.username,
      first_name: user.first_name,
      last_name: user.last_name,
    })
  }, [profileForm.reset, setUser, userQuery.data])

  const profileMutation = useMutation({
    mutationFn: updateProfile,
    onMutate: () => {
      setServerError('')
      setSuccessMessage('')
    },
    onSuccess: (user) => {
      setUser(user)
      queryClient.setQueryData(['current-user'], user)
      setSuccessMessage('Profile updated.')
    },
    onError: (error) => setServerError(getErrorMessage(error)),
  })

  const passwordMutation = useMutation({
    mutationFn: changePassword,
    onMutate: () => {
      setServerError('')
      setSuccessMessage('')
    },
    onSuccess: (response) => {
      passwordForm.reset()
      setSuccessMessage(response.message)
    },
    onError: (error) => setServerError(getErrorMessage(error)),
  })

  const pictureMutation = useMutation({
    mutationFn: uploadProfilePicture,
    onMutate: () => {
      setServerError('')
      setSuccessMessage('')
    },
    onSuccess: (user) => {
      setUser(user)
      queryClient.setQueryData(['current-user'], user)
      setSuccessMessage('Profile picture updated.')
    },
    onError: (error) => setServerError(getErrorMessage(error)),
  })

  const deleteMutation = useMutation({
    mutationFn: deleteAccount,
    onMutate: () => {
      setServerError('')
    },
    onSuccess: () => {
      clearSession()
      queryClient.clear()
      navigate('/login', { replace: true })
    },
    onError: (error) => setServerError(getErrorMessage(error)),
  })

  const submitting =
    profileMutation.isPending ||
    passwordMutation.isPending ||
    pictureMutation.isPending ||
    deleteMutation.isPending

  async function onProfile(values: ProfileValues) {
    await profileMutation.mutateAsync(values).catch(() => undefined)
  }

  async function onPassword(values: PasswordValues) {
    await passwordMutation.mutateAsync(values).catch(() => undefined)
  }

  async function onPicture(file: File) {
    await pictureMutation.mutateAsync(file).catch(() => undefined)
  }

  async function onDelete() {
    if (!deletePassword) {
      setServerError('Enter your password to delete your account.')
      return
    }
    await deleteMutation.mutateAsync(deletePassword).catch(() => undefined)
  }

  if (userQuery.isPending) {
    return (
      <main className="auth-shell settings-shell">
        <section className="auth-card glass-panel settings-card">
          <div className="auth-brand">
            <span className="auth-brand-mark">P</span>
            <span>Projectbook account</span>
          </div>
          <h1>Account settings</h1>
          <LoadingSkeleton variant="form" count={5} label="Loading account settings" />
        </section>
      </main>
    )
  }

  return (
    <main className="auth-shell settings-shell">
      <section className="auth-card glass-panel settings-card">
        <div className="auth-brand">
          <span className="auth-brand-mark">P</span>
          <span>Projectbook account</span>
        </div>

        {userQuery.error && <p className="auth-error" role="alert">{getErrorMessage(userQuery.error)}</p>}

        {storeUser?.profile_picture_url && (
          <img
            className="profile-picture"
            src={storeUser.profile_picture_url}
            alt={`${storeUser.username} profile`}
          />
        )}

        <h1>Account settings</h1>
        {serverError && (
          <p className="auth-error" role="alert">{serverError}</p>
        )}
        {successMessage && (
          <p className="auth-success" role="status">
            {successMessage}
          </p>
        )}

        <label className="label" htmlFor="profile-picture">
          Profile picture
        </label>
        <input
          id="profile-picture"
          className="input"
          type="file"
          accept="image/jpeg,image/png,image/webp"
          disabled={submitting}
          onChange={(event) => {
            const file = event.target.files?.[0]
            if (file) {
              void onPicture(file)
            }
          }}
        />

        <form
          onSubmit={profileForm.handleSubmit(onProfile)}
          noValidate
        >
          <label className="label" htmlFor="username">Username</label>
          <input
            id="username"
            className="input"
            {...profileForm.register('username')}
          />
          {profileForm.formState.errors.username && (
            <p className="form-error">
              {profileForm.formState.errors.username.message}
            </p>
          )}

          <label className="label" htmlFor="first_name">First name</label>
          <input
            id="first_name"
            className="input"
            {...profileForm.register('first_name')}
          />

          <label className="label" htmlFor="last_name">Last name</label>
          <input
            id="last_name"
            className="input"
            {...profileForm.register('last_name')}
          />

          <button
            className="btn btn-primary auth-submit"
            type="submit"
            disabled={submitting}
          >
            Save profile
          </button>
        </form>

        <h2>Change password</h2>
        <form
          onSubmit={passwordForm.handleSubmit(onPassword)}
          noValidate
        >
          <label className="label" htmlFor="current_password">
            Current password
          </label>
          <input
            id="current_password"
            className="input"
            type="password"
            autoComplete="current-password"
            {...passwordForm.register('current_password')}
          />
          {passwordForm.formState.errors.current_password && (
            <p className="form-error">
              {passwordForm.formState.errors.current_password.message}
            </p>
          )}

          <label className="label" htmlFor="password">New password</label>
          <input
            id="password"
            className="input"
            type="password"
            autoComplete="new-password"
            {...passwordForm.register('password')}
          />
          {passwordForm.formState.errors.password && (
            <p className="form-error">
              {passwordForm.formState.errors.password.message}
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
            {...passwordForm.register('password_confirm')}
          />
          {passwordForm.formState.errors.password_confirm && (
            <p className="form-error">
              {passwordForm.formState.errors.password_confirm.message}
            </p>
          )}

          <button
            className="btn btn-primary auth-submit"
            type="submit"
            disabled={submitting}
          >
            Change password
          </button>
        </form>

        <h2>Delete account</h2>
        <p className="auth-subtitle">
          This permanently deletes your account and cannot be undone.
        </p>
        <label className="label" htmlFor="delete-password">
          Confirm password
        </label>
        <input
          id="delete-password"
          className="input"
          type="password"
          autoComplete="current-password"
          value={deletePassword}
          onChange={(event) => setDeletePassword(event.target.value)}
        />
        <button
          className="btn btn-danger auth-submit"
          type="button"
          disabled={submitting}
          onClick={() => void onDelete()}
        >
          Delete account
        </button>
      </section>
    </main>
  )
}
