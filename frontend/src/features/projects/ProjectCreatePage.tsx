import { zodResolver } from '@hookform/resolvers/zod'
import axios from 'axios'
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { Controller, useForm } from 'react-hook-form'
import { useNavigate, useParams } from 'react-router-dom'
import { z } from 'zod'

import { listOrganizationMembers } from '../../services/organizations'
import { createProject } from '../../services/projects'
import { Dropdown } from '../../components/ui/Dropdown'
import { LoadingSkeleton } from '../../components/ui/LoadingSkeleton'

const projectSchema = z
  .object({
    name: z
      .string()
      .min(1, 'Project name is required')
      .max(150, 'Project name is too long'),
    key: z
      .string()
      .max(20, 'Project key is too long')
      .regex(
        /^$|^[A-Za-z0-9_-]+$/,
        'Use letters, numbers, hyphens, and underscores',
      ),
    description: z.string().max(1000, 'Description is too long'),
    status: z.enum([
      'planning',
      'active',
      'on_hold',
      'completed',
      'cancelled',
    ]),
    priority: z.enum(['low', 'medium', 'high', 'urgent']),
    start_date: z.string(),
    deadline: z.string(),
    project_manager_id: z.string(),
  })
  .refine(
    (values) =>
      !values.start_date ||
      !values.deadline ||
      values.deadline >= values.start_date,
    {
      message: 'Deadline cannot be before the start date',
      path: ['deadline'],
    },
  )

type ProjectValues = z.infer<typeof projectSchema>

function getErrorMessage(error: unknown): string {
  if (!axios.isAxiosError(error)) {
    return 'Unable to create the project.'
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
    'Unable to create the project.'
}

export function ProjectCreatePage() {
  const navigate = useNavigate()
  const queryClient = useQueryClient()
  const { organizationId } = useParams()
  const {
    register,
    control,
    handleSubmit,
    formState: { errors },
  } = useForm<ProjectValues>({
    resolver: zodResolver(projectSchema),
    defaultValues: {
      name: '',
      key: '',
      description: '',
      status: 'planning',
      priority: 'medium',
      start_date: '',
      deadline: '',
      project_manager_id: '',
    },
  })

  const membersQuery = useQuery({
    queryKey: ['organization-members', organizationId],
    queryFn: () => listOrganizationMembers(organizationId!),
    enabled: Boolean(organizationId),
    staleTime: 60_000,
  })
  const members = membersQuery.data ?? []
  const createMutation = useMutation({
    mutationFn: (values: ProjectValues) =>
      createProject({
        organization_id: organizationId!,
        name: values.name,
        key: values.key || undefined,
        description: values.description,
        status: values.status,
        priority: values.priority,
        start_date: values.start_date || null,
        deadline: values.deadline || null,
        project_manager_id: values.project_manager_id || null,
      }),
    onSuccess: (project) => {
      void queryClient.invalidateQueries({ queryKey: ['projects', organizationId] })
      navigate(`/organizations/${organizationId}/projects/${project.id}`)
    },
  })
  const serverError = createMutation.error ? getErrorMessage(createMutation.error) : ''
  const submitting = createMutation.isPending

  async function onSubmit(values: ProjectValues) {
    if (!organizationId) {
      return
    }
    createMutation.reset()
    await createMutation.mutateAsync(values).catch(() => undefined)
  }

  return (
    <main className="auth-shell settings-shell">
      <section className="auth-card glass-panel settings-card">
        <p className="auth-kicker">New project</p>
        <h1>Create project</h1>
        <p className="auth-subtitle">
          Add a project to this organization.
        </p>

        {serverError && (
          <p className="auth-error" role="alert">{serverError}</p>
        )}
        {membersQuery.isPending ? (
          <LoadingSkeleton variant="form" count={6} label="Loading organization members" />
        ) : (
        <form onSubmit={handleSubmit(onSubmit)} noValidate>
          <label className="label" htmlFor="project-name">Name</label>
          <input
            id="project-name"
            className="input"
            {...register('name')}
          />
          {errors.name && (
            <p className="form-error">{errors.name.message}</p>
          )}

          <label className="label" htmlFor="project-key">
            Project key
          </label>
          <input
            id="project-key"
            className="input"
            placeholder="Generated from name"
            {...register('key')}
          />
          {errors.key && (
            <p className="form-error">{errors.key.message}</p>
          )}

          <label className="label" htmlFor="project-description">
            Description
          </label>
          <textarea
            id="project-description"
            className="input"
            rows={4}
            {...register('description')}
          />

          <label className="label" htmlFor="project-status">Status</label>
          <Controller control={control} name="status" render={({ field }) => <Dropdown
            id="project-status"
            ariaLabel="Project status"
            value={field.value}
            options={[
              { value: 'planning', label: 'Planning' },
              { value: 'active', label: 'Active' },
              { value: 'on_hold', label: 'On Hold' },
              { value: 'completed', label: 'Completed' },
              { value: 'cancelled', label: 'Cancelled' },
            ]}
            onChange={field.onChange}
          />} />

          <label className="label" htmlFor="project-priority">
            Priority
          </label>
          <Controller control={control} name="priority" render={({ field }) => <Dropdown
            id="project-priority"
            ariaLabel="Project priority"
            value={field.value}
            options={[
              { value: 'low', label: 'Low' },
              { value: 'medium', label: 'Medium' },
              { value: 'high', label: 'High' },
              { value: 'urgent', label: 'Urgent' },
            ]}
            onChange={field.onChange}
          />} />

          <label className="label" htmlFor="project-start">
            Start date
          </label>
          <input
            id="project-start"
            className="input"
            type="date"
            {...register('start_date')}
          />

          <label className="label" htmlFor="project-deadline">
            Deadline
          </label>
          <input
            id="project-deadline"
            className="input"
            type="date"
            {...register('deadline')}
          />
          {errors.deadline && (
            <p className="form-error">{errors.deadline.message}</p>
          )}

          <label className="label" htmlFor="project-manager">
            Project manager
          </label>
          <Controller control={control} name="project_manager_id" render={({ field }) => <Dropdown
            id="project-manager"
            ariaLabel="Project manager"
            value={field.value}
            options={[
              { value: '', label: 'Unassigned' },
              ...members.map((member) => ({
                value: member.user,
                label: `${member.username} (${member.role})`,
              })),
            ]}
            onChange={field.onChange}
          />} />

          <button
            className="btn btn-primary auth-submit"
            type="submit"
            disabled={submitting}
          >
            {submitting ? 'Creating...' : 'Create project'}
          </button>
        </form>
        )}
      </section>
    </main>
  )
}
