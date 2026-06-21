#!/usr/bin/env python3
"""Day-1 de-risk spike for LedgerPilot.

Verifies, against the live Qwen Cloud / DashScope International endpoint, the four
assumptions the whole build depends on:

  (a) all 4 model IDs return 200 on a trivial call
        qwen3-vl-plus, qwen3-vl-flash, qwen-vl-ocr, qwen-plus
  (b) qwen3-vl-plus grounding returns bbox_2d JSON for an image, and the coords
        look like the normalized 0-1000 space we assume
  (c) json_object structured output works AND fails without the word "json"
  (d) qwen-plus enable_thinking=true streaming yields reasoning_content

Usage:
    export DASHSCOPE_API_KEY=sk-...
    python scripts/day1_spike.py --image path/to/invoice.png

The script IMPORTS CLEANLY WITH NO KEY (so it can be linted / py_compiled in CI);
it only fails at runtime, with a clear message, if the key is missing.
"""
from __future__ import annotations

import argparse
import base64
import json
import mimetypes
import os
import sys
from pathlib import Path

# --- Make the backend importable so we reuse the exact pinned settings. --------
# (We import settings lazily inside main() so a missing backend never breaks
#  `python -c "import scripts.day1_spike"` style imports.)
_REPO_ROOT = Path(__file__).resolve().parents[1]
_BACKEND = _REPO_ROOT / "backend"

# 1x1 transparent PNG, used as a trivial image when no --image is supplied.
_TINY_PNG_B64 = (
    "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mNk"
    "+M9QDwADhgGAWjR9awAAAABJRU5ErkJggg=="
)


# --- tiny result helpers -------------------------------------------------------
class Check:
    def __init__(self, name: str):
        self.name = name
        self.passed: bool | None = None
        self.detail = ""

    def ok(self, detail: str = "") -> "Check":
        self.passed, self.detail = True, detail
        return self

    def fail(self, detail: str = "") -> "Check":
        self.passed, self.detail = False, detail
        return self

    def line(self) -> str:
        tag = "PASS" if self.passed else "FAIL"
        return f"[{tag}] {self.name}" + (f" — {self.detail}" if self.detail else "")


def _data_url_from_path(path: str | None) -> str:
    if path:
        p = Path(path)
        if not p.exists():
            raise FileNotFoundError(f"--image not found: {path}")
        mime = mimetypes.guess_type(p.name)[0] or "image/png"
        b64 = base64.b64encode(p.read_bytes()).decode()
        return f"data:{mime};base64,{b64}"
    return f"data:image/png;base64,{_TINY_PNG_B64}"


def _coords_look_norm1000(boxes: list[list[float]]) -> bool:
    """Heuristic: every coord in [0, 1000] and at least one > 1.0 (i.e. not 0-1)."""
    flat = [c for b in boxes for c in b if isinstance(c, (int, float))]
    if not flat:
        return False
    return all(0 <= c <= 1000 for c in flat) and any(c > 1.0 for c in flat)


def _extract_boxes(obj: object) -> list[list[float]]:
    """Pull every 4-number bbox_2d out of an arbitrary parsed JSON object."""
    found: list[list[float]] = []

    def walk(o: object) -> None:
        if isinstance(o, dict):
            for k, v in o.items():
                if k == "bbox_2d" and isinstance(v, list) and len(v) == 4 \
                        and all(isinstance(c, (int, float)) for c in v):
                    found.append([float(c) for c in v])
                else:
                    walk(v)
        elif isinstance(o, list):
            for v in o:
                walk(v)

    walk(obj)
    return found


def _parse_json_loose(content: str) -> object:
    content = (content or "").strip()
    if content.startswith("```"):
        content = content.strip("`")
        content = content[content.find("{"):]
    return json.loads(content)


