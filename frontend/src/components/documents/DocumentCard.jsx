import { useNavigate } from 'react-router-dom'
import { FileText, MessageSquare, ClipboardList, Trash2, Clock, CheckCircle2, Loader2, AlertCircle } from 'lucide-react'
import { formatDistanceToNow } from 'date-fns'
import clsx from 'clsx'

const STATUS = {
  processing: { label: 'Indexing…', icon: Loader2, color: 'text-amber-500', spin: true },
  ready:      { label: 'Ready',     icon: CheckCircle2, color: 'text-green-500', spin: false },
  failed:     { label: 'Failed',    icon: AlertCircle,  color: 'text-red-500',  spin: false },
}

export default function DocumentCard({ doc, onDelete }) {
  const navigate = useNavigate()
  const st = STATUS[doc.status] || STATUS.processing
  const Icon = st.icon

  return (
    <div className="card p-5 flex flex-col gap-4 hover:shadow-md transition-shadow duration-200 animate-fade-in">
      <div className="flex items-start gap-3">
        <div className="w-10 h-10 rounded-xl bg-brand-50 flex items-center justify-center shrink-0">
          <FileText className="w-5 h-5 text-brand-500" />
        </div>
        <div className="flex-1 min-w-0">
          <p className="text-sm font-semibold text-gray-900 truncate" title={doc.original_name}>
            {doc.original_name}
          </p>
          <div className="flex items-center gap-2 mt-1">
            <Icon className={clsx('w-3.5 h-3.5', st.color, st.spin && 'animate-spin')} />
            <span className={clsx('text-xs font-medium', st.color)}>{st.label}</span>
            <span className="text-gray-200">·</span>
            <span className="text-xs text-gray-400 flex items-center gap-1">
              <Clock className="w-3 h-3" />
              {formatDistanceToNow(new Date(doc.created_at), { addSuffix: true })}
            </span>
          </div>
        </div>
        <button
          onClick={(e) => { e.stopPropagation(); onDelete(doc.id) }}
          className="text-gray-300 hover:text-red-400 transition-colors p-1"
          title="Delete document"
        >
          <Trash2 className="w-4 h-4" />
        </button>
      </div>

      {doc.page_count && (
        <p className="text-xs text-gray-400">{doc.page_count} pages · {doc.chunk_count} chunks indexed</p>
      )}

      <div className="flex gap-2">
        <button
          onClick={() => navigate(`/chat/${doc.id}`)}
          disabled={doc.status !== 'ready'}
          className="btn-primary flex-1 justify-center text-xs py-2 disabled:opacity-40"
        >
          <MessageSquare className="w-3.5 h-3.5" />
          Ask questions
        </button>
        <button
          onClick={() => navigate(`/questionnaire/${doc.id}`)}
          disabled={doc.status !== 'ready'}
          className="btn-secondary flex-1 justify-center text-xs py-2 disabled:opacity-40"
        >
          <ClipboardList className="w-3.5 h-3.5" />
          Generate quiz
        </button>
      </div>
    </div>
  )
}
