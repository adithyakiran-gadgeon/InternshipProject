import { useEffect, useState, useRef } from 'react'
import { useParams, useNavigate } from 'react-router-dom'
import { Loader2, ChevronLeft, ChevronRight, Send, AlertTriangle, Timer } from 'lucide-react'
import toast from 'react-hot-toast'
import Navbar from '../components/layout/Navbar'
import ProgressBar from '../components/ProgressBar'
import QuestionCard from '../components/QuestionCard'
import { interviewApi } from '../api/interview'
import { useInterviewStore } from '../store/interviewStore'

const STATUS_PCT = { uploading: 10, analyzing: 35, generating: 70, ready: 100, error: 100 }

function formatClock(totalSeconds) {
  const m = Math.floor(totalSeconds / 60)
  const s = totalSeconds % 60
  return `${m}:${String(s).padStart(2, '0')}`
}

export default function InterviewPage() {
  const { sessionId } = useParams()
  const navigate = useNavigate()
  const {
    questions, answers, currentIndex,
    setQuestions, setAnswer, next, prev,
  } = useInterviewStore()

  const [phase, setPhase] = useState('loading')   // loading | taking | error
  const [statusMsg, setStatusMsg] = useState('Starting…')
  const [statusKey, setStatusKey] = useState('analyzing')
  const [errorMsg, setErrorMsg] = useState('')
  const [submitting, setSubmitting] = useState(false)
  const [remainingSeconds, setRemainingSeconds] = useState(null)
  const pollRef = useRef(null)
  const timerRef = useRef(null)
  const submittingRef = useRef(false)

  useEffect(() => {
    let cancelled = false

    const poll = async () => {
      try {
        const { data } = await interviewApi.status(sessionId)
        if (cancelled) return
        setStatusKey(data.status)
        setStatusMsg(data.progress_message || data.status)

        if (data.status === 'ready') {
          clearInterval(pollRef.current)
          const qs = await interviewApi.questions(sessionId)
          if (cancelled) return
          if (!qs.data.questions.length) {
            setErrorMsg('No questions were generated. Please try again.')
            setPhase('error')
            return
          }
          setQuestions(qs.data.questions)
          if (qs.data.time_limit_minutes != null) setRemainingSeconds(qs.data.remaining_seconds)
          setPhase('taking')
        } else if (data.status === 'error') {
          clearInterval(pollRef.current)
          setErrorMsg(data.error_detail || 'Question generation failed.')
          setPhase('error')
        }
      } catch (err) {
        clearInterval(pollRef.current)
        if (!cancelled) {
          setErrorMsg(err.response?.data?.detail || 'Could not load the interview.')
          setPhase('error')
        }
      }
    }

    poll()
    pollRef.current = setInterval(poll, 2500)
    return () => { cancelled = true; clearInterval(pollRef.current) }
  }, [sessionId, setQuestions])

  const handleSubmit = async (auto = false) => {
    if (submittingRef.current) return
    submittingRef.current = true
    setSubmitting(true)
    try {
      const payload = useInterviewStore.getState().answersPayload()
      const { data } = await interviewApi.submit(sessionId, payload)
      if (auto) toast('Time\'s up — your answers were submitted automatically.')
      navigate(`/results/${data.attempt_id}`)
    } catch (err) {
      toast.error(err.response?.data?.detail || 'Submission failed')
      submittingRef.current = false
      setSubmitting(false)
    }
  }

  // countdown ticks locally once the exam starts; server independently
  // enforces the deadline on submit, so this is a display/UX convenience
  useEffect(() => {
    if (phase !== 'taking' || remainingSeconds == null) return
    if (remainingSeconds <= 0) {
      handleSubmit(true)
      return
    }
    timerRef.current = setInterval(() => {
      setRemainingSeconds((s) => (s == null ? s : Math.max(0, s - 1)))
    }, 1000)
    return () => clearInterval(timerRef.current)
  }, [phase, remainingSeconds <= 0]) // eslint-disable-line react-hooks/exhaustive-deps

  // ── loading / generating ──
  if (phase === 'loading') {
    return (
      <div className="min-h-screen bg-gray-50">
        <Navbar />
        <main className="pt-14 max-w-xl mx-auto px-4 py-20">
          <div className="card p-10 flex flex-col items-center gap-5 text-center">
            <Loader2 className="w-10 h-10 text-brand-500 animate-spin" />
            <div>
              <p className="text-sm font-medium text-gray-800">The agent is preparing your interview…</p>
              <p className="text-xs text-gray-400 mt-1">{statusMsg}</p>
            </div>
            <div className="w-full">
              <ProgressBar percent={STATUS_PCT[statusKey] ?? 20} />
            </div>
          </div>
        </main>
      </div>
    )
  }

  // ── error ──
  if (phase === 'error') {
    return (
      <div className="min-h-screen bg-gray-50">
        <Navbar />
        <main className="pt-14 max-w-xl mx-auto px-4 py-20">
          <div className="card p-10 flex flex-col items-center gap-4 text-center">
            <AlertTriangle className="w-10 h-10 text-amber-500" />
            <p className="text-sm font-medium text-gray-800">{errorMsg}</p>
            <button onClick={() => navigate('/')} className="btn-primary">Start over</button>
          </div>
        </main>
      </div>
    )
  }

  // ── taking ──
  const q = questions[currentIndex]
  const isLast = currentIndex === questions.length - 1
  const pct = Math.round(((currentIndex + 1) / questions.length) * 100)

  return (
    <div className="min-h-screen bg-gray-50">
      <Navbar />
      <main className="pt-14 max-w-2xl mx-auto px-4 py-8 space-y-5">
        {remainingSeconds != null && (
          <div className={`flex items-center justify-center gap-1.5 text-sm font-semibold py-1.5 rounded-lg ${
            remainingSeconds <= 60 ? 'bg-red-50 text-red-600' : 'bg-brand-50 text-brand-700'
          }`}>
            <Timer className="w-4 h-4" /> {formatClock(remainingSeconds)} remaining
          </div>
        )}

        <div>
          <div className="flex items-center justify-between mb-2">
            <p className="text-sm font-medium text-gray-600">
              Question {currentIndex + 1} of {questions.length}
            </p>
            <p className="text-xs text-gray-400">{pct}%</p>
          </div>
          <ProgressBar percent={pct} />
        </div>

        <QuestionCard
          question={q}
          value={answers[q.id] || ''}
          onChange={(text) => setAnswer(q.id, text)}
        />

        <div className="flex items-center justify-between">
          <button onClick={prev} disabled={currentIndex === 0} className="btn-secondary">
            <ChevronLeft className="w-4 h-4" /> Back
          </button>

          {isLast ? (
            <button onClick={() => handleSubmit(false)} disabled={submitting} className="btn-primary">
              {submitting ? <Loader2 className="w-4 h-4 animate-spin" /> : <Send className="w-4 h-4" />}
              Submit answers
            </button>
          ) : (
            <button onClick={next} className="btn-primary">
              Next <ChevronRight className="w-4 h-4" />
            </button>
          )}
        </div>
      </main>
    </div>
  )
}
