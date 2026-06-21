"""Agent orchestrator: Extract → Validate → Decide → (HITL) → Act → Audit."""
from __future__ import annotations

from sqlmodel import Session, select

from app.models import (
    Actor,
    Decision,
    Document,
    DocStatus,
    ExtractedField,
    FieldStatus,
    LineItem,
    Severity,
    ValidationFlag,
)
from app.schemas import RawExtraction
from app.services import audit, confidence, decision, extraction, validation
from app.mcp import client as mcp_client

# fields a critical flag should escalate to BLOCK
_FLAG_FIELD_MAP = {
    "BANK_CHANGE": ["bank_account"],
    "DUPLICATE": ["invoice_number", "total_amount"],
    "ARITHMETIC": ["total_amount"],
    "PO_MISMATCH": ["po_number", "total_amount"],
    "OUTLIER": ["total_amount"],
}


def process_document(session: Session, doc: Document, *, replay_key: str | None,
                     image_bytes: bytes | None = None, mime: str = "image/png") -> Document:
    """Run the full pipeline for a freshly-created Document row."""
    audit.record(session, doc.id, "upload", f"Received {doc.filename}", actor=Actor.HUMAN)

    # 1) Extract -------------------------------------------------------------
    raw, meta = extraction.extract(
        replay_key=replay_key, image_bytes=image_bytes, mime=mime,
        image_w=doc.image_w, image_h=doc.image_h,
    )
    audit.record(session, doc.id, "extract", f"Extracted {len(raw.fields)} fields, "
                 f"{len(raw.line_items)} line items.", model=meta.get("model"),
                 tokens=meta.get("tokens"), latency_ms=meta.get("latency_ms"))

    # 2) Confidence ----------------------------------------------------------
    confs = confidence.derive(raw)

    # persist fields + line items (needed before duplicate validation reads them)
    _persist_extraction(session, doc, raw, confs)

    # 3) Validate ------------------------------------------------------------
    flags = validation.validate(raw, session, current_doc_id=doc.id)
    for fl in flags:
        session.add(fl)
    session.commit()
    if flags:
        audit.record(session, doc.id, "validate",
                     "; ".join(f"{f.type.value}:{f.severity.value}" for f in flags))
    else:
        audit.record(session, doc.id, "validate", "No anomalies detected.")

    # escalate fields touched by critical flags to BLOCK
    _apply_flag_blocks(session, doc.id, flags)

    # 4) Decide --------------------------------------------------------------
    field_values = {k: c and raw.fields[k].value for k, c in confs.items()}
    dec, rationale, dmeta = decision.decide(confs, flags, field_values)
    doc.decision = dec
    doc.rationale = rationale
    doc.currency = raw.fields["currency"].value if "currency" in raw.fields else doc.currency
    doc.status = DocStatus.AUTO_APPROVED if dec == Decision.AUTO_APPROVE else (
        DocStatus.REJECTED if dec == Decision.REJECT else DocStatus.NEEDS_REVIEW)
    session.add(doc)
    session.commit()
    audit.record(session, doc.id, "decide", f"Decision: {dec.value}",
                 model=dmeta.get("model"), tokens=dmeta.get("tokens"),
                 latency_ms=dmeta.get("latency_ms"), rationale=rationale)

    # 5) Act (auto path only) ------------------------------------------------
    if dec == Decision.AUTO_APPROVE:
        post_to_erp(session, doc)

    session.refresh(doc)
    return doc


def post_to_erp(session: Session, doc: Document) -> dict:
    """Call the post_to_erp MCP tool and record the result."""
    fields = {f.key: (f.corrected_value or f.value)
              for f in _doc_fields(session, doc.id)}
    payload = {
        "vendor_name": fields.get("vendor_name"),
        "invoice_number": fields.get("invoice_number"),
        "total_amount": fields.get("total_amount"),
        "currency": fields.get("currency"),
        "po_number": fields.get("po_number"),
    }
    result = mcp_client.call_post_to_erp(payload)
    doc.transaction_id = result.get("transaction_id")
    doc.status = DocStatus.POSTED
    session.add(doc)
    session.commit()
    audit.record(session, doc.id, "post_to_erp",
                 f"Posted via {result.get('via', 'mcp')} → {doc.transaction_id}")
    return result


def apply_human_decision(session: Session, doc: Document, action: str,
                         corrections: list) -> Document:
    """Handle an approver's verdict (approve / edit_approve / reject)."""
    for corr in corrections:
        fld = session.exec(
            select(ExtractedField).where(
                ExtractedField.doc_id == doc.id, ExtractedField.key == corr.key)
        ).first()
        if fld:
            fld.corrected_value = corr.corrected_value
            fld.status = FieldStatus.AUTO
            session.add(fld)
            audit.record(session, doc.id, "correct",
                         f"{corr.key}: '{fld.value}' → '{corr.corrected_value}'",
                         actor=Actor.HUMAN)
    session.commit()

    if action == "reject":
        doc.status = DocStatus.REJECTED
        session.add(doc)
        session.commit()
        audit.record(session, doc.id, "human_decision", "Rejected by approver.",
                     actor=Actor.HUMAN)
        return doc

    audit.record(session, doc.id, "human_decision", f"{action} by approver.",
                 actor=Actor.HUMAN)
    post_to_erp(session, doc)
    session.refresh(doc)
    return doc


# ── helpers ──────────────────────────────────────────────────────────────────
def _persist_extraction(session: Session, doc: Document, raw: RawExtraction, confs) -> None:
    for key, f in raw.fields.items():
        c = confs.get(key)
        session.add(ExtractedField(
            doc_id=doc.id, key=key, value=f.value, raw_text=f.raw_text,
            bbox=f.bbox_2d, confidence=c.confidence if c else 0.0,
            status=c.status if c else FieldStatus.REVIEW,
            signals=c.signals if c else {},
        ))
    for i, li in enumerate(raw.line_items):
        session.add(LineItem(
            doc_id=doc.id, idx=i, description=li.description, qty=li.qty,
            unit_price=li.unit_price, amount=li.amount, bbox=li.bbox_2d,
        ))
    session.commit()


def _apply_flag_blocks(session: Session, doc_id: int, flags: list[ValidationFlag]) -> None:
    crit_fields: set[str] = set()
    for fl in flags:
        if fl.severity == Severity.CRITICAL:
            crit_fields.update(_FLAG_FIELD_MAP.get(fl.type.value, []))
    if not crit_fields:
        return
    for fld in _doc_fields(session, doc_id):
        if fld.key in crit_fields:
            fld.status = FieldStatus.BLOCK
            session.add(fld)
    session.commit()


def _doc_fields(session: Session, doc_id: int):
    return session.exec(select(ExtractedField).where(ExtractedField.doc_id == doc_id)).all()
