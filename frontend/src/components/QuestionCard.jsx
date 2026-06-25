import clsx from 'clsx'

const SOURCE_BADGE = {
  rag: { label: 'From your document', color: 'bg-brand-50 text-brand-700' },
  web: { label: 'Web-researched', color: 'bg-blue-50 text-blue-700' },
  gap: { label: 'Gap analysis', color: 'bg-amber-50 text-amber-700' },
}
const DIFF_BADGE = {
  easy: 'bg-emerald-50 text-emerald-700',
  medium: 'bg-yellow-50 text-yellow-700',
  hard: 'bg-red-50 text-red-700',
}

export default function QuestionCard({ question, value, onChange }) {
  const src = SOURCE_BADGE[question.source] || { label: question.source, color: 'bg-gray-50 text-gray-600' }

  return (
    <div className="card p-6 space-y-4">
      <div className="flex flex-wrap items-center gap-2">
        <span className={clsx('badge', src.color)}>{src.label}</span>
        <span className={clsx('badge', DIFF_BADGE[question.difficulty] || 'bg-gray-50 text-gray-600')}>
          {question.difficulty}
        </span>
        <span className="badge bg-gray-50 text-gray-500">{question.question_type}</span>
      </div>

      <p className="text-base font-medium text-gray-900 leading-relaxed">{question.question_text}</p>

      <textarea
        value={value}
        onChange={(e) => onChange(e.target.value)}
        rows={6}
        className="input resize-none"
        placeholder="Type your answer here…"
      />
    </div>
  )
}
