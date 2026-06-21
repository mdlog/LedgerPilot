import { useCallback, useEffect, useState } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import api from '../lib/api'
import type { DocumentSummary } from '../lib/api'
import { formatDateTime, formatMoney } from '../lib/format'
import PageHeader from '../components/PageHeader'
import { DocStatusChip } from '../components/StatusChip'
import { ErrorState, LoadingState, EmptyState } from '../components/Feedback'
import { FlagIcon, ArrowRightIcon, CheckIcon } from '../components/Icons'

export default function Approvals() {
  const navigate = useNavigate()
  const [items, setItems] = useState<DocumentSummary[]>([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)

  const load = useCallback(async () => {
    setError(null)
    try {
      setItems(await api.approvals())
    } catch (e) {
      setError((e as Error).message)
    } finally {
      setLoading(false)
    }
  }, [])

  useEffect(() => {
    load()
  }, [load])

  return (
    <>
      <PageHeader
        title="Approval Queue"
        subtitle="Invoices the autopilot wasn't confident enough to post on its own."
        actions={
          items.length > 0 ? (
            <span className="chip border border-amber-200 bg-amber-50 text-amber-700">
              {items.length} awaiting review
            </span>
          ) : undefined
        }
      />

      {loading ? (
        <LoadingState label="Loading approval queue…" />
      ) : error ? (
        <ErrorState message={error} onRetry={load} />
      ) : items.length === 0 ? (
        <EmptyState
          icon={<CheckIcon className="h-6 w-6 text-emerald-500" />}
          title="Queue is clear"
          description="Nothing needs a human right now. Confident invoices post themselves."
          action={
            <Link to="/" className="btn-ghost">
              Back to dashboard
            </Link>
          }
        />
      ) : (
        <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-3">
          {items.map((doc) => (
            <button
              key={doc.id}
              onClick={() => navigate(`/documents/${doc.id}`)}
              className="card card-hover group flex flex-col p-5 text-left"
            >
              <div className="flex items-start justify-between gap-3">
                <div className="min-w-0">
                  <p className="truncate text-base font-bold text-navy-900">
                    {doc.vendor_name || 'Unknown vendor'}
                  </p>
                  <p className="truncate text-xs text-slate-400">
                    {doc.filename}
                  </p>
                </div>
                <DocStatusChip status={doc.status} />
              </div>

              <div className="mt-4 flex items-end justify-between">
                <div>
                  <p className="label-key">Total</p>
                  <p className="tnum mt-0.5 text-2xl font-bold text-navy-900">
                    {formatMoney(doc.total_amount, doc.currency)}
                  </p>
                </div>
                {doc.flag_count > 0 && (
                  <span className="inline-flex items-center gap-1.5 rounded-lg border border-red-200 bg-red-50 px-2.5 py-1 text-xs font-semibold text-red-700">
                    <FlagIcon className="h-3.5 w-3.5" />
                    {doc.flag_count} flag{doc.flag_count > 1 ? 's' : ''}
                  </span>
                )}
              </div>

              <div className="mt-4 flex items-center justify-between border-t border-slate-100 pt-3">
                <span className="text-xs text-slate-400">
                  {formatDateTime(doc.created_at)}
                </span>
                <span className="inline-flex items-center gap-1 text-sm font-semibold text-navy-600 group-hover:text-navy-800">
                  Review <ArrowRightIcon className="h-3.5 w-3.5" />
                </span>
              </div>
            </button>
          ))}
        </div>
      )}
    </>
  )
}
