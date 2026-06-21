import { useCallback, useEffect, useMemo, useState } from 'react'
import { Link, useParams } from 'react-router-dom'
import api from '../lib/api'
import type {
  AuditEntry,
  DecisionAction,
  DocumentDetail,
  FieldCorrection,
  OverlayResponse,
} from '../lib/api'
import {
  docStatusTokens,
  formatDateTime,
  formatMoney,
} from '../lib/format'
import { DocStatusChip } from '../components/StatusChip'
import InvoiceOverlay from '../components/InvoiceOverlay'
import FlagsBanner from '../components/FlagsBanner'
import RationalePanel from '../components/RationalePanel'
import FieldRow from '../components/FieldRow'
import LineItemsTable from '../components/LineItemsTable'
import AuditTimeline from '../components/AuditTimeline'
import ActionBar from '../components/ActionBar'
import PostedBanner from '../components/PostedBanner'
import Section from '../components/Section'
import { ErrorState, LoadingState, Spinner } from '../components/Feedback'
import { ChevronIcon, ReceiptIcon, ArrowRightIcon } from '../components/Icons'

export default function DocumentDetailPage() {
  const { id } = useParams<{ id: string }>()

  const [doc, setDoc] = useState<DocumentDetail | null>(null)
  const [overlay, setOverlay] = useState<OverlayResponse | null>(null)
  const [audit, setAudit] = useState<AuditEntry[]>([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)

  const [activeKey, setActiveKey] = useState<string | null>(null)
  const [edits, setEdits] = useState<Record<string, string>>({})
  const [busy, setBusy] = useState<DecisionAction | null>(null)
  const [posting, setPosting] = useState(false)
  const [actionError, setActionError] = useState<string | null>(null)

  const load = useCallback(
    async (showLoader = true) => {
      if (!id) return
      if (showLoader) setLoading(true)
      setError(null)
      try {
        const [d, o, a] = await Promise.all([
          api.document(id),
          api.overlay(id).catch(() => null),
          api.audit(id).catch(() => [] as AuditEntry[]),
        ])
        setDoc(d)
        setOverlay(o)
        setAudit(a)
        setEdits({})
      } catch (e) {
        setError((e as Error).message)
      } finally {
        setLoading(false)
      }
    },
    [id],
  )

  useEffect(() => {
    load()
  }, [load])

  const hasEdits = useMemo(
    () => Object.values(edits).some((v) => v.trim().length > 0),
    [edits],
  )

  function handleEdit(key: string, value: string) {
    setEdits((prev) => ({ ...prev, [key]: value }))
  }

  async function handleDecision(action: DecisionAction) {
    if (!id) return
    setBusy(action)
    setActionError(null)
    try {
      const corrections: FieldCorrection[] =
        action === 'edit_approve'
          ? Object.entries(edits)
              .filter(([, v]) => v.trim().length > 0)
              .map(([key, corrected_value]) => ({
                key,
                corrected_value: corrected_value.trim(),
              }))
          : []
      await api.decision(id, action, corrections)
      await load(false)
    } catch (e) {
      setActionError((e as Error).message)
    } finally {
      setBusy(null)
    }
  }

  async function handlePost() {
    if (!id) return
    setPosting(true)
    setActionError(null)
    try {
      await api.post(id)
      await load(false)
    } catch (e) {
      setActionError((e as Error).message)
    } finally {
      setPosting(false)
    }
  }

  if (loading) return <LoadingState label="Loading document…" />
  if (error)
    return (
      <>
        <BackLink />
        <ErrorState message={error} onRetry={() => load()} />
      </>
    )
  if (!doc) return null

  const t = docStatusTokens(doc.status)
  const overlayBoxes = overlay?.boxes ?? []
  const needsReview = doc.status === 'NEEDS_REVIEW'
  const canPost = doc.status === 'AUTO_APPROVED'

  return (
    <>
      <BackLink />

      {/* Header */}
      <div className="mb-5 flex flex-col gap-3 sm:flex-row sm:items-start sm:justify-between">
        <div className="flex items-start gap-3">
          <div
            className={`flex h-11 w-11 shrink-0 items-center justify-center rounded-xl border ${t.bg} ${t.text} ${t.border}`}
          >
            <ReceiptIcon className="h-5 w-5" />
          </div>
          <div className="min-w-0">
            <h2 className="truncate text-xl font-bold tracking-tight text-navy-900">
              {primaryVendor(doc) || doc.filename}
            </h2>
            <p className="mt-0.5 flex flex-wrap items-center gap-x-3 gap-y-0.5 text-xs text-slate-400">
              <span className="truncate">{doc.filename}</span>
              <span>·</span>
              <span>Doc #{doc.id}</span>
              <span>·</span>
              <span>{formatDateTime(doc.created_at)}</span>
            </p>
          </div>
        </div>
        <div className="flex items-center gap-3">
          <div className="text-right">
            <p className="label-key">Total</p>
            <p className="tnum text-xl font-bold text-navy-900">
              {formatMoney(primaryTotal(doc), doc.currency)}
            </p>
          </div>
          <DocStatusChip status={doc.status} />
        </div>
      </div>

      {actionError && (
        <div className="mb-4 rounded-lg border border-red-200 bg-red-50 px-3 py-2 text-sm text-red-700">
          {actionError}
        </div>
      )}

      {/* Split layout */}
      <div className="grid gap-6 lg:grid-cols-[minmax(0,1fr)_minmax(0,1.05fr)]">
        {/* LEFT — invoice + overlay */}
        <div className="lg:sticky lg:top-24 lg:self-start">
          <Section
            title="Document"
            action={
              <span className="hidden items-center gap-3 text-[11px] font-medium text-slate-400 sm:flex">
                <Legend color="bg-emerald-500" label="Auto" />
                <Legend color="bg-amber-500" label="Review" />
                <Legend color="bg-red-500" label="Block" />
              </span>
            }
            bodyClassName="!p-3"
          >
            <div className="rounded-lg border border-slate-200 bg-slate-50 p-2">
              <InvoiceOverlay
                sourceUri={doc.source_uri}
                boxes={overlayBoxes}
                activeKey={activeKey}
                onHover={setActiveKey}
                onSelect={(k) => {
                  setActiveKey(k)
                  scrollToField(k)
                }}
              />
            </div>
            <p className="mt-2 px-1 text-[11px] text-slate-400">
              Hover a box or a field to cross-highlight. Boxes are colored by
              field status.
            </p>
          </Section>
        </div>

        {/* RIGHT — flags, rationale, fields, actions, line items, audit */}
        <div className="space-y-5">
          {/* Posted banner */}
          {doc.status === 'POSTED' && doc.transaction_id && (
            <PostedBanner transactionId={doc.transaction_id} />
          )}

          {/* Flags */}
          <FlagsBanner flags={doc.flags} />

          {/* Rationale */}
          <RationalePanel
            decision={doc.decision}
            rationale={doc.rationale}
            status={doc.status}
          />

          {/* Action bar */}
          {needsReview && (
            <div className="card border-navy-200 p-4">
              <div className="mb-3 flex items-center justify-between">
                <p className="text-sm font-bold text-navy-900">
                  Your decision
                </p>
                {hasEdits && (
                  <span className="chip border border-emerald-200 bg-emerald-50 text-emerald-700">
                    {
                      Object.values(edits).filter((v) => v.trim().length > 0)
                        .length
                    }{' '}
                    field edit(s)
                  </span>
                )}
              </div>
              <ActionBar
                hasEdits={hasEdits}
                busy={busy}
                onDecision={handleDecision}
              />
              <p className="mt-2.5 text-[11px] text-slate-400">
                Edit any flagged field below, then “Edit &amp; Approve” to post
                your corrections. Otherwise “Approve” accepts the extraction as
                is.
              </p>
            </div>
          )}

          {/* Post to ERP (auto-approved, not yet posted) */}
          {canPost && (
            <div className="card flex items-center justify-between gap-3 border-emerald-200 bg-emerald-50/50 p-4">
              <div>
                <p className="text-sm font-bold text-navy-900">
                  Ready to post
                </p>
                <p className="text-xs text-slate-500">
                  Auto-approved — send this to the ERP.
                </p>
              </div>
              <button
                className="btn-emerald"
                onClick={handlePost}
                disabled={posting}
              >
                {posting ? (
                  <Spinner className="h-4 w-4" />
                ) : (
                  <ArrowRightIcon className="h-4 w-4" />
                )}
                Post to ERP
              </button>
            </div>
          )}

          {/* Fields */}
          <Section title="Extracted fields" count={doc.fields.length}>
            <div className="space-y-2.5">
              {doc.fields.length === 0 && (
                <p className="text-sm text-slate-400">No fields extracted.</p>
              )}
              {doc.fields.map((field) => (
                <div key={field.key} id={fieldDomId(field.key)}>
                  <FieldRow
                    field={field}
                    active={activeKey === field.key}
                    editable={
                      needsReview &&
                      (field.status === 'REVIEW' || field.status === 'BLOCK')
                    }
                    editValue={edits[field.key] ?? ''}
                    onHover={setActiveKey}
                    onSelect={setActiveKey}
                    onEdit={handleEdit}
                  />
                </div>
              ))}
            </div>
          </Section>

          {/* Line items */}
          <Section title="Line items" count={doc.line_items.length}>
            <LineItemsTable items={doc.line_items} currency={doc.currency} />
          </Section>

          {/* Audit timeline */}
          <Section title="Audit trail" count={audit.length}>
            <AuditTimeline entries={audit} />
          </Section>
        </div>
      </div>
    </>
  )
}

// ---------------------------------------------------------------------------
// Helpers
// ---------------------------------------------------------------------------

function fieldDomId(key: string) {
  return `field-${key}`
}

function scrollToField(key: string) {
  const el = document.getElementById(fieldDomId(key))
  if (el) el.scrollIntoView({ behavior: 'smooth', block: 'center' })
}

function pickField(doc: DocumentDetail, keys: string[]): string | null {
  for (const k of keys) {
    const f = doc.fields.find((x) => x.key === k)
    if (f) return f.corrected_value ?? f.value
  }
  return null
}

function primaryVendor(doc: DocumentDetail): string | null {
  return pickField(doc, ['vendor_name', 'vendor', 'supplier', 'seller'])
}

function primaryTotal(doc: DocumentDetail): string | null {
  return pickField(doc, ['total', 'total_amount', 'grand_total', 'amount_due'])
}

function Legend({ color, label }: { color: string; label: string }) {
  return (
    <span className="inline-flex items-center gap-1">
      <span className={`h-2 w-2 rounded-sm ${color}`} />
      {label}
    </span>
  )
}

function BackLink() {
  return (
    <Link
      to="/documents"
      className="mb-4 inline-flex items-center gap-1 text-sm font-medium text-slate-500 transition-colors hover:text-navy-700"
    >
      <ChevronIcon className="h-4 w-4 rotate-180" />
      Back to documents
    </Link>
  )
}
