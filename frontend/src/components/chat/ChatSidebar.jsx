import { useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { Plus, MessageSquare, Trash2, Pencil, Check, X, ChevronLeft } from 'lucide-react'
import { formatDistanceToNow } from 'date-fns'
import toast from 'react-hot-toast'
import { chatApi } from '../../api/chat'
import { useChatStore } from '../../store/chatStore'
import clsx from 'clsx'

export default function ChatSidebar({ documentId, documentName }) {
  const navigate = useNavigate()
  const { sessions, activeSessionId, setActiveSession, removeSession, updateSessionTitle, addSession } =
    useChatStore()

  const [editingId, setEditingId] = useState(null)
  const [editTitle, setEditTitle] = useState('')

  const createSession = async () => {
    try {
      const res = await chatApi.createSession(documentId, 'New conversation')
      addSession(res.data)
      setActiveSession(res.data.id)
    } catch {
      toast.error('Could not create session')
    }
  }

  const deleteSession = async (e, id) => {
    e.stopPropagation()
    try {
      await chatApi.deleteSession(id)
      removeSession(id)
    } catch {
      toast.error('Could not delete session')
    }
  }

  const startEdit = (e, sess) => {
    e.stopPropagation()
    setEditingId(sess.id)
    setEditTitle(sess.title)
  }

  const saveEdit = async (e, id) => {
    e.stopPropagation()
    try {
      await chatApi.renameSession(id, editTitle)
      updateSessionTitle(id, editTitle)
    } catch {
      toast.error('Could not rename session')
    }
    setEditingId(null)
  }

  return (
    <aside className="w-64 shrink-0 flex flex-col border-r border-gray-100 bg-white h-full">
      {/* Back + doc name */}
      <div className="px-4 py-3 border-b border-gray-100">
        <button
          onClick={() => navigate('/dashboard')}
          className="flex items-center gap-1 text-xs text-gray-400 hover:text-brand-600 mb-2"
        >
          <ChevronLeft className="w-3.5 h-3.5" /> Dashboard
        </button>
        <p className="text-xs font-semibold text-gray-700 truncate" title={documentName}>
          {documentName}
        </p>
      </div>

      {/* New session */}
      <div className="px-3 py-2 border-b border-gray-50">
        <button onClick={createSession} className="btn-primary w-full justify-center text-xs py-2">
          <Plus className="w-3.5 h-3.5" /> New conversation
        </button>
      </div>

      {/* Session list */}
      <div className="flex-1 overflow-y-auto py-2 px-2 space-y-0.5">
        {sessions.length === 0 && (
          <p className="text-xs text-gray-400 text-center mt-8 px-4">
            No conversations yet. Start one above.
          </p>
        )}
        {sessions.map((sess) => (
          <div
            key={sess.id}
            onClick={() => setActiveSession(sess.id)}
            className={clsx(
              'group flex items-center gap-2 px-3 py-2 rounded-lg cursor-pointer transition-colors',
              activeSessionId === sess.id
                ? 'bg-brand-50 text-brand-700'
                : 'text-gray-600 hover:bg-gray-50'
            )}
          >
            <MessageSquare className="w-3.5 h-3.5 shrink-0 opacity-60" />
            {editingId === sess.id ? (
              <input
                className="flex-1 text-xs border border-brand-300 rounded px-1.5 py-0.5 focus:outline-none"
                value={editTitle}
                onChange={(e) => setEditTitle(e.target.value)}
                onKeyDown={(e) => e.key === 'Enter' && saveEdit(e, sess.id)}
                autoFocus
                onClick={(e) => e.stopPropagation()}
              />
            ) : (
              <span className="flex-1 text-xs truncate">{sess.title}</span>
            )}

            <div className="flex items-center gap-1 opacity-0 group-hover:opacity-100 transition-opacity shrink-0">
              {editingId === sess.id ? (
                <>
                  <button onClick={(e) => saveEdit(e, sess.id)} className="text-green-500 hover:text-green-600">
                    <Check className="w-3 h-3" />
                  </button>
                  <button onClick={(e) => { e.stopPropagation(); setEditingId(null) }} className="text-gray-400">
                    <X className="w-3 h-3" />
                  </button>
                </>
              ) : (
                <>
                  <button onClick={(e) => startEdit(e, sess)} className="text-gray-400 hover:text-gray-600">
                    <Pencil className="w-3 h-3" />
                  </button>
                  <button onClick={(e) => deleteSession(e, sess.id)} className="text-gray-400 hover:text-red-400">
                    <Trash2 className="w-3 h-3" />
                  </button>
                </>
              )}
            </div>
          </div>
        ))}
      </div>

      {/* Bottom metadata */}
      {sessions.length > 0 && (
        <div className="px-4 py-3 border-t border-gray-100">
          <p className="text-xs text-gray-400">
            {sessions.length} conversation{sessions.length !== 1 ? 's' : ''}
          </p>
        </div>
      )}
    </aside>
  )
}
