"""Extraction service.

Produces a RawExtraction (per-field value + bbox + raw_text + self-confidence).

- replay mode: load curated cached extraction JSON for the demo invoices, so the
  full closed loop runs offline with no API key (used in the demo + CI).
- live mode: call qwen3-vl-plus grounding (primary). A documented OCR fallback
  path exists for when semantic-field grounding is unreliable (see
  docs/00-audit-summary.md §3.3). All coordinates are normalised to 0-1000 by
  `normalize()` so the rest of the system is coordinate-space agnostic.
"""
from __future__ import annotations

import json
from pathlib import Path
from typing import Optional

from app.core.config import REPLAY_DIR, settings
from app.schemas import RawExtraction


def _prompt() -> str:
    return (Path(__file__).resolve().parents[1] / "prompts" / "extraction.txt").read_text()


def normalize(extraction: RawExtraction, image_w: int, image_h: int) -> RawExtraction:
    """Convert any coordinate space to normalized 0-1000.

    qwen3-vl grounding already returns 0-1000 (coord_space='norm1000').
    The qwen-vl-ocr fallback returns absolute pixels (coord_space='pixel') and
    is rescaled here. This single function is the model-swap seam.
    """
    if extraction.coord_space == "norm1000":
        return extraction
    if image_w <= 0 or image_h <= 0:
        return extraction

    def rescale(b: list[float]) -> list[float]:
        if len(b) != 4:
            return []
        x0, y0, x1, y1 = b
        return [x0 / image_w * 1000, y0 / image_h * 1000,
                x1 / image_w * 1000, y1 / image_h * 1000]

    for f in extraction.fields.values():
        f.bbox_2d = rescale(f.bbox_2d)
    for li in extraction.line_items:
        li.bbox_2d = rescale(li.bbox_2d)
    extraction.coord_space = "norm1000"
    return extraction


def _load_replay(replay_key: str) -> RawExtraction:
    path = REPLAY_DIR / f"{replay_key}.json"
    if not path.exists():
        raise FileNotFoundError(
            f"No cached extraction for '{replay_key}' in {REPLAY_DIR}. "
            "Run in live mode with a DASHSCOPE_API_KEY, or add a replay fixture."
        )
    return RawExtraction(**json.loads(path.read_text()))


def extract(
    *,
    replay_key: Optional[str] = None,
    image_bytes: Optional[bytes] = None,
    mime: str = "image/png",
    image_w: int = 1000,
    image_h: int = 1414,
) -> tuple[RawExtraction, dict]:
    """Return (extraction, meta) where meta carries model/tokens/latency."""
    if not settings.is_live:
        if not replay_key:
            raise RuntimeError("replay mode requires a replay_key (demo invoice).")
        return _load_replay(replay_key), {"mode": "replay", "model": "cache", "tokens": 0, "latency_ms": 0}

    # ── live ──
    from app.services import dashscope_client as dc

    if image_bytes is None:
        # Demo SVGs aren't raster; live extraction expects an uploaded raster file.
        raise RuntimeError("live extraction requires raster image_bytes.")
    url = dc.data_url(image_bytes, mime)
    res = dc.vl_extract_json(url, _prompt())
    try:
        raw = RawExtraction(**_loads(res.content))
    except Exception:
        # Repair pass: ask nothing fancy — wrap bare field maps if needed.
        raw = _repair(res.content)
    raw = normalize(raw, image_w, image_h)
    return raw, {"mode": "live", "model": res.model, "tokens": res.tokens, "latency_ms": res.latency_ms}


def _loads(content: str) -> dict:
    content = content.strip()
    if content.startswith("```"):
        content = content.strip("`")
        content = content[content.find("{"):]
    return json.loads(content)


def _repair(content: str) -> RawExtraction:
    """Best-effort recovery from malformed JSON (NFR-5)."""
    try:
        start = content.find("{")
        end = content.rfind("}")
        data = json.loads(content[start : end + 1])
        if "fields" not in data:
            data = {"fields": data, "line_items": [], "coord_space": "norm1000"}
        return RawExtraction(**data)
    except Exception:
        return RawExtraction(fields={}, line_items=[], coord_space="norm1000")
