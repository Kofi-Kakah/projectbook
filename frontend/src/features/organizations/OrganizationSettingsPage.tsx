import { zodResolver } from '@hookform/resolvers/zod'
import axios from 'axios'
import { useEffect, useState } from 'react'
import { useForm } from 'react-hook-form'
import { useNavigate, useParams } from 'react-router-dom'
import { z } from 'zod'

import {
  getOrganization,
  updateOrganization,
  uploadOrganizationLogo,
} from '../../services/organizations'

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
  const navigate = useNavigate()
  const { organizationId } = useParams()
  const [serverError, setServerError] = useState('')
  const [successMessage, setSuccessMessage] = useState('')
  const [submitting, setSubmitting] = useState(false)
  const [logoUrl, setLogoUrl] = useState<string | null>(null)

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
    let active = true
    if (!organizationId) {
      return
    }

    getOrganization(organizationId)
      .then((organization) => {
        if (!active) {
          return
        }
        reset({
          name: organization.name,
          description: organization.description,
          website: organization.website,
          timezone: organization.timezone,
        })
        setLogoUrl(organization.logo_url)
      })
      .catch((error) => {
        if (active) {
          setServerError(getErrorMessage(error))
        }
      })

    return () => {
      active = false
    }
  }, [organizationId, reset])

  async function onSubmit(values: SettingsValues) {
    if (!organizationId) {
      return
    }
    setServerError('')
    setSuccessMessage('')
    setSubmitting(true)
    try {
      const organization = await updateOrganization(
        organizationId,
        values,
      )
      reset({
        name: organization.name,
        description: organization.description,
        website: organization.website,
        timezone: organization.timezone,
      })
      setLogoUrl(organization.logo_url)
      setSuccessMessage('Organization settings updated.')
    } catch (error) {
      setServerError(getErrorMessage(error))
    } finally {
      setSubmitting(false)
    }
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

    setServerError('')
    setSuccessMessage('')
    setSubmitting(true)
    try {
      const organization = await uploadOrganizationLogo(
        organizationId,
        file,
      )
      setLogoUrl(organization.logo_url)
      setSuccessMessage('Organization logo updated.')
    } catch (error) {
      setServerError(getErrorMessage(error))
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
        <p className="auth-kicker">Workspace</p>
        <h1>Organization settings</h1>
        <p className="auth-subtitle">
          Update your organization details and branding.
        </p>

        {logoUrl && (
          <img
            className="profile-picture"
            src={logoUrl}
            alt="Organization logo"
          />
        )}

        {serverError && (
          <p className="auth-error" role="alert">{serverError}</p>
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
          <button
            type="button"
            className="auth-link"
            onClick={() =>
              navigate(`/organizations/${organizationId}/projects`)
            }
          >
            View projects
          </button>
          {' '}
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
