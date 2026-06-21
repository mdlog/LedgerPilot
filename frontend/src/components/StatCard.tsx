import type { ReactNode } from 'react'

interface Props {
  label: string
  value: ReactNode
  hint?: string
  icon?: ReactNode
  accent?: 'navy' | 'emerald' | 'amber' | 'red' | 'teal'
  children?: ReactNode
}

const ACCENTS: Record<NonNullable<Props['accent']>, string> = {
  navy: 'text-navy-700 bg-navy-50',
  emerald: 'text-emerald-700 bg-emerald-50',
  amber: 'text-amber-700 bg-amber-50',
  red: 'text-red-700 bg-red-50',
  teal: 'text-teal-700 bg-teal-50',
}

export default function StatCard({
  label,
  value,
  hint,
  icon,
  accent = 'navy',
  children,
}: Props) {
  return (
    <div className="card card-hover flex flex-col p-5">
      <div className="flex items-start justify-between gap-3">
        <div className="min-w-0">
          <p className="label-key">{label}</p>
          <p className="tnum mt-2 text-3xl font-bold tracking-tight text-navy-900">
            {value}
          </p>
        </div>
        {icon && (
          <div
            className={`flex h-9 w-9 shrink-0 items-center justify-center rounded-lg ${ACCENTS[accent]}`}
          >
            {icon}
          </div>
        )}
      </div>
      {hint && <p className="mt-1.5 text-xs text-slate-400">{hint}</p>}
      {children && <div className="mt-3">{children}</div>}
    </div>
  )
}
