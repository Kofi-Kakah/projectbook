import { zodResolver } from '@hookform/resolvers/zod'
import axios from 'axios'
import { useState } from 'react'
import { useForm } from 'react-hook-form'
import { useNavigate, useParams } from 'react-router-dom'
import { z } from 'zod'

import { createTask } from '../../services/tasks'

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
  const { organizationId, projectId } = useParams()
  const [serverError, setServerError] = useState('')
  const [submitting, setSubmitting] = useState(false)
  const {
    register,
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
    setServerError('')
    setSubmitting(true)
    try {
      const task = await createTask({
        project_id: projectId,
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
      })
      navigate(
        `/organizations/${organizationId}/projects/${projectId}/tasks/${task.id}`,
      )
    } catch (error) {
      setServerError(getErrorMessage(error))
    } finally {
      setSubmitting(false)
    }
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
          <select
            id="task-status"
            className="input"
            {...register('status')}
          >
            <option value="todo">To Do</option>
            <option value="in_progress">In Progress</option>
            <option value="in_review">In Review</option>
            <option value="completed">Completed</option>
          </select>

          <label className="label" htmlFor="task-priority">
            Priority
          </label>
          <select
            id="task-priority"
            className="input"
            {...register('priority')}
          >
            <option value="low">Low</option>
            <option value="medium">Medium</option>
            <option value="high">High</option>
            <option value="urgent">Urgent</option>
          </select>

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
