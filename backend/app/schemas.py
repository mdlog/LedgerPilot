"""API DTOs + the canonical extraction JSON schema used to prompt the VL model.

The extraction schema is intentionally explicit so the model returns per-field
value + bbox_2d (0–1000) + raw_text + self-confidence. Note the prompt MUST
contain the word "json" (DashScope json_object requirement) — see
services/extraction.py.
"""
from __future__ import annotations

from typing import Optional

from pydantic import BaseModel

# Target invoice fields (PRD §6.2 / FR-2.2)
INVOICE_FIELDS = [
    "vendor_name",
    "vendor_tax_id",
    "invoice_number",
    "invoice_date",
    "due_date",
    "po_number",
    "currency",
    "subtotal",
    "tax",
    "total_amount",
    "bank_account",
]


# ── Raw model output contract (validated/repaired with Pydantic) ──────────────
class RawField(BaseModel):
    value: Optional[str] = None
    bbox_2d: list[float] = []          # [x0,y0,x1,y1]; 0–1000 for grounding, px for OCR
    raw_text: Optional[str] = None
    confidence: float = 0.0            # model self-report (weak signal)


class RawLineItem(BaseModel):
    description: Optional[str] = None
    qty: Optional[float] = None
    unit_price: Optional[float] = None
    amount: Optional[float] = None
    bbox_2d: list[float] = []


class RawExtraction(BaseModel):
    """Shape the VL model is asked to return (and the replay cache stores)."""
    fields: dict[str, RawField] = {}
    line_items: list[RawLineItem] = []
    coord_space: str = "norm1000"      # "norm1000" | "pixel"


# ── API response DTOs ─────────────────────────────────────────────────────────
class FieldOut(BaseModel):
    key: str
    value: Optional[str]
    corrected_value: Optional[str]
    raw_text: Optional[str]
    bbox: list[float]
    confidence: float
    status: str
    signals: dict


class LineItemOut(BaseModel):
    idx: int
    description: Optional[str]
    qty: Optional[float]
    unit_price: Optional[float]
    amount: Optional[float]
    bbox: list[float]


class FlagOut(BaseModel):
    type: str
    severity: str
    reason: str


class DocumentSummary(BaseModel):
    id: int
    filename: str
    status: str
    decision: Optional[str]
    currency: Optional[str]
    created_at: str
    vendor_name: Optional[str] = None
    total_amount: Optional[str] = None
    flag_count: int = 0


class DocumentDetail(BaseModel):
    id: int
    filename: str
    source_uri: str
    image_w: int
    image_h: int
    status: str
    decision: Optional[str]
    rationale: Optional[str]
    currency: Optional[str]
    transaction_id: Optional[str]
    created_at: str
    fields: list[FieldOut]
    line_items: list[LineItemOut]
    flags: list[FlagOut]


class OverlayBox(BaseModel):
    key: str
    bbox: list[float]
    status: str
    confidence: float
    value: Optional[str]


class OverlayOut(BaseModel):
    image_w: int
    image_h: int
    boxes: list[OverlayBox]


class AuditOut(BaseModel):
    ts: str
    actor: str
    action: str
    detail: str
    model: Optional[str]
    tokens: Optional[int]
    latency_ms: Optional[int]
    rationale: Optional[str]


class FieldCorrection(BaseModel):
    key: str
    corrected_value: str


class ApprovalDecision(BaseModel):
    action: str                                   # "approve" | "edit_approve" | "reject"
    field_corrections: list[FieldCorrection] = []
