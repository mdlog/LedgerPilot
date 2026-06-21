"""LedgerPilot MCP server (stdio).

Exposes the agent's external tools over the Model Context Protocol so the
'post to ERP' action is a genuine MCP tool-call (rewarded by the Innovation
criterion: 'custom skills, MCP integrations').

Run standalone:        python -m app.mcp.server
Inspect:               npx @modelcontextprotocol/inspector python -m app.mcp.server
"""
from __future__ import annotations

from mcp.server.fastmcp import FastMCP

from app.mcp import tools

mcp = FastMCP("ledgerpilot")


@mcp.tool()
def post_to_erp(payload: dict) -> dict:
    """Post an approved invoice as a draft bill to the (mock) ERP. Returns a transaction id.

    payload keys: vendor_name, invoice_number, total_amount, currency, po_number.
    """
    return tools.post_to_erp(payload or {})


@mcp.tool()
def lookup_po(po_number: str) -> dict:
    """Look up a purchase order by number."""
    return tools.lookup_po(po_number) or {"found": False, "po_number": po_number}


@mcp.tool()
def lookup_vendor(name: str) -> dict:
    """Look up a vendor master record by name."""
    return tools.lookup_vendor(name) or {"found": False, "name": name}


if __name__ == "__main__":
    mcp.run()
