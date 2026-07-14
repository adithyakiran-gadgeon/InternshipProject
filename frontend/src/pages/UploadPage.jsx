import { useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { Upload, FileText, Loader2, BrainCircuit } from 'lucide-react'
import toast from 'react-hot-toast'
import Navbar from '../components/layout/Navbar'
import { interviewApi } from '../api/interview'
import { useInterviewStore } from '../store/interviewStore'

const MODES = [
  { value: 'resume', label: 'Resume only' },
  { value: 'jd', label: 'Job description only' },
  { value: 'both', label: 'Resume + Job description' },
]
const ACCEPT = '.pdf,.docx,.txt'

function FilePicker({ label, file, onPick }) {
  return (
    <div>
      <label className="label">{label}</label>
      <label className="flex items-center gap-3 p-3 rounded-lg border border-dashed border-gray-200 cursor-pointer hover:border-brand-300 hover:bg-gray-50 transition-colors">
        <FileText className="w-5 h-5 text-brand-400 shrink-0" />
        <span className="text-sm text-gray-600 truncate flex-1">
          {file ? file.name : 'Choose a PDF, DOCX, or TXT file'}
        </span>
        <input
          type="file"
          accept={ACCEPT}
          className="hidden"
          onChange={(e) => onPick(e.target.files?.[0] || null)}
        />
      </label>
    </div>
  )
}

export default function UploadPage() {
  const navigate = useNavigate()
  const setSession = useInterviewStore((s) => s.setSession)
  const reset = useInterviewStore((s) => s.reset)

  const [docType, setDocType] = useState('resume')
  const [resume, setResume] = useState(null)
  const [jd, setJd] = useState(null)
  const [count, setCount] = useState(9)
  const [timeLimit, setTimeLimit] = useState('')
  const [busy, setBusy] = useState(false)

  const needsResume = docType === 'resume' || docType === 'both'
  const needsJd = docType === 'jd' || docType === 'both'

  const handleStart = async () => {
    if (needsResume && !resume) return toast.error('Please upload a resume')
    if (needsJd && !jd) return toast.error('Please upload a job description')

    setBusy(true)
    try {
      const fd = new FormData()
      fd.append('doc_type', docType)
      if (needsResume) fd.append('resume_file', resume)
      if (needsJd) fd.append('jd_file', jd)

      const up = await interviewApi.upload(fd)
      const sessionId = up.data.session_id

      await interviewApi.generate(sessionId, count, timeLimit ? Number(timeLimit) : null)

      reset()
      setSession(sessionId)
      navigate(`/interview/${sessionId}`)
    } catch (err) {
      toast.error(err.response?.data?.detail || 'Upload failed')
      setBusy(false)
    }
  }

  return (
    <div className="min-h-screen bg-gray-50">
      <Navbar />
      <main className="pt-14 max-w-2xl mx-auto px-4 py-10">
        <div className="flex items-center gap-3 mb-8">
          <div className="w-11 h-11 rounded-xl bg-brand-100 flex items-center justify-center">
            <BrainCircuit className="w-6 h-6 text-brand-600" />
          </div>
          <div>
            <h1 className="text-xl font-bold text-gray-900">Start a mock interview</h1>
            <p className="text-sm text-gray-500">Upload your resume and/or a job description to generate tailored questions.</p>
          </div>
        </div>

        <div className="card p-6 space-y-6">
          <div>
            <label className="label">What are you uploading?</label>
            <div className="grid grid-cols-3 gap-2 mt-1">
              {MODES.map((m) => (
                <button
                  key={m.value}
                  type="button"
                  onClick={() => setDocType(m.value)}
                  className={`px-3 py-2 rounded-lg border text-xs font-medium transition-colors ${
                    docType === m.value
                      ? 'bg-brand-600 text-white border-brand-600'
                      : 'bg-white text-gray-600 border-gray-200 hover:border-brand-300'
                  }`}
                >
                  {m.label}
                </button>
              ))}
            </div>
          </div>

          {needsResume && <FilePicker label="Resume" file={resume} onPick={setResume} />}
          {needsJd && <FilePicker label="Job description" file={jd} onPick={setJd} />}

          <div className="flex gap-4">
            <div>
              <label className="label">Number of questions</label>
              <input
                type="number" min={3} max={20} value={count}
                onChange={(e) => setCount(Number(e.target.value))}
                className="input w-32"
              />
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

          <button onClick={handleStart} disabled={busy} className="btn-primary w-full justify-center py-2.5">
            {busy ? <Loader2 className="w-4 h-4 animate-spin" /> : <Upload className="w-4 h-4" />}
            {busy ? 'Uploading…' : 'Generate interview questions'}
          </button>
        </div>
      </main>
    </div>
  )
}
