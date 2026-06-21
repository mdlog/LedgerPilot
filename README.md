# LedgerPilot

[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](./LICENSE)
[![Built with Qwen3-VL on Qwen Cloud](https://img.shields.io/badge/Built%20with-Qwen3--VL%20on%20Qwen%20Cloud-5a2ec2.svg)](backend/app/core/config.py)
[![Deploy: Alibaba Cloud ECS](https://img.shields.io/badge/Deploy-Alibaba%20Cloud%20ECS-ff6a00.svg)](infra/deploy-ecs.md)
[![Mode: Replay (offline) / Live](https://img.shields.io/badge/Mode-Replay%20%7C%20Live-2e7d32.svg)](#quickstart)

> **A vision-grounded, confidence-gated autonomous Accounts-Payable agent.**
> **Automatic when sure, asks when unsure.**

LedgerPilot reads an invoice the way a careful bookkeeper does — it points at the
exact pixels it read each field from, scores how sure it is, runs hard
deterministic checks, and then **either posts the bill on its own or routes it to
a human for a one-click review.** Every action is written to an append-only audit
trail with the model, token count, latency, and rationale.

> Built for the **Global AI Hackathon Series with Qwen Cloud — Track 4 (Autopilot Agent)**.

---

## Table of contents

- [The problem](#the-problem)
- [How it works](#how-it-works)
- [Qwen on Qwen Cloud](#qwen-on-qwen-cloud)
- [Architecture](#architecture)
- [Quickstart](#quickstart)
  - [Replay mode (no API key)](#replay-mode-no-api-key)
  - [Live mode (Qwen Cloud)](#live-mode-qwen-cloud)
- [MCP integration](#mcp-integration)
- [Evaluation](#evaluation)
- [Deploy to Alibaba Cloud](#deploy-to-alibaba-cloud)
- [Tests & CI](#tests--ci)
- [Repository layout](#repository-layout)
- [License](#license)

---

## The problem

Accounts-Payable teams drown in invoices: every PDF or phone photo has to be
read, keyed in, matched against a purchase order, checked for arithmetic and
duplicates, and watched for fraud (a vendor "updating" its bank account is the
classic payment-redirection scam). Pure-OCR tools dump text and leave the
judgement to a human; "just let the LLM do it" tools are confidently wrong on the
20% of documents that actually matter, and you cannot tell which 20%.

LedgerPilot's thesis: **an autopilot is only trustworthy if it knows when not to
fly itself.** It automates the easy, high-confidence invoices end-to-end and
escalates exactly the ones a human should see — with the reason, the evidence
boxes, and a one-click fix.

---

## How it works

The pipeline is a single orchestrator (`backend/app/services/orchestrator.py`)
running six stages:

1. **Extract** — `qwen3-vl-plus` **grounding** returns, per field, a value, a
   `bbox_2d` in normalized `0–1000` coordinates, the raw text, and a self-report
   confidence (`app/services/extraction.py`). `qwen-vl-ocr` is the documented
   fallback for hard documents. In **replay mode** these are served from cached
   fixtures, so the full loop runs offline.
2. **Derive confidence** — confidence is **derived** from free, deterministic
   signals (self-report + format validity + arithmetic consistency + bbox
   sanity), not from a paid second model call. Each field is gated `AUTO` /
   `REVIEW` (`app/services/confidence.py`). Critical fields
   (`total_amount`, `bank_account`, `vendor_name`, `invoice_number`) must clear a
   stricter `0.95` bar.
3. **Validate** — deterministic, non-LLM checks judges trust: duplicate
   detection, line-items + tax = total arithmetic, PO matching, vendor
   **bank-account-change** (the fraud beat → always human), and spend outliers
   (`app/services/validation.py`). Critical flags `BLOCK` the affected fields.
4. **Agent decision (thinking)** — `app/services/decision.py` produces
   `AUTO_APPROVE` / `NEEDS_REVIEW` / `REJECT` plus a human-readable rationale. In
   live mode the rationale uses `qwen-plus` with **thinking mode** (streaming
   `reasoning_content`); because thinking is incompatible with `json_object`, it
   uses a **2-call think → format** pattern. In replay mode an identical-looking
   rationale is produced deterministically at zero tokens.
5. **Act via MCP** — approved invoices are posted through the **`post_to_erp`**
   Model Context Protocol tool (`app/mcp/server.py`), which returns a mock ERP
   `transaction_id`. The MCP client falls back to a byte-identical in-process
   call when no MCP runtime is available, so the loop always closes.
6. **Audit** — every step appends to an immutable trail
   (`app/services/audit.py`) with actor, action, model, tokens, latency, and
   rationale.

The web UI draws the `bbox_2d` boxes back onto the invoice, color-coded by gate
(`AUTO` green / `REVIEW` yellow / `BLOCK` red), so a reviewer sees *where* the
agent read each field and *why* it paused.

---

## Qwen on Qwen Cloud

LedgerPilot runs entirely on **Qwen models served from Qwen Cloud (DashScope
International)**. The endpoint and the exact model IDs are pinned in one place,
which is also the **code-file proof of deployment** for the hackathon:

> **Proof code file:** [`backend/app/core/config.py`](backend/app/core/config.py)

| Role in pipeline | Model ID | Where it is called |
|---|---|---|
| Vision grounding (primary extraction) | `qwen3-vl-plus` | `app/services/dashscope_client.py` → `vl_extract_json` |
| Lightweight VL tier (easy docs) | `qwen3-vl-flash` | configurable via `VL_MODEL_FLASH` |
| OCR / KIE fallback | `qwen-vl-ocr` | `app/services/dashscope_client.py` → `ocr_recognize` |
| Decision rationale (thinking) | `qwen-plus` | `app/services/dashscope_client.py` → `text_decide` |

- **Base URL:** `https://dashscope-intl.aliyuncs.com/compatible-mode/v1`
  (OpenAI-compatible, Singapore / international).
- **SDK:** the official `openai` Python client pointed at the DashScope base URL.
- **Structured output:** `response_format={"type":"json_object"}` is used for
  extraction; per DashScope rules the literal word **`json`** is present in the
  prompt, and `json_object` is **not** combined with thinking mode (hence the
  2-call decision pattern).
- **Cost discipline:** the `$40` voucher is inference-only, so confidence is
  derived from free signals rather than an extra paid cross-check call.

---

## Architecture

Full component + sequence diagrams: [`docs/architecture.md`](docs/architecture.md).

```mermaid
flowchart LR
    U["Clerk"] -->|upload / demo| FE["React + Vite UI<br/>bbox overlay"]
    FE -->|"REST /api/*"| API["FastAPI (app.main:app)"]
    API --> ORCH["Orchestrator<br/>Extract -> Confidence -> Validate -> Decide -> Act -> Audit"]
    ORCH --> EXT["Extraction"] --> QVL["qwen3-vl-plus / qwen-vl-ocr<br/>DashScope-Intl"]
    ORCH --> DEC["Decision (thinking)"] --> QTXT["qwen-plus<br/>DashScope-Intl"]
    ORCH --> VAL["Deterministic validators"]
    ORCH --> MCP["MCP post_to_erp"] --> ERP[("Mock ERP<br/>transaction_id")]
    ORCH --> DB[("SQLite: docs, fields, flags, audit")]
    ORCH -->|NEEDS_REVIEW| HITL["Approval queue"] --> U
    EXT -. "replay (no key)" .-> RPLY["seed/replay/*.json"]
    classDef qwen fill:#5a2ec2,stroke:#3a1d80,color:#fff;
    class QVL,QTXT qwen;
```

---

## Quickstart

Two ways to run. **Replay mode needs no API key** and runs the full closed loop
offline from cached extractions — start here.

### Replay mode (no API key)

```bash
# from the repository root

# 1) Generate the demo invoices + seed data (idempotent)
python "seed/generate_demo_data.py"

# 2) Backend: venv + deps + run
cd backend
python3.12 -m venv .venv
source .venv/bin/activate            # Windows: .venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env                  # LEDGERPILOT_MODE=replay (default), no key needed
PYTHONPATH=. uvicorn app.main:app --reload --port 8000

# health check (in another terminal)
curl -s http://localhost:8000/health
# -> {"status":"ok","version":"1.0.0","mode":"replay"}
```

```bash
# 3) Frontend (new terminal, from the repository root)
cd frontend
npm install        # or: npm ci
npm run dev        # http://localhost:5173
```

Open <http://localhost:5173>, click the three one-click demos and watch:
`clean-en` auto-approves and posts; `multilingual-zh` pauses on one
low-confidence field; `hard-fraud` is blocked with `DUPLICATE` + `BANK_CHANGE`.

### Live mode (Qwen Cloud)

Set a DashScope International API key and switch the mode. Live mode calls the
real `qwen3-vl-plus` and `qwen-plus` models and expects an uploaded **raster**
image (the bundled demos are SVG, used only by replay).

```bash
cd backend
export DASHSCOPE_API_KEY=sk-...            # your DashScope-Intl key
export LEDGERPILOT_MODE=live
PYTHONPATH=. uvicorn app.main:app --port 8000

curl -s http://localhost:8000/health      # -> "mode":"live"
# upload a real invoice photo:
curl -s -F "file=@/path/to/invoice.png" http://localhost:8000/api/documents
```

You can also put these in `backend/.env`
(`LEDGERPILOT_MODE=live`, `DASHSCOPE_API_KEY=...`).

---

## MCP integration

The agent's `post_to_erp` action is a genuine **Model Context Protocol** tool,
not an internal function call — this is what the Innovation criterion rewards
("custom skills, MCP integrations").

```bash
# Run the MCP server standalone (stdio):
cd backend
PYTHONPATH=. python -m app.mcp.server

# Inspect it interactively:
npx @modelcontextprotocol/inspector python -m app.mcp.server
```

- **`post_to_erp(payload)`** — posts an approved invoice as a draft bill to the
  mock ERP and returns `{transaction_id, status: "POSTED", posted_at, ...}`. It
  never moves money; it is the agent's "act" step.
- Also exposed: **`lookup_po(po_number)`** and **`lookup_vendor(name)`**.

The orchestrator reaches the tool through a **resilient MCP client**
(`app/mcp/client.py`): it attempts a real stdio MCP round-trip and, if the MCP
runtime is unavailable (e.g. CI), falls back to the identical in-process
implementation. Set `LEDGERPILOT_MCP_INPROC=1` to force in-process. The
`via` field in the result reports which path ran (`"mcp"` or `"in-process"`).

---

## Evaluation

The eval harness turns the confidence engine from "magic" into "measured". It
runs the **real** `app.services.confidence.derive()` over a labeled synthetic
dataset and compares **extracted** values against **ground truth** (never the
human-corrected value), reporting the numbers a judge cares about.

```bash
cd backend
PYTHONPATH=. python eval/make_dataset.py   # writes 25 labeled fixtures to eval/dataset/
PYTHONPATH=. python eval/run_eval.py       # scores them; writes eval/report.md + report.json
```

It produces three artifacts:

- **(a) Overall extraction accuracy** — field-level correct/total.
- **(b) Calibration table** — fields bucketed by derived confidence; empirical
  accuracy should rise monotonically as confidence rises (the proof the score is
  meaningful).
- **(c) Gating precision / recall** — auto-accept precision (of `AUTO` fields,
  % actually correct) and error recall (of incorrect fields, % caught into
  `REVIEW`/`BLOCK`), plus any errors that leaked through as `AUTO`.

The dataset (`eval/make_dataset.py`) is deterministic: ~70% of fields are correct
with high self-confidence, ~30% are deliberately wrong (typo'd amounts, mis-read
dates, swapped digits, truncated IBANs) at lower confidence, across English,
Indonesian, and Chinese invoices. Add live ground-truth fixtures under
`backend/eval/dataset/` to extend it.

---

## Deploy to Alibaba Cloud

The backend is designed to run on a **free-tier-eligible Alibaba Cloud ECS**
instance in Singapore (same region as the DashScope International endpoint).

> Full step-by-step + **proof-of-deployment recording checklist**:
> [`infra/deploy-ecs.md`](infra/deploy-ecs.md)

Proof of deployment = a short screen **recording** of the backend running on
Alibaba Cloud (ECS console showing the running instance + a live `curl /health`
returning the mode) **plus** the code-file permalink to
[`backend/app/core/config.py`](backend/app/core/config.py). Containerization:
[`infra/Dockerfile`](infra/Dockerfile) and
[`infra/docker-compose.yml`](infra/docker-compose.yml).

---

## Tests & CI

```bash
cd backend
PYTHONPATH=. LEDGERPILOT_MODE=replay LEDGERPILOT_MCP_INPROC=1 pytest -q
# or run the smoke test directly:
PYTHONPATH=. LEDGERPILOT_MODE=replay LEDGERPILOT_MCP_INPROC=1 python tests/test_smoke.py
```

GitHub Actions ([`.github/workflows/ci.yml`](.github/workflows/ci.yml)) runs two
jobs on every push/PR: **backend** (Python 3.12 — install deps, generate seed,
run the replay smoke test in-process) and **frontend** (Node 20 — install and
`npm run build`).

The Day-1 de-risk spike ([`scripts/day1_spike.py`](scripts/day1_spike.py))
smoke-tests all four Qwen model IDs, VL grounding `bbox_2d`, `json_object`
behaviour, and thinking-mode streaming against the live endpoint when a key is
present.

---

## Repository layout

```
.
├── backend/                 FastAPI app, MCP server, tests, eval
│   ├── app/
│   │   ├── core/config.py    <- Qwen Cloud endpoint + model IDs (proof file)
│   │   ├── services/         extraction, confidence, validation, decision, orchestrator
│   │   ├── mcp/              MCP server + resilient client + tools
│   │   └── main.py           app.main:app
│   ├── eval/run_eval.py     replay eval harness
│   └── tests/test_smoke.py  end-to-end closed-loop test
├── frontend/                React + Vite + Tailwind (bbox overlay, approvals)
├── seed/                    demo invoices + cached replay extractions + seed data
├── infra/                   Dockerfile, docker-compose.yml, deploy-ecs.md
├── scripts/day1_spike.py    Day-1 model/endpoint de-risk spike
├── docs/                    planning docs + architecture.md (diagrams)
└── .github/workflows/ci.yml CI
```

---

## License

Released under the [MIT License](./LICENSE).

LedgerPilot is an original project **built new during the hackathon submission
period** for the Global AI Hackathon Series with Qwen Cloud — **Track 4
(Autopilot Agent)**. All demo vendors, logos, and data are synthetic.
