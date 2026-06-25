import { useState, useEffect } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import { LogOut, FileText, LayoutDashboard, User, Database } from 'lucide-react'
import toast from 'react-hot-toast'
import { useAuthStore } from '../../store/authStore'
import { authApi } from '../../api/auth'
import { settingsApi } from '../../api/settings'

export default function Navbar() {
  const { user, logout } = useAuthStore()
  const navigate = useNavigate()
  const [storageMode, setStorageMode] = useState('local')

  useEffect(() => {
    settingsApi.getStorageMode()
      .then(res => setStorageMode(res.data.mode))
      .catch(() => {})
  }, [])

  const handleLogout = async () => {
    try {
      await authApi.logout()
    } catch (_) {}
    logout()
    navigate('/login')
    toast.success('Signed out successfully')
  }

  const toggleMode = async () => {
    const newMode = storageMode === 'local' ? 's3' : 'local'
    try {
      await settingsApi.setStorageMode(newMode)
      setStorageMode(newMode)
      toast.success(
        newMode === 'local'
          ? 'Switched to Local mode (FAISS + filesystem)'
          : 'Switched to S3 mode (AWS S3 + OpenSearch)'
      )
    } catch {
      toast.error('Failed to switch storage mode')
    }
  }

  return (
    <header className="fixed top-0 inset-x-0 z-30 h-14 bg-white border-b border-gray-100 flex items-center px-4 gap-3">
      <Link to="/dashboard" className="flex items-center gap-2 font-semibold text-gray-900 mr-4">
        <div className="w-7 h-7 rounded-lg bg-brand-600 flex items-center justify-center">
          <FileText className="w-4 h-4 text-white" />
        </div>
        <span className="text-sm">DocQA</span>
      </Link>

      <nav className="flex items-center gap-1 flex-1">
        <Link to="/dashboard" className="btn-ghost text-xs">
          <LayoutDashboard className="w-4 h-4" />
          Dashboard
        </Link>
      </nav>

      <div className="flex items-center gap-2">
        <button
          onClick={toggleMode}
          title={`Storage: ${storageMode === 'local' ? 'Local (FAISS + filesystem)' : 'AWS S3 + OpenSearch'} — click to toggle`}
          className={`flex items-center gap-1.5 px-2.5 py-1 rounded-full text-xs font-medium border transition-colors ${
            storageMode === 'local'
              ? 'bg-emerald-50 text-emerald-700 border-emerald-200 hover:bg-emerald-100'
              : 'bg-blue-50 text-blue-700 border-blue-200 hover:bg-blue-100'
          }`}
        >
          <Database className="w-3 h-3" />
          {storageMode === 'local' ? 'Local' : 'S3'}
        </button>

        <div className="flex items-center gap-2 px-3 py-1.5 rounded-lg bg-gray-50 border border-gray-100">
          <div className="w-6 h-6 rounded-full bg-brand-100 flex items-center justify-center">
            <User className="w-3.5 h-3.5 text-brand-600" />
          </div>
          <span className="text-xs font-medium text-gray-700 max-w-[120px] truncate">
            {user?.full_name || user?.email}
          </span>
        </div>
        <button onClick={handleLogout} className="btn-ghost text-xs text-gray-400 hover:text-red-500">
          <LogOut className="w-4 h-4" />
        </button>
      </div>
    </header>
  )
}
