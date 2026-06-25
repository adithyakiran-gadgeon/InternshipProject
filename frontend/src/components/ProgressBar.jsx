export default function ProgressBar({ percent = 0, label }) {
  const pct = Math.max(0, Math.min(100, percent))
  return (
    <div className="w-full">
      {label && <p className="text-xs text-gray-500 mb-1.5">{label}</p>}
      <div className="h-2 bg-gray-100 rounded-full overflow-hidden">
        <div
          className="h-full bg-brand-600 transition-all duration-500 ease-out"
          style={{ width: `${pct}%` }}
        />
      </div>
    </div>
  )
}
