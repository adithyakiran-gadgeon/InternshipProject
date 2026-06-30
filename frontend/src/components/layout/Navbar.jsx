import { useState, useEffect } from 'react'
import { useNavigate } from 'react-router-dom'
import { BrainCircuit, LogOut, Database, Cloud, Boxes } from 'lucide-react'
import toast from 'react-hot-toast'
import { authApi } from '../../api/auth'
import { settingsApi } from '../../api/settings'
import { useAuthStore } from '../../store/authStore'

// Cycle order + display config for the vector-store toggle
const STORE_ORDER = ['faiss', 'chroma', 's3']
const STORE_META = {
  faiss:  { label: 'FAISS',      cls: 'bg-green-50 text-green-700 border-green-200 hover:bg-green-100',   toast: 'FAISS (local)' },
  chroma: { label: 'Chroma',     cls: 'bg-purple-50 text-purple-700 border-purple-200 hover:bg-purple-100', toast: 'ChromaDB' },
  s3:     { label: 'S3 Vectors', cls: 'bg-blue-50 text-blue-700 border-blue-200 hover:bg-blue-100',       toast: 'Amazon S3 Vectors' },
}

export default function Navbar() {
  const navigate = useNavigate()
  const user = useAuthStore((s) => s.user)
  const logout = useAuthStore((s) => s.logout)

  const [vectorStore, setVectorStore] = useState(null)
  const [busy, setBusy] = useState(false)

  useEffect(() => {
    settingsApi.getVectorStore()
      .then((r) => setVectorStore(r.data.mode))
      .catch(() => {})
  }, [])

  const toggleStore = async () => {
    if (busy || !vectorStore) return
    const idx = STORE_ORDER.indexOf(vectorStore)
    const next = STORE_ORDER[(idx + 1) % STORE_ORDER.length]
    setBusy(true)
    try {
      const r = await settingsApi.setVectorStore(next)
      setVectorStore(r.data.mode)
      toast.success(`Vector store: ${STORE_META[r.data.mode]?.toast || r.data.mode}`)
    } catch (err) {
      toast.error(err.response?.data?.detail || 'Could not switch vector store')
    } finally {
      setBusy(false)
    }
  }

  const meta = STORE_META[vectorStore] || {}
  const StoreIcon = vectorStore === 's3' ? Cloud : vectorStore === 'chroma' ? Boxes : Database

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
          {user?.role === 'employer' ? (
            <button onClick={() => navigate('/employer')} className="btn-ghost text-xs hidden sm:inline-flex">
              My tests
            </button>
          ) : (
            <>
              <button onClick={() => navigate('/')} className="btn-ghost text-xs hidden sm:inline-flex">
                Practice
              </button>
              <button onClick={() => navigate('/join')} className="btn-ghost text-xs hidden sm:inline-flex">
                Take a test
              </button>
              <button onClick={() => navigate('/dashboard')} className="btn-ghost text-xs hidden sm:inline-flex">
                Dashboard
              </button>
            </>
          )}
          {vectorStore && (
            <button
              onClick={toggleStore}
              disabled={busy}
              title="Switch vector store (affects new uploads)"
              className={`flex items-center gap-1.5 px-2.5 py-1 rounded-full text-xs font-medium border transition-colors disabled:opacity-50 ${meta.cls || ''}`}
            >
              <StoreIcon className="w-3.5 h-3.5" />
              {meta.label || vectorStore}
            </button>
          )}
          {user && <span className="text-sm text-gray-500 hidden sm:inline">{user.full_name}</span>}
          <button onClick={handleLogout} className="btn-ghost text-xs">
            <LogOut className="w-3.5 h-3.5" /> Sign out
          </button>
        </div>
      </div>
    </nav>
  )
}
