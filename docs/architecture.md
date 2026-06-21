# LedgerPilot — Architecture

This document describes the **actually implemented** system (FastAPI + SQLite +
MCP server + Qwen models on Qwen Cloud / DashScope), not a future plan. It is
adapted from `LedgerPilot-PRD.md` §8 and reconciled with the code under
`backend/app/`.

The two diagrams below are the canonical reference for the Devpost gallery.

---

## 1. Component diagram

```mermaid
flowchart TD
    U["AP Clerk / Bookkeeper"] -->|"upload invoice / one-click demo"| FE["Web Frontend<br/>React + Vite + Tailwind<br/>(bbox overlay, approval queue)"]
    FE -->|"REST /api/*"| API["FastAPI app<br/>app.main:app"]

    subgraph ECS["Alibaba Cloud · ECS (free-tier, Singapore)"]
        API --> ORCH["Agent Orchestrator<br/>app/services/orchestrator.py<br/>Extract -> Validate -> Decide -> (HITL) -> Act -> Audit"]
        ORCH --> EXT["Extraction Service<br/>app/services/extraction.py"]
        ORCH --> CONF["Confidence Derivation<br/>app/services/confidence.py"]
        ORCH --> VAL["Deterministic Validators<br/>app/services/validation.py"]
        ORCH --> DEC["Decision Engine<br/>app/services/decision.py<br/>(thinking, 2-call think->format)"]
        ORCH --> MCPC["MCP Client (resilient)<br/>app/mcp/client.py"]
        ORCH --> AUD["Audit Trail (append-only)<br/>app/services/audit.py"]
        API --> DB[("SQLite<br/>backend/var/ledgerpilot.db<br/>docs · fields · flags · audit · vendors · POs")]
        MCPC -->|"stdio MCP, fallback in-process"| MCPS["MCP Server<br/>app/mcp/server.py<br/>tool: post_to_erp / lookup_po / lookup_vendor"]
        MCPS --> TOOLS["Tool impl<br/>app/mcp/tools.py"]
    end

    EXT -->|"live: image + bbox grounding (json_object)"| QVL["qwen3-vl-plus / qwen3-vl-flash<br/>qwen-vl-ocr (fallback)<br/>via DashScope-Intl"]
    DEC -->|"live: enable_thinking + stream"| QTXT["qwen-plus<br/>via DashScope-Intl"]
    EXT -. "replay mode (no API key)" .-> RPLY["seed/replay/*.json<br/>cached extractions"]
    TOOLS --> ERP[("Mock ERP / accounting<br/>returns transaction_id")]
    TOOLS --> PODB[("Seed PO / Vendor lookup<br/>seed/*.json")]

    ORCH -->|"NEEDS_REVIEW"| HITL["Approval Queue UI<br/>(/api/approvals)"]
    HITL --> U

    classDef qwen fill:#5a2ec2,stroke:#3a1d80,color:#fff;
    class QVL,QTXT qwen;
```

**Notes that distinguish this from a generic AP diagram:**

- The Qwen Cloud endpoint and the four model IDs (`qwen3-vl-plus`,
  `qwen3-vl-flash`, `qwen-vl-ocr`, `qwen-plus`) are pinned in
  `backend/app/core/config.py` — that file is the code-file proof of Qwen-on-Qwen-Cloud.
- **Replay mode** runs the full closed loop offline from `seed/replay/*.json`
  with **no API key** (used by CI and the offline demo).
- The MCP client tries a real stdio round-trip to the MCP server first and falls
  back to a byte-identical in-process implementation, so the loop always closes
  (`LEDGERPILOT_MCP_INPROC=1` forces in-process in CI).
- Confidence is **derived** from free/deterministic signals (self-report +
  format validity + arithmetic consistency + bbox sanity) — no paid cross-check
  call — to protect the $40 inference voucher.

---

## 2. Sequence diagram (happy path + exception path)

```mermaid
sequenceDiagram
    autonumber
    participant U as Clerk
    participant FE as Frontend
    participant API as FastAPI
    participant O as Orchestrator
    participant Q as qwen3-vl (DashScope)
    participant C as Confidence
    participant V as Validators
    participant D as Decision (qwen-plus, thinking)
    participant M as MCP post_to_erp
    participant A as Audit (append-only)

    U->>FE: Upload invoice (or pick a demo)
    FE->>API: POST /api/documents  (or /api/demos/{key})
    API->>O: process_document(doc)
    O->>A: record("upload")
    O->>Q: extract fields + line items + bbox_2d (0-1000)
    Note over Q: replay mode reads seed/replay/*.json (no API call)
    Q-->>O: RawExtraction (value, bbox_2d, raw_text, self-confidence)
    O->>A: record("extract", model/tokens/latency)
    O->>C: derive() per-field confidence + AUTO/REVIEW gate
    O->>V: validate (duplicate, arithmetic, PO match, bank-change, outlier)
    V-->>O: flags + severity
    O->>A: record("validate")
    O->>D: decide(confidences, flags, values)
    Note over D: live = think (stream, reasoning_content) then format;<br/>replay = deterministic template rationale

    alt All critical fields >= 0.95 AND no critical/warning flag
        D-->>O: AUTO_APPROVE + rationale
        O->>A: record("decide: AUTO_APPROVE")
        O->>M: post_to_erp(payload)
        M-->>O: transaction_id (via "mcp" or "in-process")
        O->>A: record("post_to_erp")
        O-->>FE: status = POSTED
    else Low-confidence field OR anomaly flag
        D-->>O: NEEDS_REVIEW + rationale
        O->>A: record("decide: NEEDS_REVIEW")
        O-->>FE: item appears in approval queue
        U->>FE: Edit & Approve (1-click)
        FE->>API: POST /api/approvals/{id}/decision
        API->>O: apply_human_decision(action, corrections)
        O->>A: record("correct" / "human_decision")
        O->>M: post_to_erp(corrected payload)
        M-->>O: transaction_id
        O->>A: record("post_to_erp")
        O-->>FE: status = POSTED
    end
```

---

## 3. Decision rule (as implemented)

`app/services/decision.py` computes a deterministic verdict first, then (in live
mode only) asks `qwen-plus` to explain it:

- **AUTO_APPROVE** — every field gated `AUTO` (critical fields cleared `>= 0.95`,
  non-critical `>= 0.90`) **and** no `WARNING`/`CRITICAL` flag.
- **NEEDS_REVIEW** — any field gated `REVIEW`, or any `WARNING`/`CRITICAL` flag.
  Critical flags (`BANK_CHANGE`, `DUPLICATE`) additionally `BLOCK` the affected
  fields so they cannot be silently posted.
- **REJECT** — reserved verdict supported by the data model and decision enum.

The thinking step uses `enable_thinking=true` with streaming and captures
`reasoning_content`; because thinking mode is incompatible with `json_object`,
the engine uses the **2-call think -> format** pattern. In replay mode the
identical-looking rationale is produced deterministically at **zero tokens**.

---

## Exporting for the Devpost gallery

GitHub renders both Mermaid blocks above natively. To produce the PNG required
for the Devpost gallery, open this file on GitHub (or in any Mermaid-aware
viewer such as the [Mermaid Live Editor](https://mermaid.live)), paste each
diagram, and export it as PNG at 2x scale. Alternatively, with the Mermaid CLI:
`npx -y @mermaid-js/mermaid-cli -i docs/architecture.md -o docs/architecture.png`
renders each fenced diagram to a numbered PNG (`architecture-1.png`,
`architecture-2.png`, ...). Add the resulting images to the Devpost submission's
image gallery alongside a screenshot of the bbox-overlay UI.
