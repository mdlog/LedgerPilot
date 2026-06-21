"""Deterministic validators + anomaly detection (PRD §6.3).

These are robust, non-LLM checks judges respect:
  - duplicate detection (hash of vendor + invoice# + total)
  - arithmetic check (Σ line items + tax == total)
  - PO-matching against seed POs
  - bank-account-change anomaly (the dramatic fraud beat; always HITL)
  - outlier vs vendor historical spend band
"""
from __future__ import annotations

import hashlib
import re

from sqlmodel import Session, select

from app.models import (
    Document,
    FlagType,
    PurchaseOrder,
    Severity,
    ValidationFlag,
    Vendor,
)
from app.schemas import RawExtraction


def _num(v: str | None) -> float | None:
    if v is None:
        return None
    s = re.sub(r"[^\d.,-]", "", str(v)).replace(",", "")
    try:
        return float(s)
    except ValueError:
        return None


def duplicate_hash(vendor: str | None, invoice_no: str | None, total: str | None) -> str:
    key = f"{(vendor or '').strip().lower()}|{(invoice_no or '').strip().lower()}|{_num(total)}"
    return hashlib.sha256(key.encode()).hexdigest()


def validate(extraction: RawExtraction, session: Session, *, current_doc_id: int) -> list[ValidationFlag]:
    flags: list[ValidationFlag] = []
    f = extraction.fields

    def val(k: str) -> str | None:
        return f[k].value if k in f else None

    vendor = val("vendor_name")
    invoice_no = val("invoice_number")
    total = _num(val("total_amount"))

    # ── duplicate detection ──
    dup_hash = duplicate_hash(vendor, invoice_no, val("total_amount"))
    prior = session.exec(
        select(Document).where(Document.id != current_doc_id)
    ).all()
    for d in prior:
        df = {ef.key: ef.value for ef in _doc_fields(session, d.id)}
        if duplicate_hash(df.get("vendor_name"), df.get("invoice_number"),
                          df.get("total_amount")) == dup_hash:
            flags.append(ValidationFlag(
                doc_id=current_doc_id, type=FlagType.DUPLICATE, severity=Severity.CRITICAL,
                reason=f"Duplicate of document #{d.id} (same vendor + invoice number + total).",
            ))
            break

    # ── arithmetic check ──
    line_sum = sum(li.amount for li in extraction.line_items if li.amount is not None)
    tax = _num(val("tax")) or 0.0
    subtotal = _num(val("subtotal"))
    if total is not None and (line_sum or subtotal is not None):
        expected = (line_sum + tax) if line_sum else ((subtotal or 0.0) + tax)
        if abs(total - expected) > max(0.01, 0.02 * total):
            flags.append(ValidationFlag(
                doc_id=current_doc_id, type=FlagType.ARITHMETIC, severity=Severity.WARNING,
                reason=f"Line items + tax = {expected:.2f} but total reads {total:.2f}.",
            ))

    # ── PO matching ──
    po_number = val("po_number")
    if po_number:
        po = session.exec(select(PurchaseOrder).where(PurchaseOrder.po_number == po_number)).first()
        if po is None:
            flags.append(ValidationFlag(
                doc_id=current_doc_id, type=FlagType.PO_MISMATCH, severity=Severity.WARNING,
                reason=f"PO {po_number} not found in the purchase-order ledger.",
            ))
        elif total is not None and abs(po.total - total) > max(0.01, 0.02 * po.total):
            flags.append(ValidationFlag(
                doc_id=current_doc_id, type=FlagType.PO_MISMATCH, severity=Severity.WARNING,
                reason=f"Invoice total {total:.2f} ≠ PO {po_number} total {po.total:.2f}.",
            ))

    # ── bank-account-change (fraud guardrail) + outlier ──
    if vendor:
        v = session.exec(select(Vendor).where(Vendor.name == vendor)).first()
        if v:
            bank = val("bank_account")
            if bank and v.bank_account and _digits(bank) != _digits(v.bank_account):
                flags.append(ValidationFlag(
                    doc_id=current_doc_id, type=FlagType.BANK_CHANGE, severity=Severity.CRITICAL,
                    reason=(f"Bank account differs from vendor record "
                            f"(last: ****{_digits(v.bank_account)[-4:]}, "
                            f"now: ****{_digits(bank)[-4:]}) — potential fraud."),
                ))
            if total is not None and v.total_max > 0 and total > v.total_max * 1.5:
                flags.append(ValidationFlag(
                    doc_id=current_doc_id, type=FlagType.OUTLIER, severity=Severity.WARNING,
                    reason=f"Total {total:.2f} is well above this vendor's historical range "
                           f"({v.total_min:.0f}–{v.total_max:.0f}).",
                ))
    return flags


def _digits(s: str) -> str:
    return re.sub(r"\D", "", s or "")


def _doc_fields(session: Session, doc_id: int):
    from app.models import ExtractedField
    return session.exec(select(ExtractedField).where(ExtractedField.doc_id == doc_id)).all()
