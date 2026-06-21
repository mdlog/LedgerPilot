"""REST API (PRD §12)."""
from __future__ import annotations

import json
from pathlib import Path

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile
from sqlmodel import Session, select

from app.core.config import SEED_DIR, settings
from app.db import get_session
from app.models import (
    AuditEntry,
    Decision,
    Document,
    DocStatus,
    ExtractedField,
    LineItem,
    ValidationFlag,
)
from app.schemas import (
    ApprovalDecision,
    AuditOut,
    DocumentDetail,
    DocumentSummary,
    FieldOut,
    FlagOut,
    LineItemOut,
    OverlayBox,
    OverlayOut,
)
from app.services import orchestrator
from PIL import Image
import io

router = APIRouter()


def _demo_manifest() -> list[dict]:
    p = SEED_DIR / "demo_manifest.json"
    return json.loads(Path(p).read_text()) if p.exists() else []


# ── demo helpers ──────────────────────────────────────────────────────────────
@router.get("/demos")
def list_demos() -> list[dict]:
    """Curated demo invoices available for one-click ingestion (replay mode)."""
    return _demo_manifest()


@router.post("/demos/{replay_key}", response_model=DocumentDetail)
def ingest_demo(replay_key: str, session: Session = Depends(get_session)):
    manifest = {m["replay_key"]: m for m in _demo_manifest()}
    if replay_key not in manifest:
        raise HTTPException(404, f"Unknown demo '{replay_key}'.")
    m = manifest[replay_key]
    doc = Document(
        filename=m.get("title", replay_key),
        source_uri=f"/static/invoices/{m['image']}",
        image_w=m.get("image_w", 1000), image_h=m.get("image_h", 1414),
    )
    session.add(doc)
    session.commit()
    session.refresh(doc)
    orchestrator.process_document(session, doc, replay_key=replay_key)
    return _detail(session, doc.id)


# ── core documents API ─────────────────────────────────────────────────────────
@router.post("/documents", response_model=DocumentDetail)
async def upload_document(
    file: UploadFile = File(...),
    replay_key: str | None = Form(default=None),
    session: Session = Depends(get_session),
):
    """Upload a raster invoice (live mode) — triggers the pipeline."""
    content = await file.read()
    try:
        img = Image.open(io.BytesIO(content))
        w, h = img.size
        mime = Image.MIME.get(img.format or "PNG", "image/png")
    except Exception:
        w, h, mime = 1000, 1414, file.content_type or "image/png"

    upload_path = settings_upload_dir() / file.filename
    upload_path.write_bytes(content)
    doc = Document(filename=file.filename, source_uri=f"/static/uploads/{file.filename}",
                   image_w=w, image_h=h)
    session.add(doc)
    session.commit()
    session.refresh(doc)
    orchestrator.process_document(session, doc, replay_key=replay_key,
                                  image_bytes=content, mime=mime)
    return _detail(session, doc.id)


@router.get("/documents", response_model=list[DocumentSummary])
def list_documents(session: Session = Depends(get_session)):
    docs = session.exec(select(Document).order_by(Document.id.desc())).all()
    return [_summary(session, d) for d in docs]


@router.get("/documents/{doc_id}", response_model=DocumentDetail)
def get_document(doc_id: int, session: Session = Depends(get_session)):
    return _detail(session, doc_id)


@router.get("/documents/{doc_id}/overlay", response_model=OverlayOut)
def get_overlay(doc_id: int, session: Session = Depends(get_session)):
    doc = session.get(Document, doc_id)
    if not doc:
        raise HTTPException(404, "Document not found.")
    fields = session.exec(select(ExtractedField).where(ExtractedField.doc_id == doc_id)).all()
    boxes = [OverlayBox(key=f.key, bbox=f.bbox, status=f.status.value,
                        confidence=f.confidence, value=f.corrected_value or f.value)
             for f in fields if f.bbox]
    return OverlayOut(image_w=doc.image_w, image_h=doc.image_h, boxes=boxes)


@router.post("/documents/{doc_id}/post", response_model=DocumentDetail)
def post_document(doc_id: int, session: Session = Depends(get_session)):
    doc = session.get(Document, doc_id)
    if not doc:
        raise HTTPException(404, "Document not found.")
    orchestrator.post_to_erp(session, doc)
    return _detail(session, doc_id)


