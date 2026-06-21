"""Append-only audit trail helper (PRD §6.7)."""
from __future__ import annotations

from sqlmodel import Session

from app.models import Actor, AuditEntry


def record(session: Session, doc_id: int, action: str, detail: str = "", *,
           actor: Actor = Actor.AGENT, model: str | None = None,
           tokens: int | None = None, latency_ms: int | None = None,
           rationale: str | None = None) -> None:
    session.add(AuditEntry(
        doc_id=doc_id, actor=actor, action=action, detail=detail,
        model=model, tokens=tokens, latency_ms=latency_ms, rationale=rationale,
    ))
    session.commit()
