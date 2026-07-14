import { useEffect, useState, useCallback } from 'react'
import { useNavigate } from 'react-router-dom'
import { Briefcase, FileText, Loader2, Plus, Copy, Check, Users, ClipboardList, Timer } from 'lucide-react'
import toast from 'react-hot-toast'
import Navbar from '../components/layout/Navbar'
import { employerApi } from '../api/employer'

const PROFILE_FIELDS = [
  { key: 'age', label: 'Age' },
  { key: 'dob', label: 'Date of birth' },
  { key: 'education', label: 'Education / studies' },
]

const STATUS_BADGE = {
  ready: 'bg-green-50 text-green-700',
  generating: 'bg-amber-50 text-amber-700',
  analyzing: 'bg-amber-50 text-amber-700',
  error: 'bg-red-50 text-red-700',
}
const PENDING = new Set(['uploading', 'analyzing', 'generating'])

function ShareRow({ test }) {
  const [copied, setCopied] = useState('')
  const shareUrl = `${window.location.origin}/join/${test.share_token}`
  const copy = (text, which) => {
    navigator.clipboard.writeText(text).then(() => {
      setCopied(which); toast.success('Copied'); setTimeout(() => setCopied(''), 1500)
    })
  }
  return (
    <div className="flex flex-wrap items-center gap-2 mt-2 text-xs">
      <button onClick={() => copy(shareUrl, 'url')} className="inline-flex items-center gap-1 px-2 py-1 rounded border border-gray-200 hover:bg-gray-50">
        {copied === 'url' ? <Check className="w-3 h-3 text-green-600" /> : <Copy className="w-3 h-3" />} Copy link
      </button>
      <button onClick={() => copy(test.join_code, 'code')} className="inline-flex items-center gap-1 px-2 py-1 rounded border border-gray-200 hover:bg-gray-50 font-mono">
        {copied === 'code' ? <Check className="w-3 h-3 text-green-600" /> : <Copy className="w-3 h-3" />} {test.join_code}
      </button>
    </div>
  )
}

export default function EmployerDashboard() {
  const navigate = useNavigate()
  const [tests, setTests] = useState([])
  const [loading, setLoading] = useState(true)
  const [title, setTitle] = useState('')
  const [jd, setJd] = useState(null)
  const [count, setCount] = useState(9)
  const [timeLimit, setTimeLimit] = useState('')
  const [requiredFields, setRequiredFields] = useState([])
  const [maxAttempts, setMaxAttempts] = useState(1)
  const [unlimitedAttempts, setUnlimitedAttempts] = useState(false)
  const [allowedEmails, setAllowedEmails] = useState('')
  const [busy, setBusy] = useState(false)

  const toggleField = (key) =>
    setRequiredFields((prev) => prev.includes(key) ? prev.filter((f) => f !== key) : [...prev, key])

  const load = useCallback(() => {
    employerApi.listTests().then((r) => setTests(r.data)).catch(() => {}).finally(() => setLoading(false))
  }, [])

  useEffect(() => { load() }, [load])

  // poll while any test is still generating
  useEffect(() => {
    if (!tests.some((t) => PENDING.has(t.status))) return
    const id = setInterval(load, 5000)
    return () => clearInterval(id)
  }, [tests, load])

  const createTest = async () => {
    if (!jd) return toast.error('Please upload a job description')
    setBusy(true)
    try {
      const fd = new FormData()
      fd.append('title', title || jd.name)
      fd.append('count', count)
      fd.append('jd_file', jd)
      if (timeLimit) fd.append('time_limit_minutes', timeLimit)
      if (requiredFields.length) fd.append('required_fields', requiredFields.join(','))
      if (!unlimitedAttempts) fd.append('max_attempts', maxAttempts)
      if (allowedEmails.trim()) fd.append('allowed_emails', allowedEmails)
      await employerApi.createTest(fd)
      toast.success('Test created — generating questions…')
      setTitle(''); setJd(null); setTimeLimit(''); setRequiredFields([]); setMaxAttempts(1); setUnlimitedAttempts(false); setAllowedEmails('')
      load()
    } catch (err) {
      toast.error(err.response?.data?.detail || 'Could not create test')
    } finally {
      setBusy(false)
    }
  }

  return (
    <div className="min-h-screen bg-gray-50">
      <Navbar />
      <main className="pt-14 max-w-3xl mx-auto px-4 py-8 space-y-6">
        <div className="flex items-center gap-3">
          <div className="w-10 h-10 rounded-xl bg-brand-100 flex items-center justify-center">
            <Briefcase className="w-5 h-5 text-brand-600" />
          </div>
          <div>
            <h1 className="text-lg font-bold text-gray-900">Employer dashboard</h1>
            <p className="text-xs text-gray-500">Create tests from a job description and review candidates.</p>
          </div>
        </div>

        {/* Create test */}
        <div className="card p-6 space-y-4">
          <h2 className="text-sm font-semibold text-gray-800 flex items-center gap-2"><Plus className="w-4 h-4" /> New test</h2>
          <div>
            <label className="label">Title</label>
            <input value={title} onChange={(e) => setTitle(e.target.value)} className="input" placeholder="e.g. Senior Backend Engineer Screen" />
          </div>
          <div>
            <label className="label">Job description</label>
            <label className="flex items-center gap-3 p-3 rounded-lg border border-dashed border-gray-200 cursor-pointer hover:border-brand-300 hover:bg-gray-50">
              <FileText className="w-5 h-5 text-brand-400 shrink-0" />
              <span className="text-sm text-gray-600 truncate flex-1">{jd ? jd.name : 'Choose a PDF, DOCX, or TXT file'}</span>
              <input type="file" accept=".pdf,.docx,.txt" className="hidden" onChange={(e) => setJd(e.target.files?.[0] || null)} />
            </label>
          </div>
          <div className="flex gap-4">
            <div>
              <label className="label">Number of questions</label>
              <input type="number" min={3} max={20} value={count} onChange={(e) => setCount(Number(e.target.value))} className="input w-32" />
            </div>
            <div>
              <label className="label">Time limit (minutes, optional)</label>
              <input
                type="number" min={1} max={180} value={timeLimit}
                onChange={(e) => setTimeLimit(e.target.value)}
                placeholder="Untimed"
                className="input w-32"
              />
            </div>
          </div>

          <div>
            <label className="label">Max attempts per candidate</label>
            <div className="flex items-center gap-3">
              <input
                type="number" min={1} value={maxAttempts} disabled={unlimitedAttempts}
                onChange={(e) => setMaxAttempts(Number(e.target.value))}
                className="input w-24 disabled:opacity-50"
              />
              <label className="flex items-center gap-1.5 text-xs text-gray-600 cursor-pointer">
                <input type="checkbox" checked={unlimitedAttempts} onChange={(e) => setUnlimitedAttempts(e.target.checked)} />
                Unlimited
              </label>
            </div>
          </div>

          <div>
            <label className="label">Collect from candidates (optional)</label>
            <div className="flex flex-wrap gap-3 mt-1">
              {PROFILE_FIELDS.map((f) => (
                <label key={f.key} className="flex items-center gap-1.5 text-xs text-gray-600 cursor-pointer">
                  <input type="checkbox" checked={requiredFields.includes(f.key)} onChange={() => toggleField(f.key)} />
                  {f.label}
                </label>
              ))}
            </div>
          </div>

          <div>
            <label className="label">Restrict to specific candidate emails (optional)</label>
            <textarea
              value={allowedEmails}
              onChange={(e) => setAllowedEmails(e.target.value)}
              className="input w-full h-20 resize-none"
              placeholder={'One email per line or comma-separated.\nLeave blank to let anyone with the link/code join.'}
            />
          </div>

          <button onClick={createTest} disabled={busy} className="btn-primary w-full justify-center py-2.5">
            {busy ? <Loader2 className="w-4 h-4 animate-spin" /> : <Plus className="w-4 h-4" />}
            {busy ? 'Creating…' : 'Create test'}
          </button>
        </div>

        {/* Tests list */}
        <div>
          <h2 className="text-sm font-semibold text-gray-800 mb-3">Your tests</h2>
          {loading ? (
            <div className="flex justify-center py-10"><Loader2 className="w-6 h-6 text-brand-500 animate-spin" /></div>
          ) : tests.length === 0 ? (
            <div className="card p-8 text-center text-sm text-gray-500">No tests yet — create one above.</div>
          ) : (
            <div className="space-y-3">
              {tests.map((t) => (
                <div key={t.session_id} className="card p-4">
                  <div className="flex items-start justify-between gap-3">
                    <div className="min-w-0">
                      <p className="text-sm font-semibold text-gray-900 truncate">{t.title}</p>
                      <div className="flex items-center gap-2 mt-1">
                        <span className={`badge ${STATUS_BADGE[t.status] || 'bg-gray-100 text-gray-600'}`}>{t.status}</span>
                        <span className="text-xs text-gray-400 inline-flex items-center gap-1"><ClipboardList className="w-3 h-3" />{t.question_count}q</span>
                        <span className="text-xs text-gray-400 inline-flex items-center gap-1"><Users className="w-3 h-3" />{t.participant_count} joined · {t.attempt_count} attempts</span>
                        {t.time_limit_minutes != null && (
                          <span className="text-xs text-gray-400 inline-flex items-center gap-1"><Timer className="w-3 h-3" />{t.time_limit_minutes} min</span>
                        )}
                        <span className="text-xs text-gray-400">{t.max_attempts != null ? `${t.max_attempts} attempt(s) max` : 'unlimited attempts'}</span>
                        {t.allowed_email_count != null && (
                          <span className="text-xs text-amber-600">invite-only · {t.allowed_email_count} email(s)</span>
                        )}
                      </div>
                      {t.status === 'ready' && <ShareRow test={t} />}
                    </div>
                    <div className="text-right shrink-0">
                      {t.avg_percentage != null && <div className="text-lg font-bold text-gray-900">{t.avg_percentage}%</div>}
                      <div className="text-[11px] text-gray-400">{t.avg_percentage != null ? 'avg' : ''}</div>
                      <button onClick={() => navigate(`/employer/tests/${t.session_id}/results`)} className="btn-ghost text-xs mt-1">
                        Review
                      </button>
                    </div>
                  </div>
                </div>
              ))}
            </div>
          )}
        </div>
      </main>
    </div>
  )
}
