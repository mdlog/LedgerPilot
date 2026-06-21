import type { FieldSignals } from '../lib/api'
import { confidencePct } from '../lib/format'

const SIGNAL_META: Array<{
  key: keyof FieldSignals
  label: string
  desc: string
}> = [
  {
    key: 'self_report',
    label: 'Self-report',
    desc: "Model's own stated confidence in this value.",
  },
  {
    key: 'format_validity',
    label: 'Format validity',
    desc: 'Does the value match the expected shape (date, currency, ID)?',
  },
  {
    key: 'arithmetic',
    label: 'Arithmetic',
    desc: 'Does it reconcile with totals and line items?',
  },
  {
    key: 'bbox_sanity',
    label: 'Bbox sanity',
    desc: 'Is the bounding box plausible and well-placed on the page?',
  },
]

function barColor(v: number): string {
  if (v >= 0.85) return 'bg-emerald-500'
  if (v >= 0.6) return 'bg-amber-500'
  return 'bg-red-500'
}

export default function SignalsBreakdown({
  signals,
}: {
  signals: FieldSignals
}) {
  return (
    <div className="space-y-2.5">
      <p className="text-[11px] font-semibold uppercase tracking-wider text-slate-400">
        Confidence signals
      </p>
      {SIGNAL_META.map((meta) => {
        const v = signals[meta.key] ?? 0
        return (
          <div key={meta.key}>
            <div className="flex items-baseline justify-between">
              <span className="text-xs font-semibold text-navy-800">
                {meta.label}
              </span>
              <span className="tnum text-xs font-semibold text-slate-500">
                {confidencePct(v)}%
              </span>
            </div>
            <div className="mt-1 h-1.5 overflow-hidden rounded-full bg-slate-200">
              <div
                className={`h-full rounded-full ${barColor(v)} transition-all duration-500`}
                style={{ width: `${confidencePct(v)}%` }}
              />
            </div>
            <p className="mt-1 text-[11px] leading-snug text-slate-400">
              {meta.desc}
            </p>
          </div>
        )
      })}
    </div>
  )
}
