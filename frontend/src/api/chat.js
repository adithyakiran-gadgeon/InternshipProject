import api from './axios'
import { useAuthStore } from '../store/authStore'

export const chatApi = {
  // Sessions — backend expects document_ids as array
  createSession: (documentIds, title) =>
    api.post('/chat/sessions', {
      document_ids: Array.isArray(documentIds) ? documentIds : [documentIds],
      title,
    }),
  listSessions: () => api.get('/chat/sessions'),
  renameSession: (sessionId, title) =>
    api.patch(`/chat/sessions/${sessionId}`, { title }),
  deleteSession: (sessionId) => api.delete(`/chat/sessions/${sessionId}`),

  // Messages
  getMessages: (sessionId) => api.get(`/chat/sessions/${sessionId}/messages`),

  // Streaming ask — backend endpoint is POST /chat/sessions/{id}/ask with { question }
  streamAsk: (sessionId, question) => {
    const token = useAuthStore.getState().accessToken
    return fetch(`/api/v1/chat/sessions/${sessionId}/ask`, {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
        Authorization: `Bearer ${token}`,
      },
      body: JSON.stringify({ question }),
    })
  },
}
