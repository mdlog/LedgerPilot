import { confidenceBarColor, confidencePct } from '../lib/format'

interface Props {
  confidence: number // 0..1
  showValue?: boolean
  className?: string
}

export default function ConfidenceBar({
  confidence,
  showValue = true,
  className,
}: Props) {
  const pct = confidencePct(confidence)
  const color = confidenceBarColor(confidence)
  return (
    <div className={`flex items-center gap-2 ${className ?? ''}`}>
      <div
        className="h-1.5 flex-1 overflow-hidden rounded-full bg-slate-200"
        role="progressbar"
        aria-valuenow={pct}
        aria-valuemin={0}
        aria-valuemax={100}
        aria-label="Confidence"
      >
        <div
          className={`h-full rounded-full ${color} transition-all duration-500`}
          style={{ width: `${pct}%` }}
        />
      </div>
      {showValue && (
        <span className="tnum w-9 text-right text-xs font-semibold text-slate-500">
          {pct}%
        </span>
      )}
    </div>
  )
}
