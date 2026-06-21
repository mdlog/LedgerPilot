# LedgerPilot — Frontend

**Automatic when sure. Asks when unsure.**

A finance-grade, human-in-the-loop web app for invoice processing. Confident
extractions post themselves; anything uncertain routes to a person with a clear
rationale, confidence signals, and a bounding-box overlay on the original
document.

Built with **Vite + React + TypeScript + Tailwind CSS**. No UI kit, no HTTP
client library — just `fetch` and React Router.

## Quick start

```bash
# 1. Install
npm install

# 2. Point at your backend (defaults to http://localhost:8000)
cp .env.example .env
#   edit VITE_API_BASE if needed

# 3. Run the dev server
npm run dev          # http://localhost:5173

# Production build
npm run build
npm run preview
```

The backend (FastAPI) must be running and reachable at `VITE_API_BASE`. It
serves both the JSON API (`/api/...`, `/health`) and the static invoice images
referenced by each document's `source_uri`.

## Configuration

| Variable        | Default                 | Purpose                                  |
| --------------- | ----------------------- | ---------------------------------------- |
| `VITE_API_BASE` | `http://localhost:8000` | Base URL for the API and static images.  |

## Pages

- **`/` Dashboard** — impact tally (total processed, auto-rate, needs review,
  errors caught with a per-type breakdown, tokens, mode badge), a demo runner
  for the three curated invoices (run one, or "Run all 3 in order"), and a
  recent-documents table.
- **`/approvals` Approval Queue** — cards for everything in `NEEDS_REVIEW`.
- **`/documents` Documents** — full list, plus invoice upload.
- **`/documents/:id` Document Detail** — the centerpiece. A split layout with
  the invoice image and a bounding-box overlay on the left, and flags,
  rationale, editable fields with confidence signals, action bar
  (Approve / Edit & Approve / Reject), line items, and an audit timeline on the
  right.

## Overlay geometry

Bounding boxes are normalized **0–1000 on both axes**. The overlay is an
absolutely-positioned SVG with `viewBox="0 0 1000 1000"` and
`preserveAspectRatio="none"`, sized (via a `ResizeObserver`) to exactly cover
the rendered image. This maps the 0–1000 coordinate space 1:1 onto whatever
pixel size the image renders at — independent of `image_w` / `image_h`.

## Project structure

```
src/
  lib/
    api.ts        Typed API client + all backend interfaces
    format.ts     Formatting + status/severity color tokens
  components/     Reusable UI (overlay, chips, panels, timeline, …)
  pages/          Dashboard, Approvals, Documents, DocumentDetail
  App.tsx         Router
  main.tsx        Entry
```

## Design

Inter typeface, a restrained finance palette (deep navy `#0f1b2d`, slate
neutrals, and emerald / amber / red reserved strictly for confidence
semantics), rounded-xl cards, subtle borders and shadows, tabular figures for
numbers, and accessible contrast throughout.
