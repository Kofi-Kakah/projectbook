import {
  BrowserRouter,
  Navigate,
  Route,
  Routes,
} from 'react-router-dom'

import { AuthPage } from './features/auth/AuthPage'
import { useAuthStore } from './stores/authStore'
import './App.css'

function AuthenticatedHome() {
  const user = useAuthStore((state) => state.user)
  const clearSession = useAuthStore((state) => state.clearSession)

  if (!user) {
    return <Navigate to="/login" replace />
  }

  return (
    <main className="auth-shell">
      <section className="auth-card glass-panel">
        <p className="auth-kicker">Authentication complete</p>
        <h1>Welcome, {user.username}</h1>
        <p className="auth-subtitle">{user.email}</p>
        <button
          className="btn btn-secondary"
          type="button"
          onClick={clearSession}
        >
          Clear session
        </button>
      </section>
    </main>
  )
}

function App() {
  return (
    <BrowserRouter>
      <Routes>
        <Route path="/" element={<AuthenticatedHome />} />
        <Route path="/login" element={<AuthPage mode="login" />} />
        <Route path="/register" element={<AuthPage mode="register" />} />
        <Route path="*" element={<Navigate to="/login" replace />} />
      </Routes>
    </BrowserRouter>
  )
}

export default App
