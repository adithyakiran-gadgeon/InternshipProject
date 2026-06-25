import ReactMarkdown from 'react-markdown'
import { Bot, User, Copy, Check } from 'lucide-react'
import { useState } from 'react'
import clsx from 'clsx'
import { formatDistanceToNow } from 'date-fns'

export function TypingIndicator() {
  return (
    <div className="flex items-start gap-3">
      <div className="w-7 h-7 rounded-full bg-brand-100 flex items-center justify-center shrink-0">
        <Bot className="w-4 h-4 text-brand-600" />
      </div>
      <div className="bg-white border border-gray-100 rounded-2xl rounded-tl-sm px-4 py-3 shadow-sm">
        <div className="flex gap-1 items-center h-5">
          <div className="typing-dot" />
          <div className="typing-dot" />
          <div className="typing-dot" />
        </div>
      </div>
    </div>
  )
}

export default function MessageBubble({ message }) {
  const isUser = message.role === 'user'
  const [copied, setCopied] = useState(false)

  const copy = () => {
    navigator.clipboard.writeText(message.content)
    setCopied(true)
    setTimeout(() => setCopied(false), 2000)
  }

  return (
    <div className={clsx('flex items-start gap-3 group', isUser && 'flex-row-reverse')}>
      {/* Avatar */}
      <div className={clsx(
        'w-7 h-7 rounded-full flex items-center justify-center shrink-0',
        isUser ? 'bg-brand-600' : 'bg-brand-100'
      )}>
        {isUser
          ? <User className="w-4 h-4 text-white" />
          : <Bot className="w-4 h-4 text-brand-600" />
        }
      </div>

      {/* Bubble */}
      <div className={clsx(
        'relative max-w-[80%] rounded-2xl px-4 py-3 text-sm leading-relaxed shadow-sm',
        isUser
          ? 'bg-brand-600 text-white rounded-tr-sm'
          : 'bg-white border border-gray-100 text-gray-800 rounded-tl-sm'
      )}>
        {isUser ? (
          <p className="whitespace-pre-wrap">{message.content}</p>
        ) : (
          <div className="prose-chat">
            <ReactMarkdown>{message.content}</ReactMarkdown>
          </div>
        )}

        {/* Copy button (assistant only) */}
        {!isUser && (
          <button
            onClick={copy}
            className="absolute -bottom-6 right-0 opacity-0 group-hover:opacity-100 transition-opacity
                       flex items-center gap-1 text-xs text-gray-400 hover:text-gray-600"
          >
            {copied ? <Check className="w-3 h-3 text-green-500" /> : <Copy className="w-3 h-3" />}
            {copied ? 'Copied' : 'Copy'}
          </button>
        )}
      </div>
    </div>
  )
}
