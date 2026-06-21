import type {
  DocStatus,
  FieldStatus,
  FlagSeverity,
  FlagType,
} from './api'

// ---------------------------------------------------------------------------
// Field-key humanization
// ---------------------------------------------------------------------------

const FIELD_LABELS: Record<string, string> = {
  vendor_name: 'Vendor',
  vendor: 'Vendor',
  invoice_number: 'Invoice #',
  invoice_no: 'Invoice #',
  invoice_date: 'Invoice date',
  date: 'Date',
  due_date: 'Due date',
  po_number: 'PO number',
  po: 'PO number',
  subtotal: 'Subtotal',
  tax: 'Tax',
  tax_amount: 'Tax',
  total: 'Total',
  total_amount: 'Total',
  grand_total: 'Grand total',
  currency: 'Currency',
  iban: 'IBAN',
  bank_account: 'Bank account',
  account_number: 'Account number',
  routing_number: 'Routing number',
}

export function humanizeKey(key: string): string {
  if (FIELD_LABELS[key]) return FIELD_LABELS[key]
  return key
    .replace(/[_-]+/g, ' ')
    .replace(/\b\w/g, (c) => c.toUpperCase())
    .trim()
}

// ---------------------------------------------------------------------------
// Dates
// ---------------------------------------------------------------------------

export function formatDate(iso: string | null | undefined): string {
  if (!iso) return '—'
  const d = new Date(iso)
  if (isNaN(d.getTime())) return iso
  return d.toLocaleDateString(undefined, {
    year: 'numeric',
    month: 'short',
    day: 'numeric',
  })
}

export function formatDateTime(iso: string | null | undefined): string {
  if (!iso) return '—'
  const d = new Date(iso)
  if (isNaN(d.getTime())) return iso
  return d.toLocaleString(undefined, {
    month: 'short',
    day: 'numeric',
    hour: '2-digit',
    minute: '2-digit',
    second: '2-digit',
  })
}

export function formatTime(iso: string | null | undefined): string {
  if (!iso) return '—'
  const d = new Date(iso)
  if (isNaN(d.getTime())) return iso
  return d.toLocaleTimeString(undefined, {
    hour: '2-digit',
    minute: '2-digit',
    second: '2-digit',
  })
}

// ---------------------------------------------------------------------------
// Numbers
// ---------------------------------------------------------------------------

export function formatTokens(n: number | null | undefined): string {
  if (n == null) return '—'
  if (n >= 1_000_000) return (n / 1_000_000).toFixed(1).replace(/\.0$/, '') + 'M'
  if (n >= 1_000) return (n / 1_000).toFixed(1).replace(/\.0$/, '') + 'K'
  return String(n)
}

export function formatMoney(
  amount: string | number | null | undefined,
  currency?: string | null,
): string {
  if (amount == null || amount === '') return '—'
  const sym = currencySymbol(currency)
  const str = String(amount)
  // If already contains a currency symbol/code, leave it.
  if (/[€£$¥]/.test(str)) return str
  return sym ? `${sym}${str}` : str
}

export function currencySymbol(currency?: string | null): string {
  switch ((currency || '').toUpperCase()) {
    case 'USD':
      return '$'
    case 'EUR':
      return '€'
    case 'GBP':
      return '£'
    case 'CNY':
    case 'RMB':
      return '¥'
    case 'JPY':
      return '¥'
    default:
      return ''
  }
}

export function pct(n: number): string {
  return `${Math.round(n)}%`
}

export function confidencePct(c: number): number {
  // confidence is 0..1
  return Math.round(Math.max(0, Math.min(1, c)) * 100)
}

// ---------------------------------------------------------------------------
// Status / semantic color tokens
// ---------------------------------------------------------------------------

export interface ColorTokens {
  /** hex for SVG strokes/fills */
  hex: string
  /** Tailwind text class */
  text: string
  /** Tailwind bg class (subtle) */
  bg: string
  /** Tailwind border class */
  border: string
  /** label */
  label: string
}

export function fieldStatusTokens(status: FieldStatus): ColorTokens {
  switch (status) {
    case 'AUTO':
      return {
        hex: '#10b981',
        text: 'text-emerald-700',
        bg: 'bg-emerald-50',
        border: 'border-emerald-200',
        label: 'Auto',
      }
    case 'REVIEW':
      return {
        hex: '#f59e0b',
        text: 'text-amber-700',
        bg: 'bg-amber-50',
        border: 'border-amber-200',
        label: 'Review',
      }
    case 'BLOCK':
      return {
        hex: '#ef4444',
        text: 'text-red-700',
        bg: 'bg-red-50',
        border: 'border-red-200',
        label: 'Block',
      }
  }
}

export function docStatusTokens(status: DocStatus): ColorTokens {
  switch (status) {
    case 'AUTO_APPROVED':
      return {
        hex: '#10b981',
        text: 'text-emerald-700',
        bg: 'bg-emerald-50',
        border: 'border-emerald-200',
        label: 'Auto-approved',
      }
    case 'POSTED':
      return {
        hex: '#0d9488',
        text: 'text-teal-700',
        bg: 'bg-teal-50',
        border: 'border-teal-200',
        label: 'Posted',
      }
    case 'NEEDS_REVIEW':
      return {
        hex: '#f59e0b',
        text: 'text-amber-700',
        bg: 'bg-amber-50',
        border: 'border-amber-200',
        label: 'Needs review',
      }
    case 'REJECTED':
      return {
        hex: '#ef4444',
        text: 'text-red-700',
        bg: 'bg-red-50',
        border: 'border-red-200',
        label: 'Rejected',
      }
    case 'PROCESSING':
    default:
      return {
        hex: '#64748b',
        text: 'text-slate-600',
        bg: 'bg-slate-100',
        border: 'border-slate-200',
        label: 'Processing',
      }
  }
}

export function severityTokens(severity: FlagSeverity): ColorTokens {
  switch (severity) {
    case 'critical':
      return {
        hex: '#ef4444',
        text: 'text-red-700',
        bg: 'bg-red-50',
        border: 'border-red-300',
        label: 'Critical',
      }
    case 'warning':
      return {
        hex: '#f59e0b',
        text: 'text-amber-700',
        bg: 'bg-amber-50',
        border: 'border-amber-300',
        label: 'Warning',
      }
    case 'info':
    default:
      return {
        hex: '#3b82f6',
        text: 'text-blue-700',
        bg: 'bg-blue-50',
        border: 'border-blue-200',
        label: 'Info',
      }
  }
}

export function flagTypeLabel(type: FlagType): string {
  switch (type) {
    case 'DUPLICATE':
      return 'Duplicate invoice'
    case 'PO_MISMATCH':
      return 'PO mismatch'
    case 'ARITHMETIC':
      return 'Arithmetic error'
    case 'BANK_CHANGE':
      return 'Bank details changed'
    case 'OUTLIER':
      return 'Amount outlier'
    case 'DATE':
      return 'Date anomaly'
    default:
      return type
  }
}

export function confidenceBarColor(c: number): string {
  if (c >= 0.85) return 'bg-emerald-500'
  if (c >= 0.6) return 'bg-amber-500'
  return 'bg-red-500'
}
