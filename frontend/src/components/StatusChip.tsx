import type { DocStatus, FieldStatus, FlagSeverity } from '../lib/api'
import {
  docStatusTokens,
  fieldStatusTokens,
  severityTokens,
} from '../lib/format'

function Dot({ className, pulse }: { className: string; pulse?: boolean }) {
  return (
    <span
      className={`h-1.5 w-1.5 rounded-full ${className} ${
        pulse ? 'animate-pulse' : ''
      }`}
      aria-hidden
    />
  )
}

/** Turn a `text-emerald-700` token into a matching `bg-emerald-500` dot color. */
function dotColor(textClass: string): string {
  return textClass.replace('text-', 'bg-').replace(/-700$/, '-500')
}

export function DocStatusChip({ status }: { status: DocStatus }) {
  const t = docStatusTokens(status)
  const isProcessing = status === 'PROCESSING'
  return (
    <span className={`chip border ${t.bg} ${t.text} ${t.border}`}>
      <Dot
        className={isProcessing ? 'bg-slate-400' : dotColor(t.text)}
        pulse={isProcessing}
      />
      {t.label}
    </span>
  )
}

export function FieldStatusChip({ status }: { status: FieldStatus }) {
  const t = fieldStatusTokens(status)
  return (
    <span className={`chip border ${t.bg} ${t.text} ${t.border}`}>
      <Dot className={dotColor(t.text)} />
      {t.label}
    </span>
  )
}

export function SeverityChip({ severity }: { severity: FlagSeverity }) {
  const t = severityTokens(severity)
  return (
    <span className={`chip border ${t.bg} ${t.text} ${t.border}`}>
      <Dot className={dotColor(t.text)} />
      {t.label}
    </span>
  )
}
