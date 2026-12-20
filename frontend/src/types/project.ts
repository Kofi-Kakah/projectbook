export type ProjectStatus =
  | 'planning'
  | 'active'
  | 'on_hold'
  | 'completed'
  | 'cancelled'

export type ProjectPriority =
  | 'low'
  | 'medium'
  | 'high'
  | 'urgent'

export interface Project {
  id: string
  organization: string
  name: string
  key: string
  description: string
  status: ProjectStatus
  priority: ProjectPriority
  start_date: string | null
  deadline: string | null
  project_manager: string | null
  created_by: string
  progress_percentage: number
  archived_at: string | null
  created_at: string
  updated_at: string
}

export interface ProjectCreatePayload {
  organization_id: string
  name: string
  key?: string
  description: string
  status: ProjectStatus
  priority: ProjectPriority
  start_date: string | null
  deadline: string | null
  project_manager_id: string | null
}

export interface ProjectUpdatePayload {
  name?: string
  description?: string
  status?: ProjectStatus
  priority?: ProjectPriority
  start_date?: string | null
  deadline?: string | null
  project_manager_id?: string | null
  progress_percentage?: number
}

export interface ProjectActivity {
  id: string
  actor: string | null
  action: string
  changes: Record<string, unknown>
  created_at: string
}

export type TaskStatus =
  | 'todo'
  | 'in_progress'
  | 'in_review'
  | 'completed'

export type TaskPriority =
  | 'low'
  | 'medium'
  | 'high'
  | 'urgent'

export interface Task {
  id: string
  project: string
  parent_task: string | null
  title: string
  key: string
  description: string
  status: TaskStatus
  position: number
  priority: TaskPriority
  start_date: string | null
  due_date: string | null
  labels: string[]
  assignees: Array<{
    user: string
    username: string
  }>
  created_by: string
  created_at: string
  updated_at: string
}

export interface TaskCreatePayload {
  project_id: string
  title: string
  description: string
  status: TaskStatus
  priority: TaskPriority
  start_date: string | null
  due_date: string | null
  labels: string[]
}

export interface TaskUpdatePayload {
  title?: string
  description?: string
  status?: TaskStatus
  priority?: TaskPriority
  start_date?: string | null
  due_date?: string | null
  labels?: string[]
}

export interface TaskActivity {
  id: string
  actor: string | null
  action: string
  changes: Record<string, unknown>
  created_at: string
}

export interface TaskAssignee {
  id: string
  task: string
  user: string
  user_email: string
  username: string
  assigned_by: string | null
  created_at: string
  updated_at: string
}

export interface TaskDependency {
  id: string
  task: string
  depends_on: string
  created_at: string
  updated_at: string
}

export type ProjectMemberRole =
  | 'project_manager'
  | 'member'
  | 'guest'

export interface ProjectMember {
  id: string
  project: string
  user: string
  user_email: string
  username: string
  role: ProjectMemberRole
  created_at: string
  updated_at: string
}
