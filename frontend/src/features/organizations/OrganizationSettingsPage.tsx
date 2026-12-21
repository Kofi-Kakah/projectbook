import { zodResolver } from '@hookform/resolvers/zod'
import axios from 'axios'
import { useEffect, useState } from 'react'
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { useForm } from 'react-hook-form'
import { Link, useParams } from 'react-router-dom'
import { z } from 'zod'

import {
  getOrganization,
  updateOrganization,
  uploadOrganizationLogo,
} from '../../services/organizations'
import { LoadingSkeleton } from '../../components/ui/LoadingSkeleton'

const settingsSchema = z.object({
  name: z
    .string()
    .min(1, 'Organization name is required')
    .max(150, 'Organization name is too long'),
  description: z
    .string()
    .max(1000, 'Description is too long'),
  website: z.union([
    z.url('Enter a valid website URL'),
    z.literal(''),
  ]),
  timezone: z
    .string()
    .min(1, 'Timezone is required')
    .max(64, 'Timezone is too long'),
})

type SettingsValues = z.infer<typeof settingsSchema>

function getErrorMessage(error: unknown): string {
  if (!axios.isAxiosError(error)) {
    return 'Unable to update organization settings.'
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
    'Unable to update organization settings.'
}

export function OrganizationSettingsPage() {
  const { organizationId } = useParams()
  const [serverError, setServerError] = useState('')
  const [successMessage, setSuccessMessage] = useState('')
  const [logoUrl, setLogoUrl] = useState<string | null>(null)
  const queryClient = useQueryClient()
  const organizationQuery = useQuery({
    queryKey: ['organization', organizationId],
    queryFn: () => getOrganization(organizationId!),
    enabled: Boolean(organizationId),
    staleTime: 45_000,
    retry: false,
  })

  const {
    register,
    handleSubmit,
    reset,
    formState: { errors },
  } = useForm<SettingsValues>({
    resolver: zodResolver(settingsSchema),
    defaultValues: {
      name: '',
      description: '',
      website: '',
      timezone: 'UTC',
    },
  })

  useEffect(() => {
    if (organizationQuery.data) {
      reset({
        name: organizationQuery.data.name,
        description: organizationQuery.data.description,
        website: organizationQuery.data.website,
        timezone: organizationQuery.data.timezone,
      })
    }
  }, [organizationQuery.data, reset])

  const updateMutation = useMutation({
    mutationFn: (values: SettingsValues) => updateOrganization(organizationId!, values),
    onMutate: () => {
      setServerError('')
      setSuccessMessage('')
    },
    onSuccess: (organization) => {
      queryClient.setQueryData(['organization', organizationId], organization)
      void queryClient.invalidateQueries({ queryKey: ['organizations'] })
      reset({
        name: organization.name,
        description: organization.description,
        website: organization.website,
        timezone: organization.timezone,
      })
      setLogoUrl(organization.logo_url)
      setSuccessMessage('Organization settings updated.')
    },
    onError: (error) => setServerError(getErrorMessage(error)),
  })

  const logoMutation = useMutation({
    mutationFn: (file: File) => uploadOrganizationLogo(organizationId!, file),
    onMutate: () => {
      setServerError('')
      setSuccessMessage('')
    },
    onSuccess: (organization) => {
      queryClient.setQueryData(['organization', organizationId], organization)
      void queryClient.invalidateQueries({ queryKey: ['organizations'] })
      setLogoUrl(organization.logo_url)
      setSuccessMessage('Organization logo updated.')
    },
    onError: (error) => setServerError(getErrorMessage(error)),
  })

  const submitting = updateMutation.isPending || logoMutation.isPending

  async function onSubmit(values: SettingsValues) {
    if (!organizationId) {
      return
    }
    await updateMutation.mutateAsync(values).catch(() => undefined)
  }

  async function onLogo(file: File) {
    if (!organizationId) {
      return
    }
    if (file.size > 5 * 1024 * 1024) {
      setServerError('Organization logos must be 5 MB or smaller.')
      return
    }
    if (!['image/jpeg', 'image/png', 'image/webp'].includes(file.type)) {
      setServerError('Use a JPEG, PNG, or WEBP image.')
      return
    }
    await logoMutation.mutateAsync(file).catch(() => undefined)
  }

  if (organizationQuery.isPending) {
    return (
      <main className="auth-shell settings-shell">
        <section className="auth-card glass-panel settings-card">
          <div className="auth-brand">
            <span className="auth-brand-mark">P</span>
            <span>Projectbook</span>
          </div>
          <p className="auth-kicker">Workspace</p>
          <h1>Organization settings</h1>
          <LoadingSkeleton variant="form" count={5} label="Loading organization settings" />
        </section>
      </main>
    )
  }

  return (
    <main className="auth-shell settings-shell">
      <section className="auth-card glass-panel settings-card">
        <div className="auth-brand">
          <span className="auth-brand-mark">P</span>
          <span>Projectbook</span>
        </div>
        <p className="auth-kicker">Workspace</p>
        <h1>Organization settings</h1>
        <p className="auth-subtitle">
          Update your organization details and branding.
        </p>

        {(logoUrl ?? organizationQuery.data?.logo_url) && (
          <img
            className="profile-picture"
            src={logoUrl ?? organizationQuery.data?.logo_url ?? undefined}
            alt="Organization logo"
          />
        )}

        {(serverError || organizationQuery.error) && (
          <p className="auth-error" role="alert">
            {serverError || getErrorMessage(organizationQuery.error)}
          </p>
        )}
        {successMessage && (
          <p className="auth-success" role="status">
            {successMessage}
          </p>
        )}

        <label className="label" htmlFor="organization-logo">
          Organization logo
        </label>
        <input
          id="organization-logo"
          className="input"
          type="file"
          accept="image/jpeg,image/png,image/webp"
          disabled={submitting}
          onChange={(event) => {
            const file = event.target.files?.[0]
            if (file) {
              void onLogo(file)
            }
          }}
        />

        <form onSubmit={handleSubmit(onSubmit)} noValidate>
          <label className="label" htmlFor="organization-name">
            Organization name
          </label>
          <input
            id="organization-name"
            className="input"
            {...register('name')}
          />
          {errors.name && (
            <p className="form-error">{errors.name.message}</p>
          )}

          <label className="label" htmlFor="organization-description">
            Description
          </label>
          <textarea
            id="organization-description"
            className="input"
            rows={4}
            {...register('description')}
          />
          {errors.description && (
            <p className="form-error">
              {errors.description.message}
            </p>
          )}

          <label className="label" htmlFor="organization-website">
            Website
          </label>
          <input
            id="organization-website"
            className="input"
            type="url"
            placeholder="https://example.com"
            {...register('website')}
          />
          {errors.website && (
            <p className="form-error">{errors.website.message}</p>
          )}

          <label className="label" htmlFor="organization-timezone">
            Timezone
          </label>
          <input
            id="organization-timezone"
            className="input"
            placeholder="UTC"
            {...register('timezone')}
          />
          {errors.timezone && (
            <p className="form-error">{errors.timezone.message}</p>
          )}

          <button
            className="btn btn-primary auth-submit"
            type="submit"
            disabled={submitting}
          >
            Save settings
          </button>
        </form>

        <p className="auth-switch">
          <Link className="auth-link" to={`/organizations/${organizationId}/projects`}>
            View projects
          </Link>
          {' '}
          <Link className="auth-link" to="/">
            Back to workspace
          </Link>
        </p>
      </section>
    </main>
  )
}
