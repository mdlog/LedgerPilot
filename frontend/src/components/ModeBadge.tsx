interface Props {
  mode: string | null
  className?: string
  variant?: 'dark' | 'light'
}

/**
 * Shows whether the backend is running in deterministic "replay" mode
 * or against a live model.
 *  - dark  : for placement on the navy sidebar
 *  - light : for placement on the white top bar
 */
export default function ModeBadge({
  mode,
  className,
  variant = 'dark',
}: Props) {
  const m = (mode || '').toLowerCase()
  const isReplay = m.includes('replay') || m.includes('demo')
  const isLive = m.includes('live')

  const dot = isLive
    ? 'bg-emerald-400'
    : isReplay
      ? 'bg-amber-400'
      : 'bg-slate-400'

  const label = mode
    ? mode.charAt(0).toUpperCase() + mode.slice(1)
    : 'Unknown'

  const shell =
    variant === 'light'
      ? 'border-slate-200 bg-slate-100 text-slate-700'
      : 'border-white/15 bg-white/10 text-white/90 backdrop-blur'

  return (
    <span
      className={`inline-flex items-center gap-2 rounded-full border px-3 py-1 text-xs font-semibold ${shell} ${
        className ?? ''
      }`}
      title={`Backend mode: ${label}`}
    >
      <span className="relative flex h-2 w-2">
        {isLive && (
          <span
            className={`absolute inline-flex h-full w-full animate-ping rounded-full ${dot} opacity-75`}
          />
        )}
        <span className={`relative inline-flex h-2 w-2 rounded-full ${dot}`} />
      </span>
      {isReplay ? 'Replay' : isLive ? 'Live' : label} mode
    </span>
  )
}
