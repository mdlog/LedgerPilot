import { useState } from 'react'
import type { FieldOut } from '../lib/api'
import { humanizeKey } from '../lib/format'
import ConfidenceBar from './ConfidenceBar'
import { FieldStatusChip } from './StatusChip'
import SignalsBreakdown from './SignalsBreakdown'
import { InfoIcon, ChevronIcon } from './Icons'

interface Props {
  field: FieldOut
  active: boolean
  editable: boolean
  editValue: string
  onHover: (key: string | null) => void
  onSelect: (key: string) => void
  onEdit: (key: string, value: string) => void
}

export default function FieldRow({
  field,
  active,
  editable,
  editValue,
  onHover,
  onSelect,
  onEdit,
}: Props) {
  const [showWhy, setShowWhy] = useState(false)
  const displayValue =
    field.corrected_value ?? field.value ?? '—'
  const wasCorrected =
    field.corrected_value != null && field.corrected_value !== field.value

  return (
    <div
      onMouseEnter={() => onHover(field.key)}
      onMouseLeave={() => onHover(null)}
      onClick={() => onSelect(field.key)}
      className={`scroll-mt-4 rounded-lg border p-3 transition-colors ${
        active
          ? 'border-navy-400 bg-navy-50/60 ring-1 ring-navy-300'
          : 'border-slate-200 bg-white hover:border-slate-300'
      }`}
    >
      <div className="flex items-start justify-between gap-3">
        <div className="min-w-0 flex-1">
          <div className="flex items-center gap-2">
            <span className="label-key">{humanizeKey(field.key)}</span>
            <FieldStatusChip status={field.status} />
          </div>
          <p className="mt-1 break-words text-[15px] font-semibold text-navy-900">
            {displayValue}
            {wasCorrected && (
              <span className="ml-2 align-middle text-xs font-medium text-emerald-600">
                (edited)
              </span>
            )}
          </p>
          {field.raw_text && field.raw_text !== displayValue && (
            <p className="mt-0.5 truncate text-xs text-slate-400">
              Raw: “{field.raw_text}”
            </p>
          )}
        </div>

        <button
          onClick={(e) => {
            e.stopPropagation()
            setShowWhy((s) => !s)
          }}
          className={`flex shrink-0 items-center gap-1 rounded-md px-2 py-1 text-xs font-semibold transition-colors ${
            showWhy
              ? 'bg-navy-100 text-navy-700'
              : 'text-slate-400 hover:bg-slate-100 hover:text-navy-600'
          }`}
          aria-expanded={showWhy}
        >
          <InfoIcon className="h-3.5 w-3.5" />
          Why
          <ChevronIcon
            className={`h-3 w-3 transition-transform ${
              showWhy ? 'rotate-90' : ''
            }`}
          />
        </button>
      </div>

      {/* Confidence bar */}
      <div className="mt-2.5">
        <ConfidenceBar confidence={field.confidence} />
      </div>

      {/* Inline edit for REVIEW / BLOCK */}
      {editable && (
        <div className="mt-3" onClick={(e) => e.stopPropagation()}>
          <label className="label-key">Correct value</label>
          <input
            className="input mt-1"
            value={editValue}
            placeholder={field.value ?? 'Enter correct value'}
            onChange={(e) => onEdit(field.key, e.target.value)}
          />
        </div>
      )}

      {/* "Why" popover — signals breakdown */}
      {showWhy && (
        <div
          className="mt-3 animate-fade-in rounded-lg border border-slate-200 bg-slate-50 p-3"
          onClick={(e) => e.stopPropagation()}
        >
          <SignalsBreakdown signals={field.signals} />
        </div>
      )}
    </div>
  )
}
