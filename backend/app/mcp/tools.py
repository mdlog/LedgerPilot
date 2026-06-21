"""Pure tool implementations shared by the MCP server and the in-process client.

Keeping the logic here (free of the mcp dependency) means the MCP server and the
resilient fallback execute byte-identical behaviour.
"""
from __future__ import annotations

import json
import uuid
from datetime import datetime, timezone
from pathlib import Path

from app.core.config import SEED_DIR


def post_to_erp(payload: dict) -> dict:
    """Mock 'post bill to ERP'. Returns a transaction id — never moves money."""
    txn = "ERP-" + uuid.uuid4().hex[:12].upper()
    return {
        "transaction_id": txn,
        "status": "POSTED",
        "posted_at": datetime.now(timezone.utc).isoformat(),
        "vendor": payload.get("vendor_name"),
        "amount": payload.get("total_amount"),
        "currency": payload.get("currency"),
    }


def _seed(name: str) -> list[dict]:
    p = SEED_DIR / name
    return json.loads(Path(p).read_text()) if p.exists() else []


def lookup_po(po_number: str) -> dict | None:
    for po in _seed("purchase_orders.json"):
        if str(po.get("po_number", "")).lower() == str(po_number).lower():
            return po
    return None


def lookup_vendor(name: str) -> dict | None:
    for v in _seed("vendors.json"):
        if str(v.get("name", "")).lower() == str(name).lower():
            return v
    return None
