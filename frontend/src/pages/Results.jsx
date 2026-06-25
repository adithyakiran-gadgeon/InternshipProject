import { useEffect, useState } from 'react'
import { useParams, useNavigate } from 'react-router-dom'
import { CheckCircle2, XCircle, Trophy, RotateCcw, MessageSquare, ChevronDown, ChevronUp } from 'lucide-react'
import toast from 'react-hot-toast'
import Navbar from '../components/layout/Navbar'
import { questionnaireApi } from '../api/questionnaire'
import clsx from 'clsx'

function ScoreRing({ pct }) {
  const r = 52, c = 2 * Math.PI * r
  const dash = (pct / 100) * c
  const color = pct >= 80 ? '#22c55e' : pct >= 60 ? '#f59e0b' : '#ef4444'

  return (
    <svg width="130" height="130" viewBox="0 0 130 130">
      <circle cx="65" cy="65" r={r} fill="none" stroke="#f3f4f6" strokeWidth="10" />
      <circle
        cx="65" cy="65" r={r}
        fill="none"
        stroke={color}
        strokeWidth="10"
        strokeDasharray={`${dash} ${c}`}
        strokeLinecap="round"
        transform="rotate(-90 65 65)"
        style={{ transition: 'stroke-dasharray 1s ease-out' }}
      />
      <text x="65" y="60" textAnchor="middle" fontSize="24" fontWeight="700" fill={color}>
        {Math.round(pct)}%
      </text>
      <text x="65" y="78" textAnchor="middle" fontSize="11" fill="#9ca3af">
        score
      </text>
    </svg>
  )
}

function QuestionResultCard({ qr, index }) {
  const [open, setOpen] = useState(false)
  const status = qr.is_correct ? 'correct' : 'incorrect'

  const icons = {
    correct:   <CheckCircle2 className="w-5 h-5 text-green-500 shrink-0" />,
    incorrect: <XCircle      className="w-5 h-5 text-red-400   shrink-0" />,
  }
  const bg = {
    correct:   'border-green-100 bg-green-50/50',
    incorrect: 'border-red-100   bg-red-50/50',
  }

  return (
    <div className={clsx('border rounded-xl overflow-hidden', bg[status])}>
      <button
        onClick={() => setOpen(!open)}
        className="w-full flex items-center gap-3 p-4 text-left"
      >
        {icons[status]}
        <span className="flex-1 text-sm font-medium text-gray-800 line-clamp-2">
          {index + 1}. {qr.question_text}
        </span>
        {open ? <ChevronUp className="w-4 h-4 text-gray-400 shrink-0" /> : <ChevronDown className="w-4 h-4 text-gray-400 shrink-0" />}
      </button>

      {open && (
        <div className="px-4 pb-4 space-y-3 border-t border-gray-100 pt-3">
          <div>
            <p className="text-xs font-semibold text-gray-500 mb-1">Your answer</p>
            <p className="text-sm text-gray-700 bg-white rounded-lg px-3 py-2 border border-gray-100">
              {Array.isArray(qr.your_answer)
                ? qr.your_answer.join(', ') || '(no answer)'
                : qr.your_answer ?? '(no answer)'}
            </p>
          </div>
          {qr.correct_answer != null && (
            <div>
              <p className="text-xs font-semibold text-gray-500 mb-1">Correct answer</p>
              <p className="text-sm text-green-800 bg-green-50 rounded-lg px-3 py-2 border border-green-100">
                {Array.isArray(qr.correct_answer)
                  ? qr.correct_answer.join(', ')
                  : String(qr.correct_answer)}
              </p>
            </div>
          )}
          {qr.explanation && (
            <div>
              <p className="text-xs font-semibold text-gray-500 mb-1">Explanation</p>
              <p className="text-sm text-gray-600 leading-relaxed">{qr.explanation}</p>
            </div>
          )}
        </div>
      )}
    </div>
  )
}

export default function ResultsPage() {
  const { questionnaireId, attemptId } = useParams()
  const navigate = useNavigate()
  const [results, setResults] = useState(null)
  const [loading, setLoading] = useState(true)

  useEffect(() => {
    questionnaireApi.getAttempt(attemptId)
      .then((r) => setResults(r.data))
      .catch(() => toast.error('Failed to load results'))
      .finally(() => setLoading(false))
  }, [attemptId])

  if (loading) {
    return (
      <div className="min-h-screen bg-gray-50 flex items-center justify-center">
        <div className="flex flex-col items-center gap-3">
          <div className="w-10 h-10 rounded-full border-4 border-brand-200 border-t-brand-600 animate-spin" />
          <p className="text-sm text-gray-500">Loading results…</p>
        </div>
      </div>
    )
  }

  if (!results) return null

  const pct = results.score
  const incorrectCount = results.total_questions - results.correct_count
  const grade = pct >= 90 ? 'Excellent' : pct >= 75 ? 'Good' : pct >= 60 ? 'Pass' : 'Needs work'
  const gradeColor = pct >= 75 ? 'text-green-600' : pct >= 60 ? 'text-amber-600' : 'text-red-500'

  return (
    <div className="min-h-screen bg-gray-50">
      <Navbar />
      <main className="pt-14 max-w-3xl mx-auto px-4 py-8">
        {/* Score card */}
        <div className="card p-8 flex flex-col items-center gap-4 mb-6 animate-fade-in">
          <div className="flex items-center gap-2 text-amber-500 mb-2">
            <Trophy className="w-5 h-5" />
            <span className="text-sm font-semibold">Results</span>
          </div>

          <ScoreRing pct={pct} />

          <div className="text-center">
            <p className={clsx('text-xl font-bold', gradeColor)}>{grade}</p>
            <p className="text-sm text-gray-500 mt-1">
              {results.correct_count}/{results.total_questions} correct
            </p>
          </div>

          {/* Mini stats row */}
          <div className="grid grid-cols-2 gap-4 w-full mt-2">
            {[
              { label: 'Correct', value: results.correct_count, color: 'text-green-600' },
              { label: 'Wrong',   value: incorrectCount,        color: 'text-red-500'   },
            ].map(({ label, value, color }) => (
              <div key={label} className="text-center bg-gray-50 rounded-xl py-3">
                <p className={clsx('text-xl font-bold', color)}>{value}</p>
                <p className="text-xs text-gray-400 mt-0.5">{label}</p>
              </div>
            ))}
          </div>

          <div className="flex gap-3 mt-2">
            <button
              onClick={() => navigate(`/questionnaire/${results.document_id}`)}
              className="btn-secondary text-xs"
            >
              <RotateCcw className="w-3.5 h-3.5" /> Retake quiz
            </button>
            <button
              onClick={() => navigate(`/chat/${results.document_id}`)}
              className="btn-primary text-xs"
            >
              <MessageSquare className="w-3.5 h-3.5" /> Ask questions
            </button>
          </div>
        </div>

        {/* Per-question breakdown */}
        <h2 className="text-sm font-semibold text-gray-700 mb-3">Question breakdown</h2>
        <div className="space-y-3">
          {results.results.map((qr, i) => (
            <QuestionResultCard key={qr.question_id} qr={qr} index={i} />
          ))}
        </div>
      </main>
    </div>
  )
}
