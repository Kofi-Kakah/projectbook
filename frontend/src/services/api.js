import axios from 'axios'

// Create axios instance
const api = axios.create({
  baseURL: import.meta.env.VITE_API_URL || 'http://localhost:8000/api/v1',
  headers: {
    'Content-Type': 'application/json',
  },
  withCredentials: true, // Important for HttpOnly cookies
})

// Request interceptor - add auth token if available
api.interceptors.request.use(
  (config) => {
    const accessToken = localStorage.getItem('access_token')
    if (accessToken) {
      config.headers.Authorization = `Bearer ${accessToken}`
    }
    return config
  },
  (error) => Promise.reject(error)
)

// Response interceptor - handle token refresh
let isRefreshing = false
let failedQueue = []

const processQueue = (error, token = null) => {
  failedQueue.forEach((prom) => {
    if (error) {
      prom.reject(error)
    } else {
      prom.resolve(token)
    }
  })
  failedQueue = []
}

api.interceptors.response.use(
  (response) => response,
  async (error) => {
    const originalRequest = error.config

    // If 401 and not already retrying
    if (error.response?.status === 401 && !originalRequest._retry) {
      // If it's a refresh token endpoint, don't try to refresh again
      if (originalRequest.url?.includes('/token/refresh/')) {
        // Clear tokens and redirect to login
        localStorage.removeItem('access_token')
        localStorage.removeItem('refresh_token')
        window.location.href = '/login'
        return Promise.reject(error)
      }

      if (isRefreshing) {
        // Queue the request
        return new Promise((resolve, reject) => {
          failedQueue.push({ resolve, reject })
        })
          .then((token) => {
            originalRequest.headers.Authorization = `Bearer ${token}`
            return api(originalRequest)
          })
          .catch((err) => Promise.reject(err))
      }

      originalRequest._retry = true
      isRefreshing = true

      try {
        // Try to refresh the token
        const refreshToken = localStorage.getItem('refresh_token')
        if (!refreshToken) {
          throw new Error('No refresh token available')
        }

        const response = await axios.post(
          `${api.defaults.baseURL}/auth/token/refresh/`,
          { refresh: refreshToken },
          { withCredentials: true }
        )

        const { access } = response.data
        localStorage.setItem('access_token', access)
        api.defaults.headers.common.Authorization = `Bearer ${access}`

        processQueue(null, access)
        return api(originalRequest)
      } catch (refreshError) {
        processQueue(refreshError, null)
        localStorage.removeItem('access_token')
        localStorage.removeItem('refresh_token')
        window.location.href = '/login'
        return Promise.reject(refreshError)
      } finally {
        isRefreshing = false
      }
    }

    return Promise.reject(error)
  }
)

// Auth API
export const authApi = {
  register: (data) => api.post('/auth/register/', data),
  login: (data) => api.post('/auth/login/', data),
  logout: () => api.post('/auth/logout/'),
  me: () => api.get('/auth/me/'),
  verifyEmail: (token) => api.post('/auth/verify-email/', { token }),
  requestPasswordReset: (email) => api.post('/auth/password/reset/', { email }),
  confirmPasswordReset: (data) => api.post('/auth/password/reset/confirm/', data),
  changePassword: (data) => api.post('/auth/password/change/', data),
}

// Organizations API
export const organizationsApi = {
  list: () => api.get('/organizations/'),
  create: (data) => api.post('/organizations/', data),
  retrieve: (id) => api.get(`/organizations/${id}/`),
  update: (id, data) => api.patch(`/organizations/${id}/`, data),
  delete: (id) => api.delete(`/organizations/${id}/`),
  members: (id) => api.get(`/organizations/${id}/members/`),
  invite: (id, data) => api.post(`/organizations/${id}/invite/`, data),
  removeMember: (id, userId) => api.delete(`/organizations/${id}/members/${userId}/`),
  updateMemberRole: (id, userId, role) => api.patch(`/organizations/${id}/members/${userId}/`, { role }),
  transferOwnership: (id, userId) => api.post(`/organizations/${id}/transfer-ownership/`, { user_id: userId }),
}

// Projects API
export const projectsApi = {
  list: (params) => api.get('/projects/', { params }),
  create: (data) => api.post('/projects/', data),
  retrieve: (id) => api.get(`/projects/${id}/`),
  update: (id, data) => api.patch(`/projects/${id}/`, data),
  delete: (id) => api.delete(`/projects/${id}/`),
  archive: (id) => api.post(`/projects/${id}/archive/`),
  restore: (id) => api.post(`/projects/${id}/restore/`),
  members: (id) => api.get(`/projects/${id}/members/`),
  addMember: (id, data) => api.post(`/projects/${id}/members/`, data),
  removeMember: (id, userId) => api.delete(`/projects/${id}/members/${userId}/`),
}

// Tasks API
export const tasksApi = {
  list: (params) => api.get('/tasks/', { params }),
  create: (data) => api.post('/tasks/', data),
  retrieve: (id) => api.get(`/tasks/${id}/`),
  update: (id, data) => api.patch(`/tasks/${id}/`, data),
  delete: (id) => api.delete(`/tasks/${id}/`),
  updateStatus: (id, status) => api.patch(`/tasks/${id}/`, { status }),
  reorder: (data) => api.post('/tasks/reorder/', data),
}

// Files API
export const filesApi = {
  list: (params) => api.get('/files/', { params }),
  upload: (formData) => api.post('/files/upload/', formData, {
    headers: { 'Content-Type': 'multipart/form-data' },
  }),
  retrieve: (id) => api.get(`/files/${id}/`),
  update: (id, data) => api.patch(`/files/${id}/`, data),
  delete: (id) => api.delete(`/files/${id}/`),
  download: (id) => api.get(`/files/${id}/download/`, { responseType: 'blob' }),
  preview: (id) => api.get(`/files/${id}/preview/`),
}

// Notifications API
export const notificationsApi = {
  list: (params) => api.get('/notifications/', { params }),
  markRead: (id) => api.post(`/notifications/${id}/read/`),
  markAllRead: () => api.post('/notifications/read-all/'),
  unreadCount: () => api.get('/notifications/unread-count/'),
}

// Analytics API
export const analyticsApi = {
  dashboard: () => api.get('/analytics/dashboard/'),
  projects: () => api.get('/analytics/projects/'),
  tasks: () => api.get('/analytics/tasks/'),
  members: () => api.get('/analytics/members/'),
}

export default api