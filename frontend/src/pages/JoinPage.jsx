import { useEffect, useState, useRef } from 'react'
import { useParams, useNavigate } from 'react-router-dom'
import { LogIn, Loader2, KeyRound } from 'lucide-react'
import toast from 'react-hot-toast'
import Navbar from '../components/layout/Navbar'
import { interviewApi } from '../api/interview'
import { useAuthStore } from '../store/authStore'

export default function JoinPage() {
  const { token } = useParams()           // present for /join/:token (share link)
  const navigate = useNavigate()
  const isAuthenticated = useAuthStore((s) => s.isAuthenticated)
  const [code, setCode] = useState('')
  const [busy, setBusy] = useState(false)
  const triedToken = useRef(false)

  // set when the backend reports this test requires profile fields we haven't sent yet
  const [requiredFields, setRequiredFields] = useState(null)
  const [pendingPayload, setPendingPayload] = useState(null)
  const [profile, setProfile] = useState({ age: '', dob: '', education: '' })

  const doJoin = async (payload) => {
    setBusy(true)
    try {
      const res = await interviewApi.join(payload)
      toast.success(`Joined: ${res.data.title}`)
      navigate(`/interview/${res.data.session_id}`)
    } catch (err) {
      const missing = err.response?.status === 422 && err.response?.data?.detail?.required_fields
      if (missing) {
        setPendingPayload(payload)
        setRequiredFields(missing)
        setBusy(false)
        return
      }
      toast.error(err.response?.data?.detail || 'Could not join — check your code or link')
      setBusy(false)
    }
  }

  const submitProfile = () => {
    doJoin({
      ...pendingPayload,
      age: requiredFields.includes('age') && profile.age ? Number(profile.age) : undefined,
      dob: requiredFields.includes('dob') && profile.dob ? profile.dob : undefined,
      education: requiredFields.includes('education') && profile.education ? profile.education : undefined,
    })
  }

  // Auto-join when arriving via a share link
  useEffect(() => {
    if (!token || triedToken.current) return
    triedToken.current = true
    if (!isAuthenticated) {
      // remember the test, send them to sign in, then come back (see utils/auth.js)
      sessionStorage.setItem('pendingJoin', token)
      toast('Sign in to take this interview')
      navigate('/login')
      return
    }
    doJoin({ token })
  }, [token, isAuthenticated]) // eslint-disable-line react-hooks/exhaustive-deps

  // This employer requires some profile info before letting the candidate in
  if (requiredFields) {
    return (
      <div className="min-h-screen bg-gray-50">
        <Navbar />
        <main className="pt-14 max-w-sm mx-auto px-4 py-16">
          <div className="card p-8 space-y-4">
            <div className="text-center">
              <h1 className="text-lg font-bold text-gray-900">A few more details</h1>
              <p className="text-xs text-gray-500 mt-1">This test requires some information before you begin.</p>
            </div>
            {requiredFields.includes('age') && (
              <div>
                <label className="label">Age</label>
                <input
                  type="number" min={1} className="input" value={profile.age}
                  onChange={(e) => setProfile((p) => ({ ...p, age: e.target.value }))}
                />
              </div>
            )}
            {requiredFields.includes('dob') && (
              <div>
                <label className="label">Date of birth</label>
                <input
                  type="date" className="input" value={profile.dob}
                  onChange={(e) => setProfile((p) => ({ ...p, dob: e.target.value }))}
                />
              </div>
            )}
            {requiredFields.includes('education') && (
              <div>
                <label className="label">Education / studies</label>
                <input
                  type="text" className="input" placeholder="e.g. B.Tech Computer Science" value={profile.education}
                  onChange={(e) => setProfile((p) => ({ ...p, education: e.target.value }))}
                />
              </div>
            )}
            <button onClick={submitProfile} disabled={busy} className="btn-primary w-full justify-center py-2.5">
              {busy ? <Loader2 className="w-4 h-4 animate-spin" /> : <LogIn className="w-4 h-4" />}
              {busy ? 'Joining…' : 'Continue'}
            </button>
          </div>
        </main>
      </div>
    )
  }

  // Share-link path shows a spinner while auto-joining
  if (token) {
    return (
      <div className="min-h-screen bg-gray-50">
        <Navbar />
        <main className="pt-14 flex flex-col items-center justify-center py-24 gap-3">
          <Loader2 className="w-8 h-8 text-brand-500 animate-spin" />
          <p className="text-sm text-gray-500">Joining the interview…</p>
        </main>
      </div>
    )
  }

  // Manual code entry
  return (
    <div className="min-h-screen bg-gray-50">
      <Navbar />
      <main className="pt-14 max-w-sm mx-auto px-4 py-16">
        <div className="card p-8 space-y-5 text-center">
          <div className="w-12 h-12 rounded-2xl bg-brand-100 flex items-center justify-center mx-auto">
            <KeyRound className="w-6 h-6 text-brand-600" />
          </div>
          <div>
            <h1 className="text-lg font-bold text-gray-900">Enter your test code</h1>
            <p className="text-sm text-gray-500">Your employer shared a code or a link.</p>
          </div>
          <input
            value={code}
            onChange={(e) => setCode(e.target.value.toUpperCase())}
            className="input text-center tracking-widest font-mono text-lg"
            placeholder="ABC123"
            maxLength={10}
          />
          <button
            onClick={() => code.trim() && doJoin({ code: code.trim() })}
            disabled={busy || !code.trim()}
            className="btn-primary w-full justify-center py-2.5"
          >
            {busy ? <Loader2 className="w-4 h-4 animate-spin" /> : <LogIn className="w-4 h-4" />}
            {busy ? 'Joining…' : 'Join interview'}
          </button>
        </div>
      </main>
    </div>
  )
}