# ── approvals (HITL) ───────────────────────────────────────────────────────────
@router.get("/approvals", response_model=list[DocumentSummary])
def list_approvals(session: Session = Depends(get_session)):
    docs = session.exec(
        select(Document).where(Document.status == DocStatus.NEEDS_REVIEW)
        .order_by(Document.id.desc())
    ).all()
    return [_summary(session, d) for d in docs]


@router.post("/approvals/{doc_id}/decision", response_model=DocumentDetail)
def decide_approval(doc_id: int, body: ApprovalDecision,
                    session: Session = Depends(get_session)):
    doc = session.get(Document, doc_id)
    if not doc:
        raise HTTPException(404, "Document not found.")
    orchestrator.apply_human_decision(session, doc, body.action, body.field_corrections)
    return _detail(session, doc_id)


@router.get("/audit/{doc_id}", response_model=list[AuditOut])
def get_audit(doc_id: int, session: Session = Depends(get_session)):
    entries = session.exec(
        select(AuditEntry).where(AuditEntry.doc_id == doc_id).order_by(AuditEntry.id)
    ).all()
    return [AuditOut(ts=e.ts.isoformat(), actor=e.actor.value, action=e.action,
                     detail=e.detail, model=e.model, tokens=e.tokens,
                     latency_ms=e.latency_ms, rationale=e.rationale) for e in entries]


@router.get("/stats")
def stats(session: Session = Depends(get_session)) -> dict:
    docs = session.exec(select(Document)).all()
    flags = session.exec(select(ValidationFlag)).all()
    audits = session.exec(select(AuditEntry)).all()
    total = len(docs)
    auto = sum(1 for d in docs if d.decision == Decision.AUTO_APPROVE)
    review = sum(1 for d in docs if d.status == DocStatus.NEEDS_REVIEW)
    posted = sum(1 for d in docs if d.status == DocStatus.POSTED)
    by_type: dict[str, int] = {}
    for f in flags:
        by_type[f.type.value] = by_type.get(f.type.value, 0) + 1
    return {
        "total": total, "auto_approved": auto, "needs_review": review, "posted": posted,
        "auto_rate": round(auto / total, 2) if total else 0.0,
        "errors_caught": len(flags), "errors_by_type": by_type,
        "tokens": sum(a.tokens or 0 for a in audits),
        "mode": "live" if settings.is_live else "replay",
    }


# ── DTO builders ───────────────────────────────────────────────────────────────
def settings_upload_dir():
    from app.core.config import UPLOAD_DIR
    return UPLOAD_DIR


def _summary(session: Session, d: Document) -> DocumentSummary:
    fields = {f.key: (f.corrected_value or f.value)
              for f in session.exec(select(ExtractedField).where(ExtractedField.doc_id == d.id)).all()}
    flag_count = len(session.exec(select(ValidationFlag).where(ValidationFlag.doc_id == d.id)).all())
    return DocumentSummary(
        id=d.id, filename=d.filename, status=d.status.value,
        decision=d.decision.value if d.decision else None, currency=d.currency,
        created_at=d.created_at.isoformat(), vendor_name=fields.get("vendor_name"),
        total_amount=fields.get("total_amount"), flag_count=flag_count,
    )


def _detail(session: Session, doc_id: int) -> DocumentDetail:
    d = session.get(Document, doc_id)
    if not d:
        raise HTTPException(404, "Document not found.")
    fields = session.exec(select(ExtractedField).where(ExtractedField.doc_id == doc_id)).all()
    items = session.exec(select(LineItem).where(LineItem.doc_id == doc_id).order_by(LineItem.idx)).all()
    flags = session.exec(select(ValidationFlag).where(ValidationFlag.doc_id == doc_id)).all()
    return DocumentDetail(
        id=d.id, filename=d.filename, source_uri=d.source_uri, image_w=d.image_w,
        image_h=d.image_h, status=d.status.value,
        decision=d.decision.value if d.decision else None, rationale=d.rationale,
        currency=d.currency, transaction_id=d.transaction_id,
        created_at=d.created_at.isoformat(),
        fields=[FieldOut(key=f.key, value=f.value, corrected_value=f.corrected_value,
                         raw_text=f.raw_text, bbox=f.bbox, confidence=f.confidence,
                         status=f.status.value, signals=f.signals) for f in fields],
        line_items=[LineItemOut(idx=li.idx, description=li.description, qty=li.qty,
                                unit_price=li.unit_price, amount=li.amount, bbox=li.bbox)
                    for li in items],
        flags=[FlagOut(type=fl.type.value, severity=fl.severity.value, reason=fl.reason)
               for fl in flags],
    )
