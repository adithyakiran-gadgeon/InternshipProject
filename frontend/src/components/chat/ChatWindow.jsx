import { useEffect, useRef, useState, useCallback } from 'react'
import { Send, Bot, Loader2 } from 'lucide-react'
import toast from 'react-hot-toast'
import MessageBubble, { TypingIndicator } from './MessageBubble'
import { chatApi } from '../../api/chat'
import { useChatStore } from '../../store/chatStore'

const SUGGESTED = [
  'Summarize this document in 3 bullet points',
  'What are the key concepts covered?',
  'List the main conclusions or findings',
  'Explain the most important section',
]

export default function ChatWindow({ sessionId }) {
  const bottomRef = useRef(null)
  const inputRef = useRef(null)
  const [input, setInput] = useState('')
  const [isTyping, setIsTyping] = useState(false)

  // accessToken is read inside chatApi.streamAsk via the store
  const { messages, setMessages, appendMessage, updateLastAssistantMessage } = useChatStore()
  const sessionMessages = messages[sessionId] || []

  // Load history when session changes
  useEffect(() => {
    if (!sessionId) return
    chatApi.getMessages(sessionId)
      .then((res) => setMessages(sessionId, res.data))
      .catch(() => toast.error('Failed to load messages'))
  }, [sessionId])

  // Scroll to bottom on new messages
  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: 'smooth' })
  }, [sessionMessages, isTyping])

  const send = useCallback(async (text) => {
    const content = (text || input).trim()
    if (!content || !sessionId || isTyping) return
    setInput('')

    // Optimistic user message
    appendMessage(sessionId, { id: Date.now(), role: 'user', content, created_at: new Date().toISOString() })

    // Placeholder for assistant
    const placeholderId = Date.now() + 1
    appendMessage(sessionId, { id: placeholderId, role: 'assistant', content: '', created_at: new Date().toISOString() })
    setIsTyping(true)

    try {
      const res = await chatApi.streamAsk(sessionId, content)
      if (!res.ok) throw new Error('Stream failed')

      const reader = res.body.getReader()
      const decoder = new TextDecoder()
      let accumulated = ''

      while (true) {
        const { done, value } = await reader.read()
        if (done) break
        const chunk = decoder.decode(value, { stream: true })
        // Backend sends SSE: data: {"token": "..."} or data: {"done": true, ...}
        chunk.split('\n').forEach((line) => {
          if (!line.startsWith('data: ')) return
          try {
            const parsed = JSON.parse(line.slice(6))
            if (parsed.token) {
              accumulated += parsed.token
              updateLastAssistantMessage(sessionId, accumulated)
            }
          } catch { /* partial chunk, ignore */ }
        })
      }
    } catch (err) {
      updateLastAssistantMessage(sessionId, 'Sorry, something went wrong. Please try again.')
      toast.error('Failed to get response')
    } finally {
      setIsTyping(false)
      inputRef.current?.focus()
    }
  }, [input, sessionId, isTyping, appendMessage, updateLastAssistantMessage])

  const handleKey = (e) => {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault()
      send()
    }
  }

  if (!sessionId) {
    return (
      <div className="flex-1 flex items-center justify-center text-center p-8">
        <div>
          <div className="w-14 h-14 rounded-2xl bg-brand-50 flex items-center justify-center mx-auto mb-4">
            <Bot className="w-7 h-7 text-brand-400" />
          </div>
          <h3 className="font-semibold text-gray-700 mb-1">No conversation selected</h3>
          <p className="text-sm text-gray-400">Create a new conversation from the sidebar</p>
        </div>
      </div>
    )
  }

  return (
    <div className="flex-1 flex flex-col min-h-0">
      {/* Messages */}
      <div className="flex-1 overflow-y-auto px-6 py-6 space-y-6">
        {sessionMessages.length === 0 && !isTyping && (
          <div className="flex flex-col items-center text-center pt-8">
            <div className="w-12 h-12 rounded-2xl bg-brand-50 flex items-center justify-center mb-3">
              <Bot className="w-6 h-6 text-brand-400" />
            </div>
            <p className="text-sm font-medium text-gray-700 mb-1">What would you like to know?</p>
            <p className="text-xs text-gray-400 mb-6">Ask anything about this document</p>
            <div className="grid grid-cols-1 sm:grid-cols-2 gap-2 w-full max-w-lg">
              {SUGGESTED.map((s) => (
                <button
                  key={s}
                  onClick={() => send(s)}
                  className="text-left text-xs px-3 py-2.5 rounded-lg border border-gray-200
                             text-gray-600 hover:bg-brand-50 hover:border-brand-200 hover:text-brand-700
                             transition-all duration-150"
                >
                  {s}
                </button>
              ))}
            </div>
          </div>
        )}

        {sessionMessages.map((msg) => (
          msg.content === '' && msg.role === 'assistant' && isTyping
            ? <TypingIndicator key={msg.id} />
            : msg.content && <MessageBubble key={msg.id} message={msg} />
        ))}

        <div ref={bottomRef} />
      </div>

      {/* Input */}
      <div className="border-t border-gray-100 px-4 py-4 bg-white">
        <div className="flex items-end gap-3 max-w-3xl mx-auto">
          <textarea
            ref={inputRef}
            rows={1}
            value={input}
            onChange={(e) => {
              setInput(e.target.value)
              e.target.style.height = 'auto'
              e.target.style.height = Math.min(e.target.scrollHeight, 160) + 'px'
            }}
            onKeyDown={handleKey}
            placeholder="Ask a question… (Enter to send, Shift+Enter for newline)"
            disabled={isTyping}
            className="input flex-1 resize-none min-h-[40px] max-h-40 py-2.5 pr-3
                       disabled:bg-gray-50 disabled:cursor-not-allowed"
            style={{ overflow: 'hidden' }}
          />
          <button
            onClick={() => send()}
            disabled={!input.trim() || isTyping}
            className="btn-primary py-2.5 px-3 shrink-0 self-end"
          >
            {isTyping
              ? <Loader2 className="w-4 h-4 animate-spin" />
              : <Send className="w-4 h-4" />
            }
          </button>
        </div>
        <p className="text-center text-xs text-gray-300 mt-2">
          Answers are grounded in your document · Always verify important information
        </p>
      </div>
    </div>
  )
}
