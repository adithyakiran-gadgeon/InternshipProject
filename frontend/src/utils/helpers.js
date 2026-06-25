import { formatDistanceToNow, format } from 'date-fns'

export const formatRelative = (dateStr) => {
  try {
    return formatDistanceToNow(new Date(dateStr), { addSuffix: true })
  } catch {
    return dateStr
  }
}

export const formatDate = (dateStr, pattern = 'dd MMM yyyy, HH:mm') => {
  try {
    return format(new Date(dateStr), pattern)
  } catch {
    return dateStr
  }
}

export const formatBytes = (bytes) => {
  if (bytes < 1024) return `${bytes} B`
  if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`
  return `${(bytes / (1024 * 1024)).toFixed(1)} MB`
}

export const truncate = (str, n = 60) =>
  str?.length > n ? str.slice(0, n - 1) + '…' : str

export const scoreColor = (pct) =>
  pct >= 80 ? 'text-green-600' : pct >= 60 ? 'text-amber-600' : 'text-red-500'

export const scoreLabel = (pct) =>
  pct >= 90 ? 'Excellent' : pct >= 75 ? 'Good' : pct >= 60 ? 'Pass' : 'Needs work'

export const extractApiError = (err) => {
  const detail = err?.response?.data?.detail
  if (typeof detail === 'string') return detail
  if (Array.isArray(detail)) return detail.map((d) => d.msg).join(', ')
  return err?.message || 'An unexpected error occurred'
}
