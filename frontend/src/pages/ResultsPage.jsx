import { useEffect, useState } from 'react'
import { useParams, useNavigate } from 'react-router-dom'
import { Loader2, Trophy, RotateCcw } from 'lucide-react'
import Navbar from '../components/layout/Navbar'
import ResultCard from '../components/ResultCard'
import { interviewApi } from '../api/interview'

const SOURCE_LABEL = { rag: 'From document', web: 'Web-researched', gap: 'Gap analysis' }

export default function ResultsPage() {
  const { attemptId } = useParams()
  const navigate = useNavigate()
  const [data, setData] = useState(null)
  const [loading, setLoading] = useState(true)

  useEffect(() => {
    interviewApi.results(attemptId)
      .then((r) => setData(r.data))
      .catch(() => setData(null))
      .finally(() => setLoading(false))
  }, [attemptId])

  if (loading) {
    return (
      <div className="min-h-screen bg-gray-50">
        <Navbar />
        <main className="pt-14 flex justify-center py-20">
          <Loader2 className="w-8 h-8 text-brand-500 animate-spin" />
        </main>
      </div>
    )
  }

  if (!data) {
    return (
      <div className="min-h-screen bg-gray-50">
        <Navbar />
        <main className="pt-14 max-w-xl mx-auto px-4 py-20 text-center">
          <p className="text-sm text-gray-600">Results not found.</p>
          <button onClick={() => navigate('/')} className="btn-primary mt-4">Start over</button>
        </main>
      </div>
    )
  }

  const pct = data.max_score ? Math.round((data.total_score / data.max_score) * 100) : 0

  // breakdown by source
  const bySource = {}
  for (const r of data.results) {
    const s = (bySource[r.source] ||= { count: 0, score: 0, max: 0 })
    s.count += 1; s.score += r.score; s.max += r.max_score
  }

  return (
    <div className="min-h-screen bg-gray-50">
      <Navbar />
      <main className="pt-14 max-w-2xl mx-auto px-4 py-8 space-y-6">
        {/* Score summary */}
        <div className="card p-8 text-center space-y-3">
          <div className="w-14 h-14 rounded-2xl bg-brand-100 flex items-center justify-center mx-auto">
            <Trophy className="w-7 h-7 text-brand-600" />
          </div>
          <h1 className="text-3xl font-bold text-gray-900">
            {data.total_score} <span className="text-gray-400 text-xl">/ {data.max_score}</span>
          </h1>
          <p className="text-sm text-gray-500">You scored {pct}% across {data.results.length} questions</p>

          <div className="flex flex-wrap justify-center gap-2 pt-2">
            {Object.entries(bySource).map(([src, s]) => (
              <span key={src} className="badge bg-gray-50 text-gray-600">
                {SOURCE_LABEL[src] || src}: {Math.round(s.score)}/{Math.round(s.max)} ({s.count})
              </span>
            ))}
          </div>

          <button onClick={() => navigate('/')} className="btn-primary mt-4">
            <RotateCcw className="w-4 h-4" /> New interview
          </button>
        </div>

        {/* Per-question breakdown */}
        <div className="space-y-4">
          {data.results.map((r, i) => (
            <ResultCard key={r.question_id} result={r} index={i} />
          ))}
        </div>
      </main>
    </div>
  )
}
