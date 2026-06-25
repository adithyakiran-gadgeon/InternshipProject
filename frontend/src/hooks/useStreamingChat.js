import { useState, useCallback } from 'react'
import { chatApi } from '../api/chat'
import { useChatStore } from '../store/chatStore'
import { useAuthStore } from '../store/authStore'
import toast from 'react-hot-toast'

export function useStreamingChat(sessionId) {
  const [isStreaming, setIsStreaming] = useState(false)
  const { appendMessage, updateLastAssistantMessage } = useChatStore()
  const accessToken = useAuthStore((s) => s.accessToken)

  const sendMessage = useCallback(
    async (content) => {
      if (!content.trim() || !sessionId || isStreaming) return

      // Optimistic user bubble
      appendMessage(sessionId, {
        id:         `u-${Date.now()}`,
        role:       'user',
        content,
        created_at: new Date().toISOString(),
      })

      // Placeholder assistant bubble
      appendMessage(sessionId, {
        id:         `a-${Date.now()}`,
        role:       'assistant',
        content:    '',
        created_at: new Date().toISOString(),
      })

      setIsStreaming(true)
      let accumulated = ''

      try {
        const res = await chatApi.streamAsk(sessionId, content)
        if (!res.ok) {
          const err = await res.json().catch(() => ({}))
          throw new Error(err.detail || 'Stream request failed')
        }

        const reader  = res.body.getReader()
        const decoder = new TextDecoder()

        while (true) {
          const { done, value } = await reader.read()
          if (done) break

          const raw = decoder.decode(value, { stream: true })
          for (const line of raw.split('\n')) {
            if (!line.startsWith('data: ')) continue
            try {
              const parsed = JSON.parse(line.slice(6))
              if (parsed.token) {
                accumulated += parsed.token
                updateLastAssistantMessage(sessionId, accumulated)
              }
            } catch { /* partial chunk */ }
          }
        }
      } catch (err) {
        const msg = err.message || 'Something went wrong. Please try again.'
        updateLastAssistantMessage(sessionId, `⚠️ ${msg}`)
        toast.error(msg)
      } finally {
        setIsStreaming(false)
      }
    },
    [sessionId, isStreaming, accessToken, appendMessage, updateLastAssistantMessage]
  )

  return { sendMessage, isStreaming }
}
