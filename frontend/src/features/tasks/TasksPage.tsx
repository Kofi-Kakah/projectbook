import axios from 'axios'
import {
  DndContext,
  KeyboardSensor,
  PointerSensor,
  closestCorners,
  useDroppable,
  useSensor,
  useSensors,
  type DragEndEvent,
} from '@dnd-kit/core'
import {
  SortableContext,
  sortableKeyboardCoordinates,
  useSortable,
  verticalListSortingStrategy,
} from '@dnd-kit/sortable'
import { CSS } from '@dnd-kit/utilities'
import { CalendarDays, GripVertical, Plus, Search } from 'lucide-react'
import { useCallback, useEffect, useMemo, useState } from 'react'
import { useNavigate, useParams } from 'react-router-dom'

import { listTasks, moveTask } from '../../services/tasks'
import type { Task, TaskStatus } from '../../types/project'

const columns: Array<{ id: TaskStatus; label: string }> = [
  { id: 'todo', label: 'To Do' },
  { id: 'in_progress', label: 'In Progress' },
  { id: 'in_review', label: 'In Review' },
  { id: 'completed', label: 'Completed' },
]

function getErrorMessage(error: unknown): string {
  if (!axios.isAxiosError(error)) {
    return 'Unable to load tasks.'
  }
  return error.response?.data?.error?.message ?? 'Unable to load tasks.'
}

function TaskCard({
  task,
  onOpen,
}: {
  task: Task
  onOpen: (taskId: string) => void
}) {
  const {
    attributes,
    listeners,
    setNodeRef,
    transform,
    transition,
    isDragging,
  } = useSortable({ id: task.id })

  return (
    <article
      ref={setNodeRef}
      className={`kanban-task${isDragging ? ' kanban-task-dragging' : ''}`}
      style={{
        transform: CSS.Transform.toString(transform),
        transition,
      }}
    >
      <div className="kanban-task-topline">
        <span className="kanban-task-key">{task.key}</span>
        <button
          className="kanban-drag-handle"
          type="button"
          aria-label={`Reorder ${task.title}`}
          {...attributes}
          {...listeners}
        >
          <GripVertical size={16} aria-hidden="true" />
        </button>
      </div>
      <button
        className="kanban-task-title"
        type="button"
        onClick={() => onOpen(task.id)}
      >
        {task.title}
      </button>
      <div className="kanban-task-meta">
        <span className={`priority-pill priority-${task.priority}`}>
          {task.priority}
        </span>
        {task.due_date && (
          <span className="kanban-due-date">
            <CalendarDays size={13} aria-hidden="true" />
            {new Date(`${task.due_date}T00:00:00`).toLocaleDateString()}
          </span>
        )}
      </div>
      {task.labels.length > 0 && (
        <div className="kanban-labels" aria-label="Task labels">
          {task.labels.map((label) => (
            <span className="kanban-label" key={label}>{label}</span>
          ))}
        </div>
      )}
      {task.assignees.length > 0 && (
        <div className="kanban-assignees" aria-label="Task assignees">
          {task.assignees.map((assignee) => (
            <span className="assignee-avatar" key={assignee.user} title={assignee.username}>
              {assignee.username.slice(0, 1).toUpperCase()}
            </span>
          ))}
          <span>{task.assignees.map((assignee) => assignee.username).join(', ')}</span>
        </div>
      )}
    </article>
  )
}

function BoardColumn({
  id,
  label,
  tasks,
  onOpen,
}: {
  id: TaskStatus
  label: string
  tasks: Task[]
  onOpen: (taskId: string) => void
}) {
  const { setNodeRef, isOver } = useDroppable({ id: `column-${id}` })
  return (
    <section
      ref={setNodeRef}
      className={`kanban-column${isOver ? ' kanban-column-over' : ''}`}
      aria-label={`${label}, ${tasks.length} tasks`}
    >
      <header className="kanban-column-heading">
        <h2>{label}</h2>
        <span className="kanban-count">{tasks.length}</span>
      </header>
      <SortableContext
        items={tasks.map((task) => task.id)}
        strategy={verticalListSortingStrategy}
      >
        <div className="kanban-task-list">
          {tasks.map((task) => (
            <TaskCard key={task.id} task={task} onOpen={onOpen} />
          ))}
          {tasks.length === 0 && (
            <p className="kanban-empty">Drop a task here</p>
          )}
        </div>
      </SortableContext>
    </section>
  )
}

