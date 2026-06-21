"""Persistence models (SQLModel / SQLite) — the locked data contract.

All bounding boxes are stored as normalized 0–1000 coordinates [x0, y0, x1, y1]
to stay model-agnostic (see docs/00-audit-summary.md §3.2: qwen3-vl grounding
returns 0–1000; the qwen-vl-ocr fallback returns pixels and is normalised on
ingest via services/extraction.normalize()).
"""
from __future__ import annotations

import enum
from datetime import datetime, timezone
from typing import Optional

from sqlalchemy import Column
from sqlalchemy.types import JSON
from sqlmodel import Field, SQLModel


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


# ── Enums ───────────────────────────────────────────────────────────────────
class DocStatus(str, enum.Enum):
    PROCESSING = "PROCESSING"
    AUTO_APPROVED = "AUTO_APPROVED"
    NEEDS_REVIEW = "NEEDS_REVIEW"
    POSTED = "POSTED"
    REJECTED = "REJECTED"


class FieldStatus(str, enum.Enum):
    AUTO = "AUTO"        # green  — confident, auto-accept
    REVIEW = "REVIEW"    # yellow — route to human
    BLOCK = "BLOCK"      # red    — anomaly, must be human-cleared


class Decision(str, enum.Enum):
    AUTO_APPROVE = "AUTO_APPROVE"
    NEEDS_REVIEW = "NEEDS_REVIEW"
    REJECT = "REJECT"


class FlagType(str, enum.Enum):
    DUPLICATE = "DUPLICATE"
    PO_MISMATCH = "PO_MISMATCH"
    ARITHMETIC = "ARITHMETIC"
    BANK_CHANGE = "BANK_CHANGE"
    OUTLIER = "OUTLIER"
    DATE = "DATE"


class Severity(str, enum.Enum):
    INFO = "info"
    WARNING = "warning"
    CRITICAL = "critical"


class Actor(str, enum.Enum):
    AGENT = "agent"
    HUMAN = "human"


# ── Tables ───────────────────────────────────────────────────────────────────
class Document(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    filename: str
    source_uri: str                       # served image (SVG/PNG) URI
    thumbnail_uri: Optional[str] = None
    page_no: int = 1
    image_w: int = 1000                   # native pixel width (for overlay scaling)
    image_h: int = 1414
    status: DocStatus = Field(default=DocStatus.PROCESSING)
    currency: Optional[str] = None
    decision: Optional[Decision] = None
    rationale: Optional[str] = None
    transaction_id: Optional[str] = None  # set after post_to_erp
    created_at: datetime = Field(default_factory=utcnow)


class ExtractedField(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    doc_id: int = Field(index=True, foreign_key="document.id")
    key: str
    value: Optional[str] = None
    raw_text: Optional[str] = None
    bbox: list[float] = Field(default_factory=list, sa_column=Column(JSON))  # 0–1000
    confidence: float = 0.0
    status: FieldStatus = Field(default=FieldStatus.REVIEW)
    corrected_value: Optional[str] = None
    signals: dict = Field(default_factory=dict, sa_column=Column(JSON))      # derivation breakdown


class LineItem(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    doc_id: int = Field(index=True, foreign_key="document.id")
    idx: int = 0
    description: Optional[str] = None
    qty: Optional[float] = None
    unit_price: Optional[float] = None
    amount: Optional[float] = None
    bbox: list[float] = Field(default_factory=list, sa_column=Column(JSON))


class ValidationFlag(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    doc_id: int = Field(index=True, foreign_key="document.id")
    type: FlagType
    severity: Severity = Severity.WARNING
    reason: str = ""


class AuditEntry(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    doc_id: int = Field(index=True, foreign_key="document.id")
    ts: datetime = Field(default_factory=utcnow)
    actor: Actor = Actor.AGENT
    action: str = ""
    detail: str = ""
    model: Optional[str] = None
    tokens: Optional[int] = None
    latency_ms: Optional[int] = None
    rationale: Optional[str] = None


# ── Seed reference data ──────────────────────────────────────────────────────
class Vendor(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    name: str = Field(index=True)
    tax_id: Optional[str] = None
    bank_account: Optional[str] = None         # last-known good bank account
    total_min: float = 0.0                      # historical spend range (anomaly band)
    total_max: float = 0.0


class PurchaseOrder(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    po_number: str = Field(index=True)
    vendor: str = ""
    total: float = 0.0
    currency: str = "USD"
    items: list = Field(default_factory=list, sa_column=Column(JSON))
