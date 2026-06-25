import { useEffect, useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { Trophy, Clock, ChevronRight } from 'lucide-react'
import { questionnaireApi } from '../../api/questionnaire'
import { formatRelative, scoreColor, scoreLabel } from '../../utils/helpers'
import { Skeleton } from '../ui'
import clsx from 'clsx'

export default function AttemptHistory({ questionnaireId }) {
  const navigate = useNavigate()
  const [attempts, setAttempts] = useState([])
  const [loading, setLoading] = useState(true)

  useEffect(() => {
    questionnaireApi.listAttempts(questionnaireId)
      .then((r) => setAttempts(r.data))
      .finally(() => setLoading(false))
  }, [questionnaireId])

  if (loading) return (
    <div className="space-y-2">
      {[1, 2].map((i) => <Skeleton key={i} className="h-14" />)}
    </div>
  )

  if (!attempts.length) return (
    <p className="text-xs text-gray-400 text-center py-4">No attempts yet</p>
  )

  return (
    <div className="space-y-2">
      <p className="text-xs font-semibold text-gray-500 mb-2">Previous attempts</p>
      {attempts.map((a, i) => {
        const pct = Math.round((a.earned_points / a.total_points) * 100)
        return (
          <button
            key={a.id}
            onClick={() => navigate(`/results/${questionnaireId}/${a.id}`)}
            className="w-full flex items-center gap-3 p-3 rounded-xl border border-gray-100
                       hover:border-brand-200 hover:bg-brand-50 transition-all text-left"
          >
            <div className="w-8 h-8 rounded-full bg-gray-50 flex items-center justify-center shrink-0">
              <Trophy className={clsx('w-4 h-4', scoreColor(pct))} />
            </div>
            <div className="flex-1 min-w-0">
              <p className={clsx('text-sm font-semibold', scoreColor(pct))}>
                {pct}% — {scoreLabel(pct)}
              </p>
              <p className="text-xs text-gray-400 flex items-center gap-1 mt-0.5">
                <Clock className="w-3 h-3" />
                {formatRelative(a.submitted_at)}
              </p>
            </div>
            <ChevronRight className="w-4 h-4 text-gray-300 shrink-0" />
          </button>
        )
      })}
    </div>
  )
}
