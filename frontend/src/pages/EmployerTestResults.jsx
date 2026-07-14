import { useEffect, useState } from 'react'
import { useParams, useNavigate } from 'react-router-dom'
import { Loader2, ChevronLeft, Users } from 'lucide-react'
import Navbar from '../components/layout/Navbar'
import { employerApi } from '../api/employer'

function pctColor(p) {
  if (p == null) return 'text-gray-400'
  if (p >= 70) return 'text-green-600'
  if (p >= 40) return 'text-amber-600'
  return 'text-red-600'
}

export default function EmployerTestResults() {
  const { sessionId } = useParams()
  const navigate = useNavigate()
  const [data, setData] = useState(null)
  const [loading, setLoading] = useState(true)

  useEffect(() => {
    employerApi.testResults(sessionId)
      .then((r) => setData(r.data))
      .catch(() => setData(null))
      .finally(() => setLoading(false))
  }, [sessionId])

  return (
    <div className="min-h-screen bg-gray-50">
      <Navbar />
      <main className="pt-14 max-w-3xl mx-auto px-4 py-8">
        <button onClick={() => navigate('/employer')} className="btn-ghost text-xs mb-4">
          <ChevronLeft className="w-3.5 h-3.5" /> Back to tests
        </button>

        {loading ? (
          <div className="flex justify-center py-20"><Loader2 className="w-8 h-8 text-brand-500 animate-spin" /></div>
        ) : !data ? (
          <p className="text-sm text-gray-500">Test not found.</p>
        ) : (
          <>
            <div className="mb-6">
              <h1 className="text-lg font-bold text-gray-900">{data.title}</h1>
              <p className="text-xs text-gray-500 inline-flex items-center gap-1 mt-1">
                <Users className="w-3.5 h-3.5" /> {data.total_participants} joined · {data.total_attempts} attempts · {data.question_count} questions
              </p>
            </div>

            {data.candidates.length === 0 ? (
              <div className="card p-8 text-center text-sm text-gray-500">No candidates have joined yet.</div>
            ) : (
              <div className="space-y-3">
                {data.candidates.map((c) => (
                  <div key={c.candidate_id} className="card p-4">
                    <div className="flex items-center justify-between gap-3">
                      <div className="min-w-0">
                        <p className="text-sm font-semibold text-gray-900 truncate">{c.full_name}</p>
                        <p className="text-xs text-gray-400 truncate">{c.email}</p>
                        {(c.age != null || c.dob || c.education) && (
                          <p className="text-[11px] text-gray-400 mt-0.5">
                            {[
                              c.age != null && `Age ${c.age}`,
                              c.dob && new Date(c.dob).toLocaleDateString(),
                              c.education,
                            ].filter(Boolean).join(' · ')}
                          </p>
                        )}
                      </div>
                      <div className="text-right shrink-0">
                        <div className={`text-xl font-bold ${pctColor(c.best_percentage)}`}>
                          {c.best_percentage != null ? `${c.best_percentage}%` : '—'}
                        </div>
                        <div className="text-[11px] text-gray-400">{c.attempts.length} attempt(s)</div>
                      </div>
                    </div>
                    {c.attempts.length > 0 && (
                      <div className="mt-3 pt-3 border-t border-gray-100 space-y-1">
                        {c.attempts.map((a) => (
                          <button
                            key={a.attempt_id}
                            onClick={() => navigate(`/employer/attempts/${a.attempt_id}`)}
                            className="w-full flex items-center justify-between text-xs py-1 px-2 rounded hover:bg-gray-50"
                          >
                            <span className="text-gray-500 inline-flex items-center gap-1.5">
                              {new Date(a.submitted_at).toLocaleString()}
                              {a.is_late && <span className="badge bg-amber-50 text-amber-700">late</span>}
                            </span>
                            <span className={`font-semibold ${pctColor(a.percentage)}`}>{a.total_score}/{a.max_score} · {a.percentage}%</span>
                          </button>
                        ))}
                      </div>
                    )}
                  </div>
                ))}
              </div>
            )}
          </>
        )}
      </main>
    </div>
  )
}