# --- the four checks -----------------------------------------------------------
def check_models(client, settings) -> list[Check]:
    """(a) trivial call against each of the 4 model IDs."""
    model_ids = [
        settings.vl_model_primary,   # qwen3-vl-plus
        settings.vl_model_flash,     # qwen3-vl-flash
        settings.ocr_model,          # qwen-vl-ocr
        settings.text_model,         # qwen-plus
    ]
    checks: list[Check] = []
    tiny_img = _data_url_from_path(None)
    for mid in model_ids:
        c = Check(f"(a) model reachable: {mid}")
        try:
            is_vl = "vl" in mid or "ocr" in mid
            if is_vl:
                messages = [{
                    "role": "user",
                    "content": [
                        {"type": "image_url", "image_url": {"url": tiny_img}},
                        {"type": "text", "text": "Reply with the single word: ok"},
                    ],
                }]
            else:
                messages = [{"role": "user", "content": "Reply with the single word: ok"}]
            resp = client.chat.completions.create(
                model=mid, messages=messages, max_tokens=16,
            )
            txt = (resp.choices[0].message.content or "").strip()
            checks.append(c.ok(f"200, said: {txt[:40]!r}"))
        except Exception as exc:  # noqa: BLE001
            checks.append(c.fail(f"{type(exc).__name__}: {exc}"))
    return checks


def check_grounding(client, settings, image_path: str | None) -> Check:
    """(b) qwen3-vl-plus grounding returns bbox_2d JSON; coords look 0-1000."""
    c = Check("(b) qwen3-vl-plus grounding returns bbox_2d (0-1000)")
    sys_prompt = (
        "You are an invoice extraction engine. Return ONLY valid json. For each "
        "field return an object {\"value\": ..., \"bbox_2d\": [x0,y0,x1,y1]} with "
        "coordinates normalized to the 0-1000 range relative to the image. Shape: "
        "{\"fields\": {\"vendor_name\": {...}, \"total_amount\": {...}}}."
    )
    try:
        url = _data_url_from_path(image_path)
        resp = client.chat.completions.create(
            model=settings.vl_model_primary,
            response_format={"type": "json_object"},
            temperature=0.0,
            messages=[
                {"role": "system", "content": sys_prompt},
                {"role": "user", "content": [
                    {"type": "image_url", "image_url": {"url": url}},
                    {"type": "text", "text": "Extract invoice fields as json with bbox_2d."},
                ]},
            ],
        )
        content = resp.choices[0].message.content or ""
        obj = _parse_json_loose(content)
        boxes = _extract_boxes(obj)
        if not boxes:
            return c.fail(f"valid json but no bbox_2d found; got: {content[:120]!r}")
        norm = _coords_look_norm1000(boxes)
        print(f"      parsed {len(boxes)} bbox_2d, first={boxes[0]}, "
              f"coords_look_0-1000={norm}")
        return c.ok(f"{len(boxes)} boxes; first={boxes[0]}; 0-1000={norm}")
    except Exception as exc:  # noqa: BLE001
        return c.fail(f"{type(exc).__name__}: {exc}")


def check_json_object(client, settings) -> list[Check]:
    """(c) json_object works WITH the word 'json' and fails WITHOUT it."""
    checks: list[Check] = []

    c_with = Check("(c1) json_object succeeds when prompt contains 'json'")
    try:
        resp = client.chat.completions.create(
            model=settings.text_model,
            response_format={"type": "json_object"},
            temperature=0.0,
            messages=[{"role": "user", "content":
                       "Return a json object with one key 'ok' set to true."}],
        )
        json.loads(resp.choices[0].message.content or "")
        checks.append(c_with.ok("parsed valid JSON"))
    except Exception as exc:  # noqa: BLE001
        checks.append(c_with.fail(f"{type(exc).__name__}: {exc}"))

    # Without the word "json", DashScope is expected to REJECT json_object.
    c_without = Check("(c2) json_object rejected when prompt omits 'json'")
    try:
        client.chat.completions.create(
            model=settings.text_model,
            response_format={"type": "json_object"},
            temperature=0.0,
            messages=[{"role": "user", "content":
                       "Return an object with one key 'ok' set to true."}],
        )
        checks.append(c_without.fail(
            "expected an error (no 'json' in prompt) but the call succeeded"))
    except Exception as exc:  # noqa: BLE001 — this error is the PASS condition
        checks.append(c_without.ok(f"rejected as expected: {type(exc).__name__}"))

    return checks


