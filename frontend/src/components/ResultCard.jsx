import { CheckCircle2, XCircle } from 'lucide-react'
import clsx from 'clsx'

const SOURCE_LABEL = { rag: 'From your document', web: 'Web-researched', gap: 'Gap analysis' }

export default function ResultCard({ result, index }) {
  const ok = result.is_correct
  return (
    <div className="card p-6 space-y-4">
      <div className="flex items-start justify-between gap-3">
        <div className="flex items-start gap-3">
          <span className="shrink-0 w-7 h-7 rounded-full bg-gray-100 text-gray-600 text-xs font-semibold flex items-center justify-center mt-0.5">
            {index + 1}
          </span>
          <div>
            <p className="text-sm font-medium text-gray-900 leading-relaxed">{result.question_text}</p>
            <div className="flex flex-wrap gap-2 mt-2">
              <span className="badge bg-gray-50 text-gray-500">{SOURCE_LABEL[result.source] || result.source}</span>
              <span className="badge bg-gray-50 text-gray-500">{result.difficulty}</span>
            </div>
          </div>
        </div>
        <div className={clsx('flex items-center gap-1.5 shrink-0 text-sm font-semibold',
          ok ? 'text-emerald-600' : 'text-red-500')}>
          {ok ? <CheckCircle2 className="w-4 h-4" /> : <XCircle className="w-4 h-4" />}
          {result.score}/{result.max_score}
        </div>
      </div>

      <div className="space-y-3 text-sm">
        <div>
          <p className="text-xs font-semibold text-gray-400 uppercase tracking-wide mb-1">Your answer</p>
          <p className="text-gray-700 whitespace-pre-wrap">{result.user_answer || <span className="text-gray-400 italic">No answer provided</span>}</p>
        </div>
        <div className="bg-emerald-50/60 rounded-lg p-3">
          <p className="text-xs font-semibold text-emerald-700 uppercase tracking-wide mb-1">Model answer</p>
          <p className="text-gray-700 whitespace-pre-wrap">{result.model_answer}</p>
        </div>
        <div className="bg-gray-50 rounded-lg p-3">
          <p className="text-xs font-semibold text-gray-500 uppercase tracking-wide mb-1">Feedback</p>
          <p className="text-gray-600">{result.feedback}</p>
        </div>
      </div>
    </div>
  )
}
