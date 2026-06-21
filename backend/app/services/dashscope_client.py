"""Thin wrapper around the Qwen Cloud / DashScope OpenAI-compatible API.

Only used in `live` mode. All calls go to the Singapore/international endpoint
pinned in core.config. This is deliberately small so the spike script and the
services share exactly one client.
"""
from __future__ import annotations

import base64
import time
from dataclasses import dataclass
from typing import Any, Optional

from app.core.config import settings


@dataclass
class LLMResult:
    content: str
    reasoning: str = ""
    model: str = ""
    tokens: int = 0
    latency_ms: int = 0


def _client():
    # Imported lazily so `replay` mode works without the openai package installed.
    from openai import OpenAI

    if not settings.dashscope_api_key:
        raise RuntimeError("DASHSCOPE_API_KEY is empty; cannot run in live mode.")
    return OpenAI(api_key=settings.dashscope_api_key, base_url=settings.dashscope_base_url)


def data_url(image_bytes: bytes, mime: str = "image/png") -> str:
    b64 = base64.b64encode(image_bytes).decode()
    return f"data:{mime};base64,{b64}"


def vl_extract_json(image_data_url: str, system_prompt: str, model: Optional[str] = None) -> LLMResult:
    """Per-field extraction + 0-1000 bbox via qwen3-vl grounding, json_object mode.

    NOTE: DashScope requires the literal word "json" somewhere in the request
    when response_format=json_object — it is present in the user turn below.
    """
    model = model or settings.vl_model_primary
    t0 = time.time()
    resp = _client().chat.completions.create(
        model=model,
        response_format={"type": "json_object"},
        messages=[
            {"role": "system", "content": system_prompt},
            {
                "role": "user",
                "content": [
                    {"type": "image_url", "image_url": {"url": image_data_url}},
                    {"type": "text", "text": "Extract all invoice fields and line "
                     "items as json with bbox_2d coordinates."},
                ],
            },
        ],
        temperature=0.0,
    )
    usage = getattr(resp, "usage", None)
    return LLMResult(
        content=resp.choices[0].message.content or "",
        model=model,
        tokens=getattr(usage, "total_tokens", 0) or 0,
        latency_ms=int((time.time() - t0) * 1000),
    )


def ocr_recognize(image_data_url: str, model: Optional[str] = None) -> LLMResult:
    """Fallback path: qwen-vl-ocr advanced text recognition.

    Returns text lines (with pixel coordinates when ocr_options is honoured).
    The exact ocr_options envelope must be confirmed on Day-1 (see
    scripts/day1_spike.py); we pass it via extra_body so it survives the
    OpenAI-compatible shim.
    """
    model = model or settings.ocr_model
    t0 = time.time()
    resp = _client().chat.completions.create(
        model=model,
        messages=[
            {
                "role": "user",
                "content": [
                    {"type": "image_url", "image_url": {"url": image_data_url}},
                    {"type": "text", "text": "Read all text. Return json."},
                ],
            }
        ],
        extra_body={"ocr_options": {"task": "advanced_recognition"}},
        temperature=0.0,
    )
    usage = getattr(resp, "usage", None)
    return LLMResult(
        content=resp.choices[0].message.content or "",
        model=model,
        tokens=getattr(usage, "total_tokens", 0) or 0,
        latency_ms=int((time.time() - t0) * 1000),
    )


def text_decide(system_prompt: str, user_prompt: str, *, thinking: bool,
                json_mode: bool, model: Optional[str] = None) -> LLMResult:
    """Text-model call for the decision engine.

    Thinking mode is INCOMPATIBLE with json_object on DashScope and requires
    streaming — so callers use two calls: (1) thinking+stream for the rationale,
    (2) non-thinking json_object to format the verdict.
    """
    model = model or settings.text_model
    t0 = time.time()
    client = _client()
    messages: list[dict[str, Any]] = [
        {"role": "system", "content": system_prompt},
        {"role": "user", "content": user_prompt},
    ]
    if thinking:
        stream = client.chat.completions.create(
            model=model, messages=messages, stream=True,
            extra_body={"enable_thinking": True},
        )
        reasoning_parts, content_parts, tokens = [], [], 0
        for chunk in stream:
            delta = chunk.choices[0].delta if chunk.choices else None
            if delta is None:
                continue
            rc = getattr(delta, "reasoning_content", None)
            if rc:
                reasoning_parts.append(rc)
            if getattr(delta, "content", None):
                content_parts.append(delta.content)
            if getattr(chunk, "usage", None):
                tokens = getattr(chunk.usage, "total_tokens", 0) or tokens
        return LLMResult(
            content="".join(content_parts), reasoning="".join(reasoning_parts),
            model=model, tokens=tokens, latency_ms=int((time.time() - t0) * 1000),
        )

    kwargs: dict[str, Any] = {"model": model, "messages": messages, "temperature": 0.0}
    if json_mode:
        kwargs["response_format"] = {"type": "json_object"}
    resp = client.chat.completions.create(**kwargs)
    usage = getattr(resp, "usage", None)
    return LLMResult(
        content=resp.choices[0].message.content or "",
        model=model, tokens=getattr(usage, "total_tokens", 0) or 0,
        latency_ms=int((time.time() - t0) * 1000),
    )
