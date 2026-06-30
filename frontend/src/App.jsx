import { Routes, Route, Navigate } from 'react-router-dom'
import { useAuthStore } from './store/authStore'

import LoginPage from './pages/Login'
import RegisterPage from './pages/Register'
import UploadPage from './pages/UploadPage'
import InterviewPage from './pages/InterviewPage'
import ResultsPage from './pages/ResultsPage'
import DashboardPage from './pages/DashboardPage'
import EmployerDashboard from './pages/EmployerDashboard'
import EmployerTestResults from './pages/EmployerTestResults'
import EmployerAttemptPage from './pages/EmployerAttemptPage'
import JoinPage from './pages/JoinPage'
import ProtectedRoute from './components/layout/ProtectedRoute'

// Role-aware landing: employers → their dashboard, candidates → practice/home
function RoleHome() {
  const user = useAuthStore((s) => s.user)
  if (user?.role === 'employer') return <Navigate to="/employer" replace />
  return <UploadPage />
}

export default function App() {
  const isAuthenticated = useAuthStore((s) => s.isAuthenticated)

  return (
    <Routes>
      {/* Public */}
      <Route path="/login" element={isAuthenticated ? <Navigate to="/" replace /> : <LoginPage />} />
      <Route path="/register" element={isAuthenticated ? <Navigate to="/" replace /> : <RegisterPage />} />
      {/* Share link: public so it can stash the token + bounce through login when needed */}
      <Route path="/join/:token" element={<JoinPage />} />

      {/* Protected */}
      <Route element={<ProtectedRoute />}>
        <Route path="/" element={<RoleHome />} />
        <Route path="/dashboard" element={<DashboardPage />} />
        <Route path="/join" element={<JoinPage />} />
        <Route path="/interview/:sessionId" element={<InterviewPage />} />
        <Route path="/results/:attemptId" element={<ResultsPage />} />
        {/* Employer */}
        <Route path="/employer" element={<EmployerDashboard />} />
        <Route path="/employer/tests/:sessionId/results" element={<EmployerTestResults />} />
        <Route path="/employer/attempts/:attemptId" element={<EmployerAttemptPage />} />
      </Route>

      {/* Fallback */}
      <Route path="*" element={<Navigate to={isAuthenticated ? '/' : '/login'} replace />} />
    </Routes>
  )
}
