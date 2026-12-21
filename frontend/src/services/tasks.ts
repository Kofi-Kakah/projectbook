import { apiClient } from './api.ts'
import { ensureCsrfToken } from './auth'
import type {
  Task,
  TaskActivity,
  TaskAssignee,
  TaskDependency,
  TaskCreatePayload,
  TaskUpdatePayload,
} from '../types/project'

export async function listTasks(
  projectId: string,
  params?: {
    status?: string
    priority?: string
    search?: string
    ordering?: string
  },
): Promise<Task[]> {
  const tasks: Task[] = []
  let page = 1
  let hasNextPage = true
  while (hasNextPage) {
    const response = await apiClient.get<{
      next: string | null
      results: Task[]
    }>('/tasks/', {
      params: {
        project_id: projectId,
        ...params,
        page,
        page_size: 200,
      },
    })
    tasks.push(...response.data.results)
    hasNextPage = Boolean(response.data.next)
    page += 1
  }
  return tasks
}

export async function createTask(
  payload: TaskCreatePayload,
): Promise<Task> {
  await ensureCsrfToken()
  const response = await apiClient.post<Task>('/tasks/', payload)
  return response.data
}

export async function getTask(taskId: string): Promise<Task> {
  const response = await apiClient.get<Task>(`/tasks/${taskId}/`)
  return response.data
}

export async function updateTask(
  taskId: string,
  payload: TaskUpdatePayload,
): Promise<Task> {
  await ensureCsrfToken()
  const response = await apiClient.patch<Task>(
    `/tasks/${taskId}/`,
    payload,
  )
  return response.data
}

export async function moveTask(
  taskId: string,
  status: Task['status'],
  position: number,
): Promise<Task> {
  await ensureCsrfToken()
  const response = await apiClient.post<Task>(
    `/tasks/${taskId}/move/`,
    { status, position },
  )
  return response.data
}

export async function deleteTask(taskId: string): Promise<void> {
  await ensureCsrfToken()
  await apiClient.delete(`/tasks/${taskId}/`)
}

export async function listTaskActivities(
  taskId: string,
): Promise<TaskActivity[]> {
  const response = await apiClient.get<{
    results: TaskActivity[]
  }>(`/tasks/${taskId}/activities/`)
  return response.data.results
}

export async function listTaskAssignees(
  taskId: string,
): Promise<TaskAssignee[]> {
  const response = await apiClient.get<{
    results: TaskAssignee[]
  }>(`/tasks/${taskId}/assignees/`)
  return response.data.results
}

export async function addTaskAssignee(
  taskId: string,
  userId: string,
): Promise<TaskAssignee> {
  await ensureCsrfToken()
  const response = await apiClient.post<TaskAssignee>(
    `/tasks/${taskId}/assignees/`,
    { user_id: userId },
  )
  return response.data
}

export async function removeTaskAssignee(
  taskId: string,
  userId: string,
): Promise<void> {
  await ensureCsrfToken()
  await apiClient.delete(
    `/tasks/${taskId}/assignees/${userId}/`,
  )
}

export async function listTaskDependencies(
  taskId: string,
): Promise<TaskDependency[]> {
  const response = await apiClient.get<{
    results: TaskDependency[]
  }>(`/tasks/${taskId}/dependencies/`)
  return response.data.results
}

export async function addTaskDependency(
  taskId: string,
  dependsOnId: string,
): Promise<TaskDependency> {
  await ensureCsrfToken()
  const response = await apiClient.post<TaskDependency>(
    `/tasks/${taskId}/dependencies/`,
    { depends_on_id: dependsOnId },
  )
  return response.data
}

export async function removeTaskDependency(
  taskId: string,
  dependsOnId: string,
): Promise<void> {
  await ensureCsrfToken()
  await apiClient.delete(
    `/tasks/${taskId}/dependencies/${dependsOnId}/`,
  )
}

export async function listTaskSubtasks(
  taskId: string,
): Promise<Task[]> {
  const response = await apiClient.get<{
    results: Task[]
  }>(`/tasks/${taskId}/subtasks/`)
  return response.data.results
}

export async function createTaskSubtask(
  taskId: string,
  payload: {
    title: string
    description: string
    priority: Task['priority']
  },
): Promise<Task> {
  await ensureCsrfToken()
  const response = await apiClient.post<Task>(
    `/tasks/${taskId}/subtasks/`,
    payload,
  )
  return response.data
}
