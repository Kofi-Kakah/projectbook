import { zodResolver } from '@hookform/resolvers/zod'
import axios from 'axios'
import { useMutation, useQueryClient } from '@tanstack/react-query'
import { useForm } from 'react-hook-form'
import { Link, useNavigate } from 'react-router-dom'
import { z } from 'zod'

import { createOrganization } from '../../services/organizations'

const organizationSchema = z.object({
  name: z
    .string()
    .min(1, 'Organization name is required')
    .max(150, 'Organization name is too long'),
  description: z
    .string()
    .max(1000, 'Description is too long'),
})

type OrganizationValues = z.infer<typeof organizationSchema>

function getErrorMessage(error: unknown): string {
  if (!axios.isAxiosError(error)) {
    return 'Unable to create the organization.'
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
    'Unable to create the organization.'
}

export function OrganizationCreatePage() {
  const navigate = useNavigate()
  const queryClient = useQueryClient()
  const createMutation = useMutation({
    mutationFn: createOrganization,
    onSuccess: (organization) => {
      void queryClient.invalidateQueries({ queryKey: ['organizations'] })
      navigate(`/organizations/${organization.id}/members`, {
        state: {
          organizationName: organization.name,
        },
      })
    },
  })
  const serverError = createMutation.error
    ? getErrorMessage(createMutation.error)
    : ''
  const {
    register,
    handleSubmit,
    formState: { errors },
  } = useForm<OrganizationValues>({
    resolver: zodResolver(organizationSchema),
    defaultValues: {
      name: '',
      description: '',
    },
  })

  async function onSubmit(values: OrganizationValues) {
    createMutation.reset()
    await createMutation.mutateAsync(values).catch(() => undefined)
  }

  return (
    <main className="auth-shell">
      <section className="auth-card glass-panel">
        <div className="auth-brand">
          <span className="auth-brand-mark">P</span>
          <span>Projectbook</span>
        </div>
        <p className="auth-kicker">New workspace</p>
        <h1>Create an organization</h1>
        <p className="auth-subtitle">
          Create a workspace for your projects and team.
        </p>

        <form onSubmit={handleSubmit(onSubmit)} noValidate>
          <label className="label" htmlFor="organization-name">
            Organization name
          </label>
          <input
            id="organization-name"
            className="input"
            autoComplete="organization"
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

          {serverError && (
            <p className="auth-error" role="alert">
              {serverError}
            </p>
          )}

          <button
            className="btn btn-primary auth-submit"
            type="submit"
            disabled={createMutation.isPending}
          >
            {createMutation.isPending ? 'Creating...' : 'Create organization'}
          </button>
        </form>

        <p className="auth-switch">
          <Link className="auth-link" to="/">
            Cancel
          </Link>
        </p>
      </section>
    </main>
  )
}
