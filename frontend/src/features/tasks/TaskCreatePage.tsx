import { zodResolver } from '@hookform/resolvers/zod'
import axios from 'axios'
import { useMutation, useQueryClient } from '@tanstack/react-query'
import { Controller, useForm } from 'react-hook-form'
import { useNavigate, useParams } from 'react-router-dom'
import { z } from 'zod'

import { createTask } from '../../services/tasks'
import { Dropdown } from '../../components/ui/Dropdown'

const taskSchema = z
  .object({
    title: z
      .string()
      .min(1, 'Task title is required')
      .max(200, 'Task title is too long'),
    description: z.string().max(1000, 'Description is too long'),
    status: z.enum(['todo', 'in_progress', 'in_review', 'completed']),
    priority: z.enum(['low', 'medium', 'high', 'urgent']),
    start_date: z.string(),
    due_date: z.string(),
    labels: z.string(),
  })
  .refine(
    (values) =>
      !values.start_date ||
      !values.due_date ||
      values.due_date >= values.start_date,
    {
      message: 'Due date cannot be before the start date',
      path: ['due_date'],
    },
  )

type TaskValues = z.infer<typeof taskSchema>

function getErrorMessage(error: unknown): string {
  if (!axios.isAxiosError(error)) {
    return 'Unable to create the task.'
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
    'Unable to create the task.'
}

export function TaskCreatePage() {
  const navigate = useNavigate()
  const queryClient = useQueryClient()
  const { organizationId, projectId } = useParams()
  const createMutation = useMutation({
    mutationFn: (values: TaskValues) =>
      createTask({
        project_id: projectId!,
        title: values.title,
        description: values.description,
        status: values.status,
        priority: values.priority,
        start_date: values.start_date || null,
        due_date: values.due_date || null,
        labels: values.labels
          .split(',')
          .map((label) => label.trim())
          .filter(Boolean),
      }),
    onSuccess: (task) => {
      void queryClient.invalidateQueries({ queryKey: ['tasks', projectId] })
      navigate(
        `/organizations/${organizationId}/projects/${projectId}/tasks/${task.id}`,
      )
    },
  })
  const serverError = createMutation.error ? getErrorMessage(createMutation.error) : ''
  const submitting = createMutation.isPending
  const {
    register,
    control,
    handleSubmit,
    formState: { errors },
  } = useForm<TaskValues>({
    resolver: zodResolver(taskSchema),
    defaultValues: {
      title: '',
      description: '',
      status: 'todo',
      priority: 'medium',
      start_date: '',
      due_date: '',
      labels: '',
    },
  })

  async function onSubmit(values: TaskValues) {
    if (!projectId) {
      return
    }
    createMutation.reset()
    await createMutation.mutateAsync(values).catch(() => undefined)
  }

  return (
    <main className="auth-shell settings-shell">
      <section className="auth-card glass-panel settings-card">
        <p className="auth-kicker">New task</p>
        <h1>Create task</h1>
        <p className="auth-subtitle">
          Add a task to this project.
        </p>

        {serverError && (
          <p className="auth-error" role="alert">{serverError}</p>
        )}

        <form onSubmit={handleSubmit(onSubmit)} noValidate>
          <label className="label" htmlFor="task-title">Title</label>
          <input
            id="task-title"
            className="input"
            {...register('title')}
          />
          {errors.title && (
            <p className="form-error">{errors.title.message}</p>
          )}

          <label className="label" htmlFor="task-description">
            Description
          </label>
          <textarea
            id="task-description"
            className="input"
            rows={4}
            {...register('description')}
          />

          <label className="label" htmlFor="task-status">Status</label>
          <Controller control={control} name="status" render={({ field }) => <Dropdown
            id="task-status"
            ariaLabel="Task status"
            value={field.value}
            options={[
              { value: 'todo', label: 'To Do' },
              { value: 'in_progress', label: 'In Progress' },
              { value: 'in_review', label: 'In Review' },
              { value: 'completed', label: 'Completed' },
            ]}
            onChange={field.onChange}
          />} />

          <label className="label" htmlFor="task-priority">
            Priority
          </label>
          <Controller control={control} name="priority" render={({ field }) => <Dropdown
            id="task-priority"
            ariaLabel="Task priority"
            value={field.value}
            options={[
              { value: 'low', label: 'Low' },
              { value: 'medium', label: 'Medium' },
              { value: 'high', label: 'High' },
              { value: 'urgent', label: 'Urgent' },
            ]}
            onChange={field.onChange}
          />} />

          <label className="label" htmlFor="task-start">Start date</label>
          <input
            id="task-start"
            className="input"
            type="date"
            {...register('start_date')}
          />

          <label className="label" htmlFor="task-due">Due date</label>
          <input
            id="task-due"
            className="input"
            type="date"
            {...register('due_date')}
          />
          {errors.due_date && (
            <p className="form-error">{errors.due_date.message}</p>
          )}

          <label className="label" htmlFor="task-labels">
            Labels (comma separated)
          </label>
          <input
            id="task-labels"
            className="input"
            placeholder="design, backend"
            {...register('labels')}
          />

          <button
            className="btn btn-primary auth-submit"
            type="submit"
            disabled={submitting}
          >
            {submitting ? 'Creating...' : 'Create task'}
          </button>
        </form>
      </section>
    </main>
  )
}
