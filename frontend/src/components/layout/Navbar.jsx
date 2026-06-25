import { useNavigate } from 'react-router-dom'
import { BrainCircuit, LogOut } from 'lucide-react'
import toast from 'react-hot-toast'
import { authApi } from '../../api/auth'
import { useAuthStore } from '../../store/authStore'

export default function Navbar() {
  const navigate = useNavigate()
  const user = useAuthStore((s) => s.user)
  const logout = useAuthStore((s) => s.logout)

  const handleLogout = async () => {
    try { await authApi.logout() } catch { /* ignore */ }
    logout()
    toast.success('Signed out')
    navigate('/login')
  }

  return (
    <nav className="fixed top-0 inset-x-0 h-14 bg-white border-b border-gray-100 z-40">
      <div className="max-w-5xl mx-auto h-full px-4 flex items-center justify-between">
        <button
          onClick={() => navigate('/')}
          className="flex items-center gap-2 text-gray-900 font-bold"
        >
          <div className="w-8 h-8 rounded-lg bg-brand-600 flex items-center justify-center">
            <BrainCircuit className="w-5 h-5 text-white" />
          </div>
          InterviewPrep
        </button>

        <div className="flex items-center gap-3">
          {user && <span className="text-sm text-gray-500 hidden sm:inline">{user.full_name}</span>}
          <button onClick={handleLogout} className="btn-ghost text-xs">
            <LogOut className="w-3.5 h-3.5" /> Sign out
          </button>
        </div>
      </div>
    </nav>
  )
}
