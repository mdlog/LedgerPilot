"""Confidence derivation + gating — the differentiator.

Confidence is DERIVED from free/deterministic signals (no paid cross-check),
which both protects the $40 voucher and makes the score explainable on screen:

    field_confidence = w1*self_report + w2*format_validity
                     + w3*arithmetic_consistency + w4*bbox_sanity

Then each field is gated AUTO / REVIEW / BLOCK (BLOCK is applied later by the
validator when an anomaly touches the field).
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field as dc_field

from app.core.config import settings
from app.models import FieldStatus
from app.schemas import RawExtraction, RawField

_DATE_RE = re.compile(r"\b(\d{4}[-/]\d{1,2}[-/]\d{1,2}|\d{1,2}[-/]\d{1,2}[-/]\d{2,4})\b")
_NUM_RE = re.compile(r"^-?\d+(?:[.,]\d+)?$")
_CCY_RE = re.compile(r"^[A-Z]{3}$|^(Rp|\$|€|¥|£)")


@dataclass
class FieldConfidence:
    key: str
    confidence: float
    status: FieldStatus
    signals: dict = dc_field(default_factory=dict)


def _to_number(v: str | None) -> float | None:
    if v is None:
        return None
    s = re.sub(r"[^\d.,-]", "", str(v)).replace(",", "")
    try:
        return float(s)
    except ValueError:
        return None


def _format_validity(key: str, value: str | None) -> float:
    if not value:
        return 0.0
    if key in ("invoice_date", "due_date"):
        return 1.0 if _DATE_RE.search(value) else 0.3
    if key in ("subtotal", "tax", "total_amount", "unit_price", "amount"):
        return 1.0 if _to_number(value) is not None else 0.2
    if key == "currency":
        return 1.0 if _CCY_RE.search(value.strip()) else 0.4
    if key == "vendor_tax_id":
        return 1.0 if re.search(r"\d", value) and len(value) >= 6 else 0.5
    if key == "bank_account":
        return 1.0 if re.search(r"\d{4,}", value) else 0.4
    # text fields: present and non-trivial
    return 1.0 if len(value.strip()) >= 2 else 0.3


def _bbox_sanity(bbox: list[float]) -> float:
    if len(bbox) != 4:
        return 0.0
    x0, y0, x1, y1 = bbox
    if not (0 <= x0 < x1 <= 1000 and 0 <= y0 < y1 <= 1000):
        return 0.2
    area = (x1 - x0) * (y1 - y0)
    # sane field boxes are neither slivers nor the whole page
    return 1.0 if 200 <= area <= 400_000 else 0.6


def derive(extraction: RawExtraction) -> dict[str, FieldConfidence]:
    """Compute per-field confidence + initial gating status."""
    s = settings
    # arithmetic consistency contributes to amount fields
    arith_ok = _arithmetic_consistent(extraction)

    out: dict[str, FieldConfidence] = {}
    for key, f in extraction.fields.items():
        self_report = max(0.0, min(1.0, f.confidence or 0.0))
        fmt = _format_validity(key, f.value)
        arith = 1.0 if (key in ("total_amount", "subtotal", "tax") and arith_ok) else (
            0.5 if key in ("total_amount", "subtotal", "tax") else fmt)
        bbox = _bbox_sanity(f.bbox_2d)

        conf = (
            s.w_self_report * self_report
            + s.w_format_validity * fmt
            + s.w_arithmetic * arith
            + s.w_bbox_sanity * bbox
        )
        conf = round(max(0.0, min(1.0, conf)), 3)
        status = _gate(key, conf)
        out[key] = FieldConfidence(
            key=key, confidence=conf, status=status,
            signals={
                "self_report": round(self_report, 3),
                "format_validity": round(fmt, 3),
                "arithmetic": round(arith, 3),
                "bbox_sanity": round(bbox, 3),
            },
        )
    return out


def _gate(key: str, conf: float) -> FieldStatus:
    s = settings
    if key in s.critical_fields:
        return FieldStatus.AUTO if conf >= s.threshold_critical else FieldStatus.REVIEW
    if conf >= s.threshold_auto:
        return FieldStatus.AUTO
    return FieldStatus.REVIEW


def _arithmetic_consistent(extraction: RawExtraction, tol: float = 0.02) -> bool:
    fields = extraction.fields
    total = _to_number(fields["total_amount"].value) if "total_amount" in fields else None
    if total is None:
        return False
    line_sum = sum(li.amount for li in extraction.line_items if li.amount is not None)
    tax = _to_number(fields["tax"].value) if "tax" in fields else 0.0
    subtotal = _to_number(fields["subtotal"].value) if "subtotal" in fields else None
    candidates = []
    if line_sum:
        candidates.append(line_sum + (tax or 0.0))
    if subtotal is not None:
        candidates.append(subtotal + (tax or 0.0))
    return any(abs(total - c) <= max(0.01, tol * total) for c in candidates) if candidates else False
