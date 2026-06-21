import type { FlagOut } from '../lib/api'
import { flagTypeLabel, severityTokens } from '../lib/format'
import { SeverityChip } from './StatusChip'
import { FlagIcon } from './Icons'

export default function FlagsBanner({ flags }: { flags: FlagOut[] }) {
  if (!flags || flags.length === 0) return null

  // Sort: critical -> warning -> info
  const order = { critical: 0, warning: 1, info: 2 } as const
  const sorted = [...flags].sort(
    (a, b) => order[a.severity] - order[b.severity],
  )
  const hasCritical = flags.some((f) => f.severity === 'critical')

  return (
    <div
      className={`rounded-xl border p-4 ${
        hasCritical
          ? 'border-red-300 bg-red-50'
          : 'border-amber-300 bg-amber-50'
      }`}
    >
      <div className="mb-2.5 flex items-center gap-2">
        <FlagIcon
          className={`h-4 w-4 ${hasCritical ? 'text-red-600' : 'text-amber-600'}`}
        />
        <h3
          className={`text-sm font-bold ${
            hasCritical ? 'text-red-800' : 'text-amber-800'
          }`}
        >
          {flags.length} risk flag{flags.length > 1 ? 's' : ''} detected
        </h3>
      </div>
      <ul className="space-y-2">
        {sorted.map((flag, i) => {
          const t = severityTokens(flag.severity)
          return (
            <li
              key={`${flag.type}-${i}`}
              className={`flex items-start gap-3 rounded-lg border bg-white/70 p-2.5 ${t.border}`}
            >
              <SeverityChip severity={flag.severity} />
              <div className="min-w-0 flex-1">
                <p className={`text-sm font-semibold ${t.text}`}>
                  {flagTypeLabel(flag.type)}
                </p>
                <p className="mt-0.5 text-sm leading-snug text-slate-600">
                  {flag.reason}
                </p>
              </div>
            </li>
          )
        })}
      </ul>
    </div>
  )
}
