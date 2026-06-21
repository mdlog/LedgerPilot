"""Agent decision engine (PRD §6.4 / §10.3).

Decides AUTO_APPROVE / NEEDS_REVIEW / REJECT from the derived confidences and
validation flags, and writes a human-readable rationale.

In `live` mode the rationale uses the 2-call thinking pattern (thinking mode is
incompatible with json_object, so we think first, then format). In `replay` mode
a deterministic rationale is produced from the actual flags/fields — identical on
screen, zero tokens.
"""
from __future__ import annotations

import json

from app.core.config import settings
from app.models import Decision, FieldStatus, Severity, ValidationFlag
from app.services.confidence import FieldConfidence

_SYS = (
    "You are an accounts-payable control agent. Given extracted invoice fields "
    "with confidences and validation flags, decide AUTO_APPROVE, NEEDS_REVIEW, or "
    "REJECT. Critical fields (total_amount, bank_account, vendor_name, "
    "invoice_number) require confidence >= 0.95. Any critical anomaly forces at "
    "least NEEDS_REVIEW. Be concise."
)


def decide(
    confidences: dict[str, FieldConfidence],
    flags: list[ValidationFlag],
    field_values: dict[str, str | None],
) -> tuple[Decision, str, dict]:
    has_critical = any(f.severity == Severity.CRITICAL for f in flags)
    has_warning = any(f.severity == Severity.WARNING for f in flags)
    any_review = any(c.status != FieldStatus.AUTO for c in confidences.values())

    if has_critical or any_review:
        decision = Decision.NEEDS_REVIEW
    elif has_warning:
        decision = Decision.NEEDS_REVIEW
    else:
        decision = Decision.AUTO_APPROVE

    if settings.is_live:
        rationale, meta = _live_rationale(decision, confidences, flags, field_values)
    else:
        rationale = _template_rationale(decision, confidences, flags)
        meta = {"mode": "replay", "model": "rule", "tokens": 0, "latency_ms": 0}
    return decision, rationale, meta


def _template_rationale(decision: Decision, confidences, flags) -> str:
    if flags:
        reasons = "; ".join(f.reason for f in flags)
        return f"Flagged: {reasons} Routed to human approval before posting."
    low = [c.key for c in confidences.values() if c.status != FieldStatus.AUTO]
    if low:
        return ("Low-confidence field(s): " + ", ".join(low) +
                ". Auto-processing the rest; these need a quick human check.")
    return "All fields cleared confidence thresholds and no anomalies were found — auto-approved."


def _live_rationale(decision, confidences, flags, field_values) -> tuple[str, dict]:
    from app.services import dashscope_client as dc

    payload = {
        "fields": {k: {"value": field_values.get(k), "confidence": c.confidence,
                       "status": c.status.value} for k, c in confidences.items()},
        "flags": [{"type": f.type.value, "severity": f.severity.value, "reason": f.reason}
                  for f in flags],
        "preliminary_decision": decision.value,
    }
    user = (f"Invoice control data:\n{json.dumps(payload, ensure_ascii=False)}\n\n"
            "Explain in one sentence why this decision is correct.")
    try:
        think = dc.text_decide(_SYS, user, thinking=settings.decision_use_thinking,
                               json_mode=False)
        rationale = (think.content or think.reasoning or "").strip()
        return rationale or _template_rationale(decision, confidences, flags), {
            "mode": "live", "model": think.model, "tokens": think.tokens,
            "latency_ms": think.latency_ms,
        }
    except Exception as exc:  # graceful degradation (NFR-5)
        return _template_rationale(decision, confidences, flags), {
            "mode": "live-degraded", "model": "rule", "tokens": 0,
            "latency_ms": 0, "error": str(exc),
        }
