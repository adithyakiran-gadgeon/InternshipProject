import { useEffect } from 'react'
import { useParams } from 'react-router-dom'
import toast from 'react-hot-toast'
import Navbar from '../components/layout/Navbar'
import ChatSidebar from '../components/chat/ChatSidebar'
import ChatWindow from '../components/chat/ChatWindow'
import { documentsApi } from '../api/documents'
import { chatApi } from '../api/chat'
import { useChatStore } from '../store/chatStore'
import { useState } from 'react'

export default function ChatPage() {
  const { documentId } = useParams()
  const [doc, setDoc] = useState(null)
  const { sessions, activeSessionId, setSessions, setActiveSession } = useChatStore()

  useEffect(() => {
    documentsApi.get(documentId)
      .then((r) => setDoc(r.data))
      .catch(() => toast.error('Document not found'))

    chatApi.listSessions()
      .then((r) => {
        // filter to sessions that include this document
        const filtered = r.data.filter((s) => s.document_ids?.includes(documentId))
        setSessions(filtered)
        if (filtered.length > 0 && !activeSessionId) {
          setActiveSession(filtered[0].id)
        }
      })
      .catch(() => toast.error('Failed to load sessions'))
  }, [documentId])

  return (
    <div className="min-h-screen flex flex-col bg-gray-50">
      <Navbar />
      <div className="flex flex-1 pt-14 h-[calc(100vh-3.5rem)]">
        <ChatSidebar
          documentId={documentId}
          documentName={doc?.original_name || 'Loading…'}
        />
        <div className="flex-1 flex flex-col bg-gray-50 min-w-0">
          <ChatWindow sessionId={activeSessionId} />
        </div>
      </div>
    </div>
  )
}
