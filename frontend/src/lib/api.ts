// Typed API client for the LedgerPilot FastAPI backend.
// Reads the base URL from VITE_API_BASE (default http://localhost:8000).

export const API_BASE: string =
  import.meta.env.VITE_API_BASE?.replace(/\/$/, '') || 'http://localhost:8000'

// ---------------------------------------------------------------------------
// Types — mirror the backend contract exactly.
// ---------------------------------------------------------------------------

export type DocStatus =
  | 'PROCESSING'
  | 'AUTO_APPROVED'
  | 'NEEDS_REVIEW'
  | 'POSTED'
  | 'REJECTED'

export type Decision = 'AUTO_APPROVE' | 'NEEDS_REVIEW' | 'REJECT' | null

export type FieldStatus = 'AUTO' | 'REVIEW' | 'BLOCK'

export type FlagType =
  | 'DUPLICATE'
  | 'PO_MISMATCH'
  | 'ARITHMETIC'
  | 'BANK_CHANGE'
  | 'OUTLIER'
  | 'DATE'

export type FlagSeverity = 'info' | 'warning' | 'critical'

export interface FieldSignals {
  self_report: number
  format_validity: number
  arithmetic: number
  bbox_sanity: number
}

export interface FieldOut {
  key: string
  value: string | null
  corrected_value: string | null
  raw_text: string | null
  /** Normalized 0-1000 [x0, y0, x1, y1] for BOTH axes. */
  bbox: number[]
  /** 0..1 */
  confidence: number
  status: FieldStatus
  signals: FieldSignals
}

export interface LineItemOut {
  idx: number
  description: string | null
  qty: string | null
  unit_price: string | null
  amount: string | null
  bbox: number[]
}

export interface FlagOut {
  type: FlagType
  severity: FlagSeverity
  reason: string
}

export interface DocumentDetail {
  id: number
  filename: string
  source_uri: string
  image_w: number
  image_h: number
  status: DocStatus
  decision: Decision
  rationale: string | null
  currency: string | null
  transaction_id: string | null
  created_at: string
  fields: FieldOut[]
  line_items: LineItemOut[]
  flags: FlagOut[]
}

export interface DocumentSummary {
  id: number
  filename: string
  status: DocStatus
  decision: Decision
  currency: string | null
  created_at: string
  vendor_name: string | null
  total_amount: string | null
  flag_count: number
}

export interface DemoItem {
  replay_key: string
  title: string
  image: string
  image_w: number
  image_h: number
}

export interface OverlayBox {
  key: string
  /** Normalized 0-1000 [x0, y0, x1, y1]. */
  bbox: number[]
  status: FieldStatus
  confidence: number
  value: string | null
}

export interface OverlayResponse {
  image_w: number
  image_h: number
  boxes: OverlayBox[]
}

export interface AuditEntry {
  ts: string
  actor: string
  action: string
  detail: string | null
  model: string | null
  tokens: number | null
  latency_ms: number | null
  rationale: string | null
}

export interface StatsResponse {
  total: number
  auto_approved: number
  needs_review: number
  posted: number
  auto_rate: number
  errors_caught: number
  errors_by_type: Record<string, number>
  tokens: number
  mode: string
}

export interface HealthResponse {
  status: string
  version: string
  mode: string
}

export type DecisionAction = 'approve' | 'edit_approve' | 'reject'

export interface FieldCorrection {
  key: string
  corrected_value: string
}

// ---------------------------------------------------------------------------
// Low-level fetch helpers
// ---------------------------------------------------------------------------

export class ApiError extends Error {
  status: number
  constructor(message: string, status: number) {
    super(message)
    this.name = 'ApiError'
    this.status = status
  }
}

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const url = path.startsWith('http') ? path : `${API_BASE}${path}`
  const isFormData = init?.body instanceof FormData
  const headers: Record<string, string> = {
    Accept: 'application/json',
    ...(init?.body && !isFormData
      ? { 'Content-Type': 'application/json' }
      : {}),
    ...((init?.headers as Record<string, string>) || {}),
  }

  let res: Response
  try {
    res = await fetch(url, { ...init, headers })
  } catch {
    throw new ApiError(
      `Network error reaching ${url}. Is the backend running?`,
      0,
    )
  }

  if (!res.ok) {
    let detail = `${res.status} ${res.statusText}`
    try {
      const body = await res.json()
      if (body?.detail) detail = String(body.detail)
    } catch {
      /* ignore */
    }
    throw new ApiError(detail, res.status)
  }

  if (res.status === 204) return undefined as T
  return (await res.json()) as T
}

/** Build a fully-qualified URL for a static asset / source_uri. */
export function assetUrl(sourceUri: string): string {
  if (!sourceUri) return ''
  if (sourceUri.startsWith('http')) return sourceUri
  return `${API_BASE}${sourceUri.startsWith('/') ? '' : '/'}${sourceUri}`
}

// ---------------------------------------------------------------------------
// Typed endpoint functions
// ---------------------------------------------------------------------------

export const api = {
  health(): Promise<HealthResponse> {
    return request<HealthResponse>('/health')
  },

  demos(): Promise<DemoItem[]> {
    return request<DemoItem[]>('/api/demos')
  },

  runDemo(replayKey: string): Promise<DocumentDetail> {
    return request<DocumentDetail>(
      `/api/demos/${encodeURIComponent(replayKey)}`,
      { method: 'POST' },
    )
  },

  uploadDocument(file: File): Promise<DocumentDetail> {
    const form = new FormData()
    form.append('file', file)
    return request<DocumentDetail>('/api/documents', {
      method: 'POST',
      body: form,
    })
  },

  documents(): Promise<DocumentSummary[]> {
    return request<DocumentSummary[]>('/api/documents')
  },

  document(id: number | string): Promise<DocumentDetail> {
    return request<DocumentDetail>(`/api/documents/${id}`)
  },

  overlay(id: number | string): Promise<OverlayResponse> {
    return request<OverlayResponse>(`/api/documents/${id}/overlay`)
  },

  post(id: number | string): Promise<DocumentDetail> {
    return request<DocumentDetail>(`/api/documents/${id}/post`, {
      method: 'POST',
    })
  },

  approvals(): Promise<DocumentSummary[]> {
    return request<DocumentSummary[]>('/api/approvals')
  },

  decision(
    id: number | string,
    action: DecisionAction,
    fieldCorrections: FieldCorrection[] = [],
  ): Promise<DocumentDetail> {
    return request<DocumentDetail>(`/api/approvals/${id}/decision`, {
      method: 'POST',
      body: JSON.stringify({
        action,
        field_corrections: fieldCorrections,
      }),
    })
  },

  audit(id: number | string): Promise<AuditEntry[]> {
    return request<AuditEntry[]>(`/api/audit/${id}`)
  },

  stats(): Promise<StatsResponse> {
    return request<StatsResponse>('/api/stats')
  },
}

export default api
