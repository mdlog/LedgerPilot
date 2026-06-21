import type { ReactNode } from 'react'

interface Props {
  title: string
  count?: number
  action?: ReactNode
  children: ReactNode
  className?: string
  bodyClassName?: string
}

export default function Section({
  title,
  count,
  action,
  children,
  className,
  bodyClassName,
}: Props) {
  return (
    <section className={`card overflow-hidden ${className ?? ''}`}>
      <div className="flex items-center justify-between gap-3 border-b border-slate-100 px-5 py-3.5">
        <h3 className="flex items-center gap-2 text-sm font-bold text-navy-900">
          {title}
          {count != null && (
            <span className="tnum rounded-full bg-slate-100 px-2 py-0.5 text-xs font-semibold text-slate-500">
              {count}
            </span>
          )}
        </h3>
        {action}
      </div>
      <div className={`px-5 py-4 ${bodyClassName ?? ''}`}>{children}</div>
    </section>
  )
}
