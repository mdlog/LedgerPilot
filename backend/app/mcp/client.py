"""Resilient MCP client used by the orchestrator.

Tries a real MCP stdio round-trip to app.mcp.server; if the MCP runtime is
unavailable (e.g. in CI) it falls back to the identical in-process tool impl, so
the closed loop always completes. `via` in the result reports which path ran.
"""
from __future__ import annotations

import asyncio
import os
import sys

from app.mcp import tools

_FORCE_INPROC = os.getenv("LEDGERPILOT_MCP_INPROC", "0") == "1"


def call_post_to_erp(payload: dict) -> dict:
    if not _FORCE_INPROC:
        try:
            return asyncio.run(_post_via_mcp(payload))
        except Exception:
            pass  # fall through to in-process
    res = tools.post_to_erp(payload)
    res["via"] = "in-process"
    return res


async def _post_via_mcp(payload: dict) -> dict:
    from mcp import ClientSession, StdioServerParameters
    from mcp.client.stdio import stdio_client

    params = StdioServerParameters(
        command=sys.executable, args=["-m", "app.mcp.server"], env=dict(os.environ),
    )
    async with stdio_client(params) as (read, write):
        async with ClientSession(read, write) as session:
            await session.initialize()
            result = await session.call_tool("post_to_erp", {
                "payload": {
                    "vendor_name": payload.get("vendor_name") or "",
                    "invoice_number": payload.get("invoice_number") or "",
                    "total_amount": str(payload.get("total_amount") or ""),
                    "currency": payload.get("currency") or "",
                    "po_number": payload.get("po_number") or "",
                }
            })
            data = _unwrap(result)
            data["via"] = "mcp"
            return data


def _unwrap(result) -> dict:
    import json
    sc = getattr(result, "structuredContent", None)
    if isinstance(sc, dict):
        return sc.get("result", sc)
    for block in getattr(result, "content", []) or []:
        text = getattr(block, "text", None)
        if text:
            try:
                return json.loads(text)
            except Exception:
                return {"raw": text}
    return {}
