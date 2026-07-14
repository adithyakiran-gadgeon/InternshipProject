import { useEffect, useState } from 'react'
import { useNavigate, Link } from 'react-router-dom'
import { FileText, Briefcase, Plus, Loader2, ClipboardList, TrendingUp, Layers } from 'lucide-react'
import Navbar from '../components/layout/Navbar'
import { interviewApi } from '../api/interview'

const STATUS_BADGE = {
  ready:      'bg-green-50 text-green-700',
  generating: 'bg-amber-50 text-amber-700',
  analyzing:  'bg-amber-50 text-amber-700',
  uploading:  'bg-gray-100 text-gray-600',
  error:      'bg-red-50 text-red-700',
}

function pctColor(p) {
  if (p == null) return 'text-gray-400'
  if (p >= 70) return 'text-green-600'
  if (p >= 40) return 'text-amber-600'
  return 'text-red-600'
}

function Stat({ icon: Icon, label, value }) {
  return (
    <div className="card p-4 flex items-center gap-3">
      <div className="w-9 h-9 rounded-lg bg-brand-100 flex items-center justify-center">
        <Icon className="w-4.5 h-4.5 text-brand-600" />
      </div>
      <div>
        <div className="text-lg font-bold text-gray-900 leading-none">{value}</div>
        <div className="text-xs text-gray-500 mt-1">{label}</div>
      </div>
    </div>
  )
}

export default function DashboardPage() {
  const navigate = useNavigate()
  const [data, setData] = useState(null)
  const [loading, setLoading] = useState(true)

  useEffect(() => {
    interviewApi.dashboard()
      .then((r) => setData(r.data))
      .catch(() => setData({ total_sessions: 0, total_attempts: 0, avg_percentage: null, sessions: [] }))
      .finally(() => setLoading(false))
  }, [])

  return (
    <div className="min-h-screen bg-gray-50">
      <Navbar />
      <main className="pt-14 max-w-4xl mx-auto px-4 py-8">
        <div className="flex items-center justify-between mb-6">
          <h1 className="text-lg font-bold text-gray-900">Your interviews</h1>
          <button onClick={() => navigate('/')} className="btn-primary text-sm">
            <Plus className="w-4 h-4" /> New interview
          </button>
        </div>

        {loading ? (
          <div className="flex justify-center py-20"><Loader2 className="w-8 h-8 text-brand-500 animate-spin" /></div>
        ) : (
          <>
            <div className="grid grid-cols-3 gap-3 mb-6">
              <Stat icon={Layers} label="Sessions" value={data.total_sessions} />
              <Stat icon={ClipboardList} label="Attempts" value={data.total_attempts} />
              <Stat icon={TrendingUp} label="Avg score" value={data.avg_percentage != null ? `${data.avg_percentage}%` : '—'} />
            </div>

            {data.sessions.length === 0 ? (
              <div className="card p-12 text-center text-gray-500">
                <p className="mb-3">No interviews yet.</p>
                <button onClick={() => navigate('/')} className="btn-primary text-sm mx-auto">
                  <Plus className="w-4 h-4" /> Start your first interview
                </button>
              </div>
            ) : (
              <div className="space-y-3">
                {data.sessions.map((s) => (
                  <div key={s.session_id} className="card p-4">
                    <div className="flex items-start justify-between gap-3">
                      <div className="min-w-0">
                        {/* documents this session is indexed to (resume / JD) */}
                        <div className="flex flex-wrap items-center gap-3 text-sm">
                          {s.resume && (
                            <span className="inline-flex items-center gap-1.5 text-gray-700">
                              <FileText className="w-3.5 h-3.5 text-brand-500" /> {s.resume.filename}
                            </span>
                          )}
                          {s.jd && (
                            <span className="inline-flex items-center gap-1.5 text-gray-700">
                              <Briefcase className="w-3.5 h-3.5 text-brand-500" /> {s.jd.filename}
                            </span>
                          )}
                        </div>
                        <div className="flex items-center gap-2 mt-2">
                          <span className={`badge ${STATUS_BADGE[s.status] || 'bg-gray-100 text-gray-600'}`}>{s.status}</span>
                          <span className="text-xs text-gray-400">{s.question_count} questions · {s.attempts.length} attempts</span>
                        </div>
                      </div>
                      <div className="text-right shrink-0">
                        {s.best_percentage != null && (
                          <div className={`text-xl font-bold ${pctColor(s.best_percentage)}`}>{s.best_percentage}%</div>
                        )}
                        <div className="text-[11px] text-gray-400">{s.best_percentage != null ? 'best' : ''}</div>
                        {s.status === 'ready' && (
                          <button onClick={() => navigate(`/interview/${s.session_id}`)} className="btn-ghost text-xs mt-1">
                            {s.attempts.length ? 'Retake' : 'Take'}
                          </button>
                        )}
                      </div>
                    </div>

                    {/* attempts with scores, linking to their results */}
                    {s.attempts.length > 0 && (
                      <div className="mt-3 pt-3 border-t border-gray-100 space-y-1">
                        {s.attempts.map((a) => (
                          <Link
                            key={a.attempt_id}
                            to={`/results/${a.attempt_id}`}
                            className="flex items-center justify-between text-xs py-1 px-2 rounded hover:bg-gray-50"
                          >
                            <span className="text-gray-500 inline-flex items-center gap-1.5">
                              {new Date(a.submitted_at).toLocaleString()}
                              {a.is_late && <span className="badge bg-amber-50 text-amber-700">late</span>}
                            </span>
                            <span className={`font-semibold ${pctColor(a.percentage)}`}>
                              {a.total_score}/{a.max_score} · {a.percentage}%
                            </span>
                          </Link>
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
