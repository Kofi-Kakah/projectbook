import axios from 'axios'

import { useAuthStore } from '../stores/authStore'

const apiBaseUrl = import.meta.env.VITE_API_URL ?? 'http://localhost:8000/api/v1'

function getCsrfToken(): string | undefined {
  const match = document.cookie.match(/(?:^|; )csrftoken=([^;]*)/)
  return match ? decodeURIComponent(match[1]) : undefined
}

export const apiClient = axios.create({
  baseURL: apiBaseUrl,
  withCredentials: true,
  headers: {
    'Content-Type': 'application/json',
  },
})

apiClient.interceptors.request.use((config) => {
  const accessToken = useAuthStore.getState().accessToken

  if (accessToken) {
    config.headers.Authorization = `Bearer ${accessToken}`
  }

  const csrfToken = getCsrfToken()
  if (csrfToken && config.method && ['post', 'put', 'patch', 'delete'].includes(config.method.toLowerCase())) {
    config.headers['X-CSRFToken'] = csrfToken
  }

  return config
})

let isRefreshing = false
let refreshQueue: Array<{
  resolve: (token: string) => void
  reject: (error: unknown) => void
}> = []

apiClient.interceptors.response.use(
  (response) => response,
  async (error) => {
    const originalRequest = error.config
    if (
      error.response?.status !== 401 ||
      originalRequest._retry ||
      originalRequest.url?.includes('/auth/token/refresh/')
    ) {
      return Promise.reject(error)
    }

    if (isRefreshing) {
      return new Promise<string>((resolve, reject) => {
        refreshQueue.push({ resolve, reject })
      })
        .then((access) => {
          originalRequest.headers.Authorization = `Bearer ${access}`
          return apiClient(originalRequest)
        })
        .catch((refreshError) => Promise.reject(refreshError))
    }

    originalRequest._retry = true
    isRefreshing = true

    try {
      const response = await axios.post<{ access: string }>(
        `${apiBaseUrl}/auth/token/refresh/`,
        {},
        {
          withCredentials: true,
          headers: getCsrfToken()
            ? { 'X-CSRFToken': getCsrfToken() }
            : undefined,
        },
      )
      const access = response.data.access
      useAuthStore.setState({ accessToken: access })
      refreshQueue.forEach(({ resolve }) => resolve(access))
      refreshQueue = []
      originalRequest.headers.Authorization = `Bearer ${access}`
      return apiClient(originalRequest)
    } catch (refreshError) {
      refreshQueue.forEach(({ reject }) => reject(refreshError))
      refreshQueue = []
      useAuthStore.getState().clearSession()
      window.location.href = '/login'
      return Promise.reject(refreshError)
    } finally {
      isRefreshing = false
    }
  },
)
