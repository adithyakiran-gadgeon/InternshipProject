import { useState } from 'react'
import { Sparkles } from 'lucide-react'

const Q_TYPES = [
  { value: 'multiple_choice', label: 'Multiple choice' },
  { value: 'checkbox',        label: 'Select all that apply' },
  { value: 'short_answer',    label: 'Short answer' },
  { value: 'long_answer',     label: 'Long answer' },
]

export default function GenerateConfig({ onGenerate, loading }) {
  const [config, setConfig] = useState({
    num_questions: 5,
    difficulty: 'medium',
    types: ['multiple_choice', 'short_answer'],
    topic_focus: '',
  })

  const toggleType = (val) =>
    setConfig((c) => ({
      ...c,
      types: c.types.includes(val)
        ? c.types.filter((t) => t !== val)
        : [...c.types, val],
    }))

  return (
    <div className="space-y-5">
      <div className="grid grid-cols-2 gap-4">
        <div>
          <label className="label">Questions</label>
          <input
            type="number" min={1} max={20}
            className="input"
            value={config.num_questions}
            onChange={(e) => setConfig((c) => ({ ...c, num_questions: +e.target.value }))}
          />
        </div>
        <div>
          <label className="label">Difficulty</label>
          <select
            className="input"
            value={config.difficulty}
            onChange={(e) => setConfig((c) => ({ ...c, difficulty: e.target.value }))}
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
          {Q_TYPES.map((t) => (
            <button
              key={t.value}
              type="button"
              onClick={() => toggleType(t.value)}
              className={`px-3 py-1.5 rounded-lg border text-xs font-medium transition-all ${
                config.types.includes(t.value)
                  ? 'bg-brand-600 text-white border-brand-600 shadow-sm'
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
        <label className="label">
          Topic focus <span className="text-gray-400 font-normal">(optional)</span>
        </label>
        <input
          className="input"
          placeholder="e.g. Key definitions, Chapter 2, Historical events…"
          value={config.topic_focus}
          onChange={(e) => setConfig((c) => ({ ...c, topic_focus: e.target.value }))}
        />
      </div>

      <button
        onClick={() => onGenerate(config)}
        disabled={config.types.length === 0 || loading}
        className="btn-primary w-full justify-center py-2.5"
      >
        <Sparkles className="w-4 h-4" />
        {loading ? 'Generating…' : 'Generate questionnaire'}
      </button>
    </div>
  )
}
