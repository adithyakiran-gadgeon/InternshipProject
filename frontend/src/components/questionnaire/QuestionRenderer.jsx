import { useFormContext } from 'react-hook-form'
import clsx from 'clsx'

function MultipleChoice({ question, index }) {
  const { register, formState: { errors } } = useFormContext()
  const key = `answers.${index}`
  const error = errors?.answers?.[index]

  return (
    <div className="space-y-2">
      {question.options.map((opt, i) => (
        <label
          key={i}
          className="flex items-center gap-3 p-3 rounded-lg border border-gray-100 cursor-pointer
                     hover:bg-brand-50 hover:border-brand-200 transition-colors has-[:checked]:bg-brand-50
                     has-[:checked]:border-brand-300"
        >
          <input
            type="radio"
            {...register(key, { required: 'Please select an answer' })}
            value={opt}
            className="w-4 h-4 text-brand-600 border-gray-300 focus:ring-brand-500"
          />
          <span className="text-sm text-gray-700">{opt}</span>
        </label>
      ))}
      {error && <p className="text-xs text-red-500 mt-1">{error.message}</p>}
    </div>
  )
}

function CheckboxGroup({ question, index }) {
  const { register, formState: { errors } } = useFormContext()
  const key = `answers.${index}`
  const error = errors?.answers?.[index]

  return (
    <div className="space-y-2">
      {question.options.map((opt, i) => (
        <label
          key={i}
          className="flex items-center gap-3 p-3 rounded-lg border border-gray-100 cursor-pointer
                     hover:bg-brand-50 hover:border-brand-200 transition-colors has-[:checked]:bg-brand-50
                     has-[:checked]:border-brand-300"
        >
          <input
            type="checkbox"
            {...register(`${key}.${i}`)}
            value={opt}
            className="w-4 h-4 rounded text-brand-600 border-gray-300 focus:ring-brand-500"
          />
          <span className="text-sm text-gray-700">{opt}</span>
        </label>
      ))}
      {error && <p className="text-xs text-red-500 mt-1">Please select at least one option</p>}
    </div>
  )
}

function TextField({ question, index, long }) {
  const { register, formState: { errors } } = useFormContext()
  const key = `answers.${index}`
  const error = errors?.answers?.[index]

  return (
    <div>
      {long ? (
        <textarea
          {...register(key, {
            required: 'This field is required',
            minLength: { value: 10, message: 'Please write at least 10 characters' },
          })}
          rows={4}
          className="input resize-none"
          placeholder="Write your answer here…"
        />
      ) : (
        <input
          {...register(key, { required: 'This field is required' })}
          className="input"
          placeholder="Your answer…"
        />
      )}
      {error && <p className="text-xs text-red-500 mt-1">{error.message}</p>}
    </div>
  )
}

export default function QuestionRenderer({ question, index }) {
  const types = {
    multiple_choice: <MultipleChoice question={question} index={index} />,
    checkbox:        <CheckboxGroup  question={question} index={index} />,
    short_answer:    <TextField      question={question} index={index} long={false} />,
    long_answer:     <TextField      question={question} index={index} long={true} />,
  }

  const typeBadge = {
    multiple_choice: { label: 'Multiple choice', color: 'bg-blue-50 text-blue-700' },
    checkbox:        { label: 'Select all that apply', color: 'bg-purple-50 text-purple-700' },
    short_answer:    { label: 'Short answer', color: 'bg-amber-50 text-amber-700' },
    long_answer:     { label: 'Long answer', color: 'bg-teal-50 text-teal-700' },
  }

  const badge = typeBadge[question.type] || { label: question.type, color: 'bg-gray-50 text-gray-600' }

  return (
    <div className="card p-6 space-y-4 animate-fade-in">
      <div className="flex items-start gap-3">
        <span className="shrink-0 w-7 h-7 rounded-full bg-brand-600 text-white text-xs
                         font-semibold flex items-center justify-center mt-0.5">
          {index + 1}
        </span>
        <div className="flex-1">
          <div className="flex items-center gap-2 mb-2">
            <span className={clsx('badge', badge.color)}>{badge.label}</span>
            {question.points && (
              <span className="badge bg-gray-50 text-gray-500">{question.points} pt{question.points !== 1 ? 's' : ''}</span>
            )}
          </div>
          <p className="text-sm font-medium text-gray-900 leading-relaxed">{question.question}</p>
        </div>
      </div>
      <div className="ml-10">
        {types[question.type] || <p className="text-xs text-red-400">Unknown question type: {question.type}</p>}
      </div>
    </div>
  )
}
