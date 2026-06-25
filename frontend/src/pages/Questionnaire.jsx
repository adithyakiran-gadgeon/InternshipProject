import { useState, useEffect } from 'react'
import { useParams, useNavigate } from 'react-router-dom'
import { useForm, FormProvider } from 'react-hook-form'
import { ClipboardList, Loader2, ChevronLeft, Sparkles, Send, RotateCcw } from 'lucide-react'
import toast from 'react-hot-toast'
import Navbar from '../components/layout/Navbar'
import QuestionRenderer from '../components/questionnaire/QuestionRenderer'
import { questionnaireApi } from '../api/questionnaire'
import { documentsApi } from '../api/documents'

const Q_TYPE_OPTIONS = [
  { value: 'multiple_choice', label: 'Multiple choice' },
  { value: 'checkbox',        label: 'Select all that apply' },
  { value: 'short_answer',    label: 'Short answer' },
  { value: 'long_answer',     label: 'Long answer' },
]

export default function QuestionnairePage() {
  const { documentId } = useParams()
  const navigate = useNavigate()
  const [doc, setDoc] = useState(null)
  const [stage, setStage] = useState('config')   // config | generating | taking | submitting
  const [questionnaire, setQuestionnaire] = useState(null)
  const [config, setConfig] = useState({
    num_questions: 5,
    difficulty: 'medium',
    types: ['multiple_choice', 'short_answer'],
    topic_focus: '',
  })

  const methods = useForm({ defaultValues: { answers: {} } })

  useEffect(() => {
    documentsApi.get(documentId).then((r) => setDoc(r.data)).catch(() => {})
  }, [documentId])

  const generate = async () => {
    setStage('generating')
    try {
      const res = await questionnaireApi.generate(documentId, config.num_questions)
      setQuestionnaire(res.data)
      setStage('taking')
      methods.reset({ answers: {} })
    } catch (err) {
      toast.error(err.response?.data?.detail || 'Generation failed')
      setStage('config')
    }
  }

  const onSubmit = async (data) => {
    if (!questionnaire) return
    setStage('submitting')
    try {
      const answers = {}
      questionnaire.questions.forEach((q, i) => {
        const raw = data.answers[i]
        answers[q.id] = q.question_type === 'checkbox'
          ? Object.values(raw || {}).filter(Boolean)
          : raw
      })
      const res = await questionnaireApi.submit(questionnaire.id, answers)
      navigate(`/results/${questionnaire.id}/${res.data.id}`)
    } catch {
      toast.error('Submission failed')
      setStage('taking')
    }
  }

  const toggleType = (val) =>
    setConfig((c) => ({
      ...c,
      types: c.types.includes(val) ? c.types.filter((t) => t !== val) : [...c.types, val],
    }))

  return (
    <div className="min-h-screen bg-gray-50">
      <Navbar />
      <main className="pt-14 max-w-3xl mx-auto px-4 py-8">
        {/* Back */}
        <button onClick={() => navigate(`/chat/${documentId}`)} className="btn-ghost text-xs mb-6">
          <ChevronLeft className="w-3.5 h-3.5" /> Back to chat
        </button>

        <div className="flex items-center gap-3 mb-6">
          <div className="w-10 h-10 rounded-xl bg-brand-100 flex items-center justify-center">
            <ClipboardList className="w-5 h-5 text-brand-600" />
          </div>
          <div>
            <h1 className="text-lg font-bold text-gray-900">Generate questionnaire</h1>
            <p className="text-xs text-gray-400 truncate max-w-sm">{doc?.filename}</p>
          </div>
        </div>

        {/* Config stage */}
        {stage === 'config' && (
          <div className="card p-6 space-y-6 animate-fade-in">
            <div className="grid grid-cols-2 gap-4">
              <div>
                <label className="label">Number of questions</label>
                <input
                  type="number"
                  min={1} max={20}
                  value={config.num_questions}
                  onChange={(e) => setConfig((c) => ({ ...c, num_questions: Number(e.target.value) }))}
                  className="input"
                />
              </div>
              <div>
                <label className="label">Difficulty</label>
                <select
                  value={config.difficulty}
                  onChange={(e) => setConfig((c) => ({ ...c, difficulty: e.target.value }))}
                  className="input"
                >
                  <option value="easy">Easy</option>
                  <option value="medium">Medium</option>
                  <option value="hard">Hard</option>
                </select>
              </div>
            </div>

            <div>
              <label className="label">Question types</label>
              <div className="flex flex-wrap gap-2 mt-1">
                {Q_TYPE_OPTIONS.map((t) => (
                  <button
                    key={t.value}
                    type="button"
                    onClick={() => toggleType(t.value)}
                    className={`px-3 py-1.5 rounded-lg border text-xs font-medium transition-colors ${
                      config.types.includes(t.value)
                        ? 'bg-brand-600 text-white border-brand-600'
                        : 'bg-white text-gray-600 border-gray-200 hover:border-brand-300'
                    }`}
                  >
                    {t.label}
                  </button>
                ))}
              </div>
              {config.types.length === 0 && (
                <p className="text-xs text-red-400 mt-1">Select at least one type</p>
              )}
            </div>

            <div>
              <label className="label">Topic focus <span className="text-gray-400 font-normal">(optional)</span></label>
              <input
                className="input"
                placeholder="e.g. Chapter 3, Key concepts, Dates and events…"
                value={config.topic_focus}
                onChange={(e) => setConfig((c) => ({ ...c, topic_focus: e.target.value }))}
              />
            </div>

            <button
              onClick={generate}
              disabled={config.types.length === 0}
              className="btn-primary w-full justify-center py-2.5"
            >
              <Sparkles className="w-4 h-4" />
              Generate questionnaire
            </button>
          </div>
        )}

        {/* Generating */}
        {stage === 'generating' && (
          <div className="card p-12 flex flex-col items-center gap-4 animate-fade-in">
            <Loader2 className="w-10 h-10 text-brand-500 animate-spin" />
            <p className="text-sm font-medium text-gray-700">Generating questions from your document…</p>
            <p className="text-xs text-gray-400">This takes about 10–20 seconds</p>
          </div>
        )}

        {/* Taking */}
        {stage === 'taking' && questionnaire && (
          <FormProvider {...methods}>
            <form onSubmit={methods.handleSubmit(onSubmit)} className="space-y-4 animate-fade-in">
              <div className="flex items-center justify-between mb-2">
                <p className="text-sm text-gray-500">
                  {questionnaire.questions.length} questions · {questionnaire.total_points} points
                </p>
                <button
                  type="button"
                  onClick={() => setStage('config')}
                  className="btn-ghost text-xs"
                >
                  <RotateCcw className="w-3.5 h-3.5" /> Regenerate
                </button>
              </div>

              {questionnaire.questions.map((q, i) => (
                <QuestionRenderer key={q.id || i} question={q} index={i} />
              ))}

              <div className="sticky bottom-4 mt-6">
                <button
                  type="submit"
                  disabled={stage === 'submitting'}
                  className="btn-primary w-full justify-center py-3 shadow-lg"
                >
                  {stage === 'submitting'
                    ? <Loader2 className="w-4 h-4 animate-spin" />
                    : <><Send className="w-4 h-4" /> Submit answers</>
                  }
                </button>
              </div>
            </form>
          </FormProvider>
        )}
      </main>
    </div>
  )
}
