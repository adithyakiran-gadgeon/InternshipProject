import { Loader2, AlertTriangle, X } from 'lucide-react'
import clsx from 'clsx'

// ── Spinner ──────────────────────────────────────────────────────────────────
export function Spinner({ className = 'w-6 h-6', color = 'text-brand-600' }) {
  return <Loader2 className={clsx('animate-spin', color, className)} />
}

// ── Full-page loader ─────────────────────────────────────────────────────────
export function PageLoader({ message = 'Loading…' }) {
  return (
    <div className="fixed inset-0 flex flex-col items-center justify-center bg-white z-50 gap-3">
      <Spinner className="w-8 h-8" />
      <p className="text-sm text-gray-500">{message}</p>
    </div>
  )
}

// ── Empty state ──────────────────────────────────────────────────────────────
export function EmptyState({ icon: Icon, title, description, action }) {
  return (
    <div className="flex flex-col items-center justify-center py-20 text-center px-4">
      {Icon && (
        <div className="w-16 h-16 rounded-2xl bg-gray-50 flex items-center justify-center mb-4">
          <Icon className="w-8 h-8 text-gray-300" />
        </div>
      )}
      <p className="font-semibold text-gray-700 mb-1">{title}</p>
      {description && <p className="text-sm text-gray-400 max-w-xs mb-4">{description}</p>}
      {action}
    </div>
  )
}

// ── Confirm modal ─────────────────────────────────────────────────────────────
export function ConfirmModal({ open, title, description, confirmLabel = 'Confirm', danger = false, onConfirm, onCancel }) {
  if (!open) return null
  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/30 backdrop-blur-sm px-4">
      <div className="bg-white rounded-2xl shadow-xl w-full max-w-sm p-6 animate-slide-up">
        <div className="flex items-start gap-3 mb-4">
          <div className={clsx('w-9 h-9 rounded-full flex items-center justify-center shrink-0',
            danger ? 'bg-red-50' : 'bg-amber-50')}>
            <AlertTriangle className={clsx('w-5 h-5', danger ? 'text-red-500' : 'text-amber-500')} />
          </div>
          <div>
            <p className="font-semibold text-gray-900 text-sm">{title}</p>
            {description && <p className="text-xs text-gray-500 mt-1 leading-relaxed">{description}</p>}
          </div>
          <button onClick={onCancel} className="ml-auto text-gray-300 hover:text-gray-500">
            <X className="w-4 h-4" />
          </button>
        </div>
        <div className="flex gap-2 justify-end">
          <button onClick={onCancel} className="btn-secondary text-sm">Cancel</button>
          <button
            onClick={onConfirm}
            className={danger ? 'btn-danger text-sm' : 'btn-primary text-sm'}
          >
            {confirmLabel}
          </button>
        </div>
      </div>
    </div>
  )
}

// ── Status badge ─────────────────────────────────────────────────────────────
export function StatusBadge({ status }) {
  const map = {
    ready:      'bg-green-50 text-green-700',
    processing: 'bg-amber-50 text-amber-700',
    failed:     'bg-red-50   text-red-700',
  }
  return (
    <span className={clsx('badge capitalize', map[status] || 'bg-gray-100 text-gray-500')}>
      {status}
    </span>
  )
}

// ── Progress bar ─────────────────────────────────────────────────────────────
export function ProgressBar({ value, max = 100, color = 'bg-brand-500' }) {
  const pct = Math.min(100, Math.round((value / max) * 100))
  return (
    <div className="h-2 bg-gray-100 rounded-full overflow-hidden">
      <div
        className={clsx('h-full rounded-full transition-all duration-500', color)}
        style={{ width: `${pct}%` }}
      />
    </div>
  )
}

// ── Skeleton ──────────────────────────────────────────────────────────────────
export function Skeleton({ className }) {
  return <div className={clsx('animate-pulse bg-gray-100 rounded-lg', className)} />
}
