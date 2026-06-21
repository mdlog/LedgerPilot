import type { AuditEntry } from '../lib/api'
import { formatTime, formatTokens } from '../lib/format'

function actorTone(actor: string): { dot: string; ring: string } {
  const a = actor.toLowerCase()
  if (a.includes('human') || a.includes('user') || a.includes('reviewer'))
    return { dot: 'bg-navy-600', ring: 'ring-navy-100' }
  if (a.includes('system') || a.includes('erp'))
    return { dot: 'bg-teal-500', ring: 'ring-teal-100' }
  // agent / model
  return { dot: 'bg-emerald-500', ring: 'ring-emerald-100' }
}

export default function AuditTimeline({ entries }: { entries: AuditEntry[] }) {
  if (!entries || entries.length === 0) {
    return (
      <p className="px-1 py-4 text-sm text-slate-400">
        No audit entries recorded yet.
      </p>
    )
  }

  return (
    <ol className="relative space-y-0">
      {entries.map((entry, i) => {
        const tone = actorTone(entry.actor)
        const isLast = i === entries.length - 1
        return (
          <li key={i} className="relative flex gap-3.5 pb-5 last:pb-0">
            {/* Rail */}
            <div className="relative flex flex-col items-center">
              <span
                className={`z-10 mt-1 h-3 w-3 rounded-full ring-4 ${tone.dot} ${tone.ring}`}
              />
              {!isLast && (
                <span className="absolute top-1 h-full w-px bg-slate-200" />
              )}
            </div>

            {/* Content */}
            <div className="min-w-0 flex-1 pb-1">
              <div className="flex flex-wrap items-baseline justify-between gap-x-3 gap-y-0.5">
                <p className="text-sm font-semibold text-navy-900">
                  {entry.action}
                </p>
                <span className="tnum text-xs text-slate-400">
                  {formatTime(entry.ts)}
                </span>
              </div>

              <p className="mt-0.5 text-xs font-medium text-slate-500">
                <span className="text-slate-600">{entry.actor}</span>
                {entry.detail ? ` · ${entry.detail}` : ''}
              </p>

              {entry.rationale && (
                <p className="mt-1.5 rounded-md border border-slate-100 bg-slate-50 px-2.5 py-1.5 text-xs leading-snug text-slate-600">
                  {entry.rationale}
                </p>
              )}

              {(entry.model ||
                entry.tokens != null ||
                entry.latency_ms != null) && (
                <div className="mt-1.5 flex flex-wrap gap-1.5">
                  {entry.model && (
                    <span className="inline-flex items-center gap-1 rounded bg-navy-50 px-1.5 py-0.5 font-mono text-[10px] font-semibold text-navy-600">
                      {entry.model}
                    </span>
                  )}
                  {entry.tokens != null && (
                    <span className="inline-flex items-center gap-1 rounded bg-teal-50 px-1.5 py-0.5 text-[10px] font-semibold text-teal-700">
                      {formatTokens(entry.tokens)} tok
                    </span>
                  )}
                  {entry.latency_ms != null && (
                    <span className="inline-flex items-center gap-1 rounded bg-slate-100 px-1.5 py-0.5 text-[10px] font-semibold text-slate-500">
                      {entry.latency_ms} ms
                    </span>
                  )}
                </div>
              )}
            </div>
          </li>
        )
      })}
    </ol>
  )
}
