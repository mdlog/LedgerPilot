import type { Decision, DocStatus } from '../lib/api'
import { docStatusTokens } from '../lib/format'
import { SparkIcon } from './Icons'

interface Props {
  decision: Decision
  rationale: string | null
  status: DocStatus
}

const DECISION_COPY: Record<string, { label: string; tone: string }> = {
  AUTO_APPROVE: {
    label: 'Auto-approve',
    tone: 'Confidence cleared the bar — posted without a human.',
  },
  NEEDS_REVIEW: {
    label: 'Needs review',
    tone: 'Something was uncertain, so the autopilot asked for a human.',
  },
  REJECT: {
    label: 'Reject',
    tone: 'High-risk signals — recommended against posting.',
  },
}

export default function RationalePanel({ decision, rationale, status }: Props) {
  const t = docStatusTokens(status)
  const copy = decision ? DECISION_COPY[decision] : null

  return (
    <div className="overflow-hidden rounded-xl border border-navy-200 bg-gradient-to-br from-navy-900 to-navy-800 text-white shadow-panel">
      <div className="flex items-center gap-2.5 border-b border-white/10 px-5 py-3.5">
        <div className="flex h-7 w-7 items-center justify-center rounded-lg bg-white/10">
          <SparkIcon className="h-4 w-4 text-emerald-300" />
        </div>
        <div className="flex-1">
          <p className="text-[11px] font-semibold uppercase tracking-wider text-white/50">
            Agent rationale
          </p>
        </div>
        {decision && (
          <span
            className={`chip border ${t.bg} ${t.text} ${t.border}`}
          >
            {copy?.label || decision}
          </span>
        )}
      </div>
      <div className="px-5 py-4">
        {rationale ? (
          <p className="text-[15px] leading-relaxed text-white/90">
            {rationale}
          </p>
        ) : (
          <p className="text-sm italic text-white/50">
            No rationale recorded for this document.
          </p>
        )}
        {copy && (
          <p className="mt-3 border-t border-white/10 pt-3 text-xs text-white/45">
            {copy.tone}
          </p>
        )}
      </div>
    </div>
  )
}
