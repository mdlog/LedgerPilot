import { useCallback, useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import api from '../lib/api'
import type { DocumentSummary, StatsResponse } from '../lib/api'
import { formatTokens, pct, flagTypeLabel } from '../lib/format'
import type { FlagType } from '../lib/api'
import PageHeader from '../components/PageHeader'
import StatCard from '../components/StatCard'
import DemoRunner from '../components/DemoRunner'
import DocumentsTable from '../components/DocumentsTable'
import { ErrorState, LoadingState } from '../components/Feedback'
import {
  DocumentsIcon,
  CheckIcon,
  ApprovalsIcon,
  ShieldIcon,
  CoinIcon,
  ArrowRightIcon,
} from '../components/Icons'

export default function Dashboard() {
  const [stats, setStats] = useState<StatsResponse | null>(null)
  const [docs, setDocs] = useState<DocumentSummary[]>([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)

  const load = useCallback(async () => {
    setError(null)
    try {
      const [s, d] = await Promise.all([api.stats(), api.documents()])
      setStats(s)
      setDocs(d)
    } catch (e) {
      setError((e as Error).message)
    } finally {
      setLoading(false)
    }
  }, [])

  useEffect(() => {
    load()
  }, [load])

  if (loading) return <LoadingState label="Loading dashboard…" />
  if (error)
    return (
      <>
        <PageHeader title="Dashboard" />
        <ErrorState message={error} onRetry={load} />
      </>
    )

  const errorTypes = stats
    ? Object.entries(stats.errors_by_type).filter(([, v]) => v > 0)
    : []

  // auto_rate may arrive as a fraction (0..1) or already as a percentage.
  const autoRatePct = stats
    ? Math.min(100, stats.auto_rate <= 1 ? stats.auto_rate * 100 : stats.auto_rate)
    : 0

  return (
    <>
      <PageHeader
        title="Dashboard"
        subtitle="Impact at a glance — what posted itself, and what needed a human."
      />

      {/* Impact tally */}
      {stats && (
        <div className="grid grid-cols-2 gap-4 lg:grid-cols-3 xl:grid-cols-5">
          <StatCard
            label="Total processed"
            value={stats.total}
            icon={<DocumentsIcon className="h-5 w-5" />}
            accent="navy"
            hint={`${stats.posted} posted to ERP`}
          />
          <StatCard
            label="Auto-rate"
            value={pct(autoRatePct)}
            icon={<CheckIcon className="h-5 w-5" />}
            accent="emerald"
            hint={`${stats.auto_approved} auto-approved`}
          >
            <div className="h-1.5 overflow-hidden rounded-full bg-slate-200">
              <div
                className="h-full rounded-full bg-emerald-500 transition-all duration-700"
                style={{ width: `${autoRatePct}%` }}
              />
            </div>
          </StatCard>
          <StatCard
            label="Needs review"
            value={stats.needs_review}
            icon={<ApprovalsIcon className="h-5 w-5" />}
            accent="amber"
            hint="Routed to humans"
          >
            {stats.needs_review > 0 && (
              <Link
                to="/approvals"
                className="inline-flex items-center gap-1 text-xs font-semibold text-amber-700 hover:text-amber-800"
              >
                Open queue <ArrowRightIcon className="h-3 w-3" />
              </Link>
            )}
          </StatCard>
          <StatCard
            label="Errors caught"
            value={stats.errors_caught}
            icon={<ShieldIcon className="h-5 w-5" />}
            accent="red"
            hint="Before they hit the ledger"
          >
            {errorTypes.length > 0 && (
              <div className="flex flex-wrap gap-1.5">
                {errorTypes.map(([type, count]) => (
                  <span
                    key={type}
                    className="inline-flex items-center gap-1 rounded-md bg-red-50 px-1.5 py-0.5 text-[11px] font-semibold text-red-700"
                    title={flagTypeLabel(type as FlagType)}
                  >
                    {flagTypeLabel(type as FlagType)}
                    <span className="tnum text-red-500">{count}</span>
                  </span>
                ))}
              </div>
            )}
          </StatCard>
          <StatCard
            label="Tokens used"
            value={formatTokens(stats.tokens)}
            icon={<CoinIcon className="h-5 w-5" />}
            accent="teal"
            hint="Model spend across all docs"
          />
        </div>
      )}

      {/* Demo runner */}
      <div className="mt-7">
        <DemoRunner onChanged={load} />
      </div>

      {/* Recent documents */}
      <div className="mt-7">
        <div className="mb-3 flex items-center justify-between">
          <h3 className="text-base font-bold text-navy-900">
            Recent documents
          </h3>
          <Link
            to="/documents"
            className="inline-flex items-center gap-1 text-sm font-semibold text-navy-600 hover:text-navy-800"
          >
            View all <ArrowRightIcon className="h-3.5 w-3.5" />
          </Link>
        </div>
        <div className="card overflow-hidden">
          <DocumentsTable
            documents={docs.slice(0, 8)}
            emptyLabel="No documents yet — run a demo above to get started."
          />
        </div>
      </div>
    </>
  )
}