export function TasksPage() {
  const navigate = useNavigate()
  const { organizationId, projectId } = useParams()
  const [tasks, setTasks] = useState<Task[]>([])
  const [loading, setLoading] = useState(true)
  const [moving, setMoving] = useState(false)
  const [error, setError] = useState('')
  const [search, setSearch] = useState('')
  const [priority, setPriority] = useState('')
  const [assignee, setAssignee] = useState('')
  const [labels, setLabels] = useState('')
  const sensors = useSensors(
    useSensor(PointerSensor, { activationConstraint: { distance: 6 } }),
    useSensor(KeyboardSensor, {
      coordinateGetter: sortableKeyboardCoordinates,
    }),
  )

  const refreshTasks = useCallback(async () => {
    if (!projectId) return
    setLoading(true)
    try {
      setTasks(await listTasks(projectId, { ordering: 'position' }))
      setError('')
    } catch (loadError) {
      setError(getErrorMessage(loadError))
    } finally {
      setLoading(false)
    }
  }, [projectId])

  useEffect(() => {
    if (!projectId) return
    let active = true
    listTasks(projectId, { ordering: 'position' })
      .then((result) => {
        if (active) {
          setTasks(result)
          setError('')
          setLoading(false)
        }
      })
      .catch((loadError: unknown) => {
        if (active) {
          setError(getErrorMessage(loadError))
          setLoading(false)
        }
      })
    return () => {
      active = false
    }
  }, [projectId])

  const visibleTasks = useMemo(() => {
    const needle = search.trim().toLowerCase()
    const requiredLabels = labels
      .split(',')
      .map((label) => label.trim().toLowerCase())
      .filter(Boolean)
    return tasks.filter((task) => {
      const matchesSearch = !needle ||
        `${task.title} ${task.key} ${task.description}`.toLowerCase().includes(needle)
      const matchesPriority = !priority || task.priority === priority
      const matchesAssignee = !assignee ||
        task.assignees.some((item) => item.user === assignee)
      const taskLabels = task.labels.map((label) => label.toLowerCase())
      const matchesLabels = requiredLabels.every((label) => taskLabels.includes(label))
      return matchesSearch && matchesPriority && matchesAssignee && matchesLabels
    })
  }, [assignee, labels, priority, search, tasks])

  const assignees = useMemo(() => {
    const unique = new Map<string, string>()
    tasks.forEach((task) => task.assignees.forEach((item) => {
      unique.set(item.user, item.username)
    }))
    return [...unique.entries()].sort((left, right) => left[1].localeCompare(right[1]))
  }, [tasks])

  function openTask(taskId: string) {
    navigate(
      `/organizations/${organizationId}/projects/${projectId}/tasks/${taskId}`,
    )
  }

  async function handleDragEnd(event: DragEndEvent) {
    const { active, over } = event
    if (!over || !projectId || moving) return
    const dragged = tasks.find((task) => task.id === active.id)
    if (!dragged) return
    const targetTask = tasks.find((task) => task.id === over.id)
    const targetStatus = targetTask?.status ??
      (String(over.id).startsWith('column-')
        ? String(over.id).slice('column-'.length) as TaskStatus
        : null)
    if (!targetStatus) return

    const targetColumn = tasks.filter(
      (task) => task.status === targetStatus && task.id !== dragged.id,
    )
    const targetIndex = targetTask
      ? targetColumn.findIndex((task) => task.id === targetTask.id)
      : targetColumn.length
    const position = targetIndex < 0 ? targetColumn.length : targetIndex
    if (dragged.status === targetStatus && dragged.position === position) return

    setMoving(true)
    setError('')
    try {
      await moveTask(dragged.id, targetStatus, position)
      await refreshTasks()
    } catch (moveError) {
      setError(
        axios.isAxiosError(moveError)
          ? moveError.response?.data?.error?.message ?? 'Unable to move task.'
          : 'Unable to move task.',
      )
    } finally {
      setMoving(false)
    }
  }

  return (
    <main className="kanban-page">
      <header className="kanban-page-header">
        <div>
          <p className="auth-kicker">Project workflow</p>
          <h1>Kanban board</h1>
          <p className="auth-subtitle">Move tasks through the work stages and keep the team aligned.</p>
        </div>
        <button
          className="btn btn-primary kanban-create-button"
          type="button"
          onClick={() => navigate(
            `/organizations/${organizationId}/projects/${projectId}/tasks/new`,
          )}
        >
          <Plus size={17} aria-hidden="true" />
          Create task
        </button>
      </header>

      <section className="kanban-toolbar glass-panel" aria-label="Board filters">
        <label className="kanban-search">
          <Search size={17} aria-hidden="true" />
          <span className="sr-only">Search tasks</span>
          <input
            className="input"
            placeholder="Search tasks or keys"
            value={search}
            onChange={(event) => setSearch(event.target.value)}
          />
        </label>
        <label className="sr-only" htmlFor="kanban-priority">Filter priority</label>
        <select id="kanban-priority" className="input" value={priority} onChange={(event) => setPriority(event.target.value)}>
          <option value="">All priorities</option>
          <option value="low">Low</option>
          <option value="medium">Medium</option>
          <option value="high">High</option>
          <option value="urgent">Urgent</option>
        </select>
        <label className="sr-only" htmlFor="kanban-assignee">Filter assignee</label>
        <select id="kanban-assignee" className="input" value={assignee} onChange={(event) => setAssignee(event.target.value)}>
          <option value="">All assignees</option>
          {assignees.map(([userId, username]) => (
            <option key={userId} value={userId}>{username}</option>
          ))}
        </select>
        <label className="sr-only" htmlFor="kanban-labels">Filter labels</label>
        <input
          id="kanban-labels"
          className="input"
          placeholder="Labels, comma separated"
          value={labels}
          onChange={(event) => setLabels(event.target.value)}
        />
      </section>

      {error && <p className="auth-error kanban-error" role="alert">{error}</p>}
      {moving && <p className="kanban-sync" role="status">Saving task position…</p>}
      {loading ? (
        <p className="auth-subtitle" role="status">Loading board…</p>
      ) : (
        <DndContext
          sensors={sensors}
          collisionDetection={closestCorners}
          onDragEnd={(event) => void handleDragEnd(event)}
        >
          <div className="kanban-board">
            {columns.map((column) => (
              <BoardColumn
                key={column.id}
                id={column.id}
                label={column.label}
                tasks={visibleTasks.filter((task) => task.status === column.id)}
                onOpen={openTask}
              />
            ))}
          </div>
        </DndContext>
      )}
      {!loading && visibleTasks.length === 0 && (
        <p className="kanban-no-results">No tasks match these filters.</p>
      )}
      <button
        className="auth-link kanban-back-link"
        type="button"
        onClick={() => navigate(`/organizations/${organizationId}/projects/${projectId}`)}
      >
        Back to project
      </button>
    </main>
  )
}