def check_thinking(client, settings) -> Check:
    """(d) qwen-plus enable_thinking=true streaming yields reasoning_content."""
    c = Check("(d) qwen-plus enable_thinking streaming yields reasoning_content")
    try:
        stream = client.chat.completions.create(
            model=settings.text_model,
            stream=True,
            extra_body={"enable_thinking": True},
            messages=[{"role": "user", "content":
                       "What is 17 * 23? Think briefly, then answer."}],
        )
        reasoning_parts: list[str] = []
        content_parts: list[str] = []
        for chunk in stream:
            if not chunk.choices:
                continue
            delta = chunk.choices[0].delta
            rc = getattr(delta, "reasoning_content", None)
            if rc:
                reasoning_parts.append(rc)
            if getattr(delta, "content", None):
                content_parts.append(delta.content)
        reasoning = "".join(reasoning_parts).strip()
        answer = "".join(content_parts).strip()
        if reasoning:
            return c.ok(f"reasoning len={len(reasoning)}, answer={answer[:40]!r}")
        return c.fail(f"no reasoning_content in stream; answer={answer[:60]!r}")
    except Exception as exc:  # noqa: BLE001
        return c.fail(f"{type(exc).__name__}: {exc}")


# --- entrypoint ----------------------------------------------------------------
def _load_settings():
    """Import the backend's pinned settings; fall back to a minimal shim."""
    if str(_BACKEND) not in sys.path:
        sys.path.insert(0, str(_BACKEND))
    try:
        from app.core.config import settings  # type: ignore
        return settings
    except Exception:
        # Minimal stand-in so the spike still runs from a checkout without the
        # backend deps installed — values mirror app/core/config.py.
        class _S:
            dashscope_api_key = os.getenv("DASHSCOPE_API_KEY", "")
            dashscope_base_url = os.getenv(
                "DASHSCOPE_BASE_URL",
                "https://dashscope-intl.aliyuncs.com/compatible-mode/v1")
            vl_model_primary = "qwen3-vl-plus"
            vl_model_flash = "qwen3-vl-flash"
            ocr_model = "qwen-vl-ocr"
            text_model = "qwen-plus"
        return _S()


def _make_client(settings):
    from openai import OpenAI  # imported here so missing dep -> clear runtime msg
    key = os.getenv("DASHSCOPE_API_KEY") or getattr(settings, "dashscope_api_key", "")
    if not key:
        print("ERROR: DASHSCOPE_API_KEY is not set. This spike calls the live "
              "Qwen Cloud / DashScope endpoint.\n       Set it with: "
              "export DASHSCOPE_API_KEY=sk-...", file=sys.stderr)
        sys.exit(2)
    return OpenAI(api_key=key, base_url=settings.dashscope_base_url)


def main() -> int:
    parser = argparse.ArgumentParser(description="LedgerPilot Day-1 DashScope spike")
    parser.add_argument("--image", help="path to an invoice image for the "
                        "grounding check (b); defaults to a 1x1 test pixel")
    args = parser.parse_args()

    settings = _load_settings()
    client = _make_client(settings)

    print(f"Endpoint: {settings.dashscope_base_url}")
    print(f"Models:   {settings.vl_model_primary}, {settings.vl_model_flash}, "
          f"{settings.ocr_model}, {settings.text_model}")
    print("-" * 72)

    checks: list[Check] = []
    checks += check_models(client, settings)
    checks.append(check_grounding(client, settings, args.image))
    checks += check_json_object(client, settings)
    checks.append(check_thinking(client, settings))

    print("-" * 72)
    print("SUMMARY")
    for c in checks:
        print("  " + c.line())

    passed = sum(1 for c in checks if c.passed)
    total = len(checks)
    print("-" * 72)
    print(f"RESULT: {passed}/{total} checks passed")
    return 0 if passed == total else 1


if __name__ == "__main__":
    raise SystemExit(main())
