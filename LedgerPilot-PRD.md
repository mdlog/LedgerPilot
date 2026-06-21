# PRD — LedgerPilot

**Vision-grounded, confidence-gated Autonomous Accounts-Payable Agent**

| | |
|---|---|
| **Product** | LedgerPilot |
| **Version** | 1.0 (Hackathon MVP) |
| **Author** | Jumardi (solo builder) |
| **Tanggal** | 20 Juni 2026 |
| **Event** | Global AI Hackathon Series with Qwen Cloud (Alibaba Cloud × Devpost) |
| **Target Track** | Track 4 — Autopilot Agent |
| **Prize stack** | Track 4 Grand Prize ($7.000 cash + $3.000 credits) **+** Blog Post Award ($500+$500). ⚠️ Honorable Mention TIDAK bisa di-stack dengan Grand Prize. |
| **Deadline** | 9 Juli 2026, **2:00 PM PT** (~19 hari). Judging 10–31 Juli (deployment wajib tetap live). |
| **Code freeze** | Hari ke-15 (4 hari buffer untuk demo & pitch) |

> ⚠️ **CATATAN KOREKSI (diverifikasi 2026-06-21).** Beberapa klaim di PRD ini sudah dikoreksi setelah cross-check terhadap aturan live + verifikasi teknis Qwen. **Sumber kebenaran = `docs/00-audit-summary.md`.** Koreksi utama: (1) proof deployment = **rekaman video** (bukan screenshot) + link code file; (2) prize stack = Grand + Blog (Honorable Mention tak stack); (3) bbox 0–1000 hanya via **qwen3-vl-plus grounding** (qwen-vl-ocr = pixel) + fallback OCR-line-match; (4) confidence **drop cross-check berbayar**, pakai sinyal deterministik; (5) decision engine pakai **2-panggilan** (thinking ⊥ json_object); (6) wajib: materi **English**, deployment **live s/d 31 Juli**, **tanpa trademark** di video, commit **post-26-Mei**, lolos **Stage One PASS/FAIL**.

---

## 1. Executive Summary

**LedgerPilot** adalah autonomous Accounts-Payable (AP) agent yang membaca invoice/receipt berantakan (foto miring, blur, multibahasa), mengekstrak setiap field dengan **bounding box + confidence score** via **Qwen3-VL document parsing**, memvalidasinya terhadap Purchase Order (PO), mendeteksi anomali/duplikat, lalu **berhenti meminta approval manusia hanya pada field yang ragu** sebelum men-draft posting ke ERP melalui MCP tool-call.

**One-liner:** *"An autonomous AP agent that reads any messy invoice, catches the errors, and only bothers a human when it's genuinely unsure."*

**Core wow moment:** Drop satu foto invoice miring & blur berbahasa campuran → dalam hitungan detik LedgerPilot menyorot tiap field dengan bounding box & confidence, menandai duplikat + PO-mismatch, lalu **pause** pada satu field ber-confidence rendah → setelah satu klik approval, agent "post to ERP" dan menampilkan audit trail. **Loop tertutup, terasa seperti produk — bukan demo mainan.**

**Kenapa menang:** memenuhi sinyal juri secara langsung — Technical Depth & Engineering (30%) lewat eksploitasi Qwen3-VL grounding yang jarang dipakai peserta, Problem Value (25%) lewat pain bisnis berbayar yang nyata, Innovation (30%) lewat confidence-gated HITL, dan Presentation (15%) lewat demo yang menutup loop dengan jelas dalam <3 menit.

---

## 2. Problem Statement

Tim finance memproses invoice secara manual dengan biaya **median ~$21 per invoice** (top-quartile ~$10, manual workflow ~$15–$40 menurut benchmark APQC & Ardent Partners). Ini pain berfrekuensi **harian**, berulang, dan rawan error. Tiga kegagalan tools yang ada:

1. **Gagal pada dokumen visual berantakan.** Incumbent (BILL, Tipalti, Stampli) dibangun di era OCR template — akurasi anjlok pada foto miring, blur, low-light, atau layout non-standar.
2. **Lemah multibahasa.** Mayoritas US/English-centric; SMB emerging market (invoice campur Indonesia/Mandarin/Arab/Thai) kurang dilayani.
3. **Otomasi "all-or-nothing".** Tools mendorong full automation, padahal di finance **satu error mahal**. Tidak ada confidence-aware gating yang cerdas — auto kalau yakin, tanya manusia kalau ragu.

**Akibatnya:** AP clerk & bookkeeper menghabiskan waktu berharga untuk data-entry manual dan double-checking, sementara error tetap lolos.

**Siapa yang "crawl across broken glass" untuk solusi ini:** AP/finance clerk di SMB dan outsourced bookkeeping/accounting firms yang memproses 200–2,000 invoice/bulan.

---

## 3. Goals & Non-Goals

### 3.1 Goals (yang AKAN dibangun)

- **G1** — Ekstraksi field invoice ber-grounding (bounding box) + per-field confidence via Qwen3-VL.
- **G2** — Validasi otomatis: PO-matching, duplicate detection, arithmetic/total check, anomaly flags.
- **G3** — Confidence-gated human-in-the-loop: auto-process field ber-confidence tinggi, route field ragu/anomali ke approval queue.
- **G4** — Agentic reasoning loop (Qwen3 thinking mode) yang memutuskan kapan auto, kapan eskalasi, dan menyusun rationale.
- **G5** — MCP tool-call untuk "post to ERP" (mock accounting API).
- **G6** — HITL approval UI yang menampilkan dokumen + overlay bounding box + confidence + alasan flag, dengan koreksi 1-klik.
- **G7** — Audit trail setiap aksi & keputusan agent.
- **G8** — Deploy backend di Alibaba Cloud + proof of deployment + architecture diagram + repo open-source (syarat submission).

### 3.2 Non-Goals (yang TIDAK dibangun — anti-overscoping)

- ❌ Integrasi ERP/accounting riil (QuickBooks/Xero/SAP) → **MOCK via MCP**.
- ❌ Payment rails / disbursement nyata (ACH, virtual card) → hanya "draft payment", tidak eksekusi.
- ❌ Multi-vertical (klaim asuransi, RFP, onboarding) → **satu vertical: invoice/AP saja**.
- ❌ Multi-tenant auth, billing, RBAC penuh → single-user demo scope.
- ❌ Fine-tuning model → pakai prompt engineering + few-shot + structured output.
- ❌ Mobile app native → web responsive cukup.
- ❌ Real-time vendor database → seed data sintetis.

> **Prinsip:** overscoping adalah pembunuh #1 proyek hackathon. Setiap fitur di luar Goals harus di-mock atau dipotong.

---

## 4. Target Users & Personas

| Persona | Deskripsi | Kebutuhan utama | Sukses bagi mereka |
|---|---|---|---|
| **Rina — AP Clerk (SMB)** | Proses 300–800 invoice/bln di perusahaan dagang | Kurangi data-entry manual, jangan sampai bayar duplikat | Hanya review exception, sisanya auto |
| **Budi — Bookkeeper (accounting firm)** | Tangani 10+ klien, invoice multibahasa | Throughput tinggi, akurasi, audit-ready | 1 orang handle volume 3× lipat |
| **Sari — Finance Manager** | Approver, butuh kontrol & visibility | Confidence & rationale jelas sebelum approve | Trust + audit trail untuk compliance |

**Primary ICP untuk demo & pitch:** Rina (AP Clerk) + Budi (Bookkeeper) — keduanya merasakan pain harian dan punya willingness-to-pay terbukti (pasar AP automation $3.08B, 2024).

---

## 5. User Stories

**Epic A — Ingest & Extract**
- US-A1: Sebagai AP clerk, saya upload foto/PDF invoice (bahkan miring/blur) agar field-nya terekstrak otomatis.
- US-A2: Sebagai clerk, saya melihat setiap field disorot dengan bounding box di dokumen asli agar bisa verifikasi cepat.
- US-A3: Sebagai clerk, saya melihat confidence per field agar tahu mana yang perlu dicek.

**Epic B — Validate**
- US-B1: Sebagai clerk, sistem mencocokkan invoice dengan PO agar mismatch tertangkap.
- US-B2: Sebagai clerk, sistem menandai duplikat invoice agar saya tidak bayar dua kali.
- US-B3: Sebagai clerk, sistem mengecek aritmatika (line items vs total) agar salah hitung tertangkap.

**Epic C — Human-in-the-loop**
- US-C1: Sebagai clerk, hanya field ragu/anomali yang masuk approval queue agar saya tidak buang waktu pada yang sudah pasti.
- US-C2: Sebagai clerk, saya bisa koreksi nilai field dalam 1 klik dan koreksi itu tercatat.
- US-C3: Sebagai finance manager, saya melihat rationale agent (kenapa di-flag) sebelum approve.

**Epic D — Act & Audit**
- US-D1: Sebagai clerk, setelah approve, agent men-draft posting ke ERP agar saya tidak entry manual.
- US-D2: Sebagai auditor, setiap aksi/keputusan agent tercatat di audit trail yang bisa di-replay.

---

## 6. Functional Requirements

### 6.1 Module 1 — Document Ingestion
- **FR-1.1** Terima upload: JPG/PNG/PDF (single & multi-page), maks 10 MB.
- **FR-1.2** Pre-processing ringan: deteksi orientasi, normalisasi resolusi (opsional — Qwen3-VL sudah robust ke tilt/blur, jangan over-engineer).
- **FR-1.3** Untuk PDF multi-page, pisah per halaman; treat tiap invoice sebagai satu dokumen.
- **FR-1.4** Simpan original + thumbnail untuk overlay UI.

### 6.2 Module 2 — Extraction Engine (Qwen3-VL) ⭐ *core wow engine*
- **FR-2.1** Ekstrak field terstruktur **beserta bounding box** via **qwen3-vl-plus 2D grounding** (JSON `bbox_2d`, **normalized 0–1000**). ⚠️ `qwen-vl-ocr` mengembalikan **pixel absolut**, bukan 0–1000 — jangan dicampur; konversi via satu fungsi `normalize()`. Sediakan fallback OCR-line-match (lihat `docs/00-audit-summary.md` §3.3).
- **FR-2.2** Target field invoice: `vendor_name`, `vendor_tax_id`, `invoice_number`, `invoice_date`, `due_date`, `po_number`, `currency`, `subtotal`, `tax`, `total_amount`, `bank_account`, dan `line_items[]` (`description`, `qty`, `unit_price`, `amount`).
- **FR-2.3** Hasilkan **per-field confidence score** (lihat §10 untuk metode — bukan dari model secara langsung, melainkan derived).
- **FR-2.4** Dukung multibahasa (manfaatkan OCR 32 bahasa Qwen3-VL): minimal Indonesia + English + 1 non-Latin (Mandarin/Arab) untuk demo.
- **FR-2.5** Output ter-validasi terhadap JSON schema (gunakan structured-output Qwen); retry/repair jika malformed.

### 6.3 Module 3 — Validation & Anomaly Detection
- **FR-3.1** **PO-matching**: cocokkan `po_number`, vendor, dan total terhadap PO di seed DB; flag mismatch (3-way match lite: invoice ↔ PO ↔ (mock) goods receipt).
- **FR-3.2** **Duplicate detection**: hash `(vendor + invoice_number + total)`; flag jika sudah pernah diproses.
- **FR-3.3** **Arithmetic check**: `Σ line_items.amount + tax == total_amount` (toleransi pembulatan).
- **FR-3.4** **Anomaly flags**: total di luar range historis vendor, tanggal future-dated, bank account berubah dari record vendor (fraud signal), currency tak konsisten.
- **FR-3.5** Setiap flag punya `severity` (info/warning/critical) dan `reason` (human-readable).

### 6.4 Module 4 — Agent Reasoning Loop
- **FR-4.1** Orkestrasi: Extract → Validate → **Decide** → (HITL?) → Act → Audit.
- **FR-4.2** Decision engine: **pola 2-panggilan** — (1) `qwen-plus` `enable_thinking=true` (streaming) untuk rationale, lalu (2) panggilan non-thinking `json_object` untuk format keputusan `AUTO_APPROVE` / `NEEDS_REVIEW` / `REJECT`. ⚠️ thinking mode **tidak kompatibel** dengan json_object dalam satu panggilan.
- **FR-4.3** Tool-calling via MCP: `lookup_po`, `lookup_vendor`, `check_duplicate`, `post_to_erp` (mock).
- **FR-4.4** Agent menulis rationale natural-language untuk tiap keputusan (ditampilkan ke approver).

### 6.5 Module 5 — Human-in-the-Loop Approval
- **FR-5.1** Approval queue: daftar dokumen ber-status `NEEDS_REVIEW`.
- **FR-5.2** Detail view: dokumen asli + **overlay bounding box** + panel field (value, confidence, flag).
- **FR-5.3** Confidence gating visual: field ≥ threshold = hijau (auto), < threshold = kuning (review), anomali = merah.
- **FR-5.4** Koreksi inline 1-klik; koreksi tercatat ke audit + feed ke correction store (data moat).
- **FR-5.5** Aksi approver: `Approve` / `Edit & Approve` / `Reject`.

### 6.6 Module 6 — ERP Posting (Mock via MCP)
- **FR-6.1** Setelah approval, agent panggil `post_to_erp` (MCP mock) dengan payload ter-normalisasi.
- **FR-6.2** Mock mengembalikan `transaction_id` + status; tampilkan konfirmasi.
- **FR-6.3** Jangan eksekusi pembayaran nyata — hanya "draft/post bill".

### 6.7 Module 7 — Audit Trail
- **FR-7.1** Catat tiap event: upload, extract (model + tokens), validate (flags), decide (rationale), HITL action, post.
- **FR-7.2** Audit entry immutable (append-only); tampilkan timeline yang bisa di-replay.
- **FR-7.3** *(Stretch — opsional, manfaatkan skill Web3)* tulis hash audit ke testnet untuk tamper-evidence. **JANGAN kerjakan sebelum core selesai.**

---

## 7. Non-Functional Requirements

| ID | Kategori | Requirement |
|---|---|---|
| NFR-1 | **Deployment** | Backend **wajib** running di Alibaba Cloud (ECS atau Function Compute) + proof of deployment (syarat submission) |
| NFR-2 | Performance | Extract→validate→decide untuk 1 dokumen < 15 detik (demo-acceptable) |
| NFR-3 | Cost | Hemat voucher $40: tiered model (model VL ringan untuk dokumen mudah, model VL kuat untuk sulit) + caching layout per vendor |
| NFR-4 | Multilingual | Minimal 3 bahasa terdemonstrasi (ID + EN + 1 non-Latin) |
| NFR-5 | Reliability | Graceful handling: malformed JSON → repair; model timeout → retry 1× lalu route ke HITL |
| NFR-6 | Security | Bank-account-change → selalu HITL (fraud guardrail); jangan log secrets |
| NFR-7 | Observability | Token usage & latency per call tercatat (untuk demo "production-readiness") |
| NFR-8 | Open-source | Repo public + OSI license (mis. MIT/Apache-2.0); README + architecture diagram |

---

## 8. System Architecture

### 8.1 Component Diagram

```mermaid
flowchart TD
    U[AP Clerk / Bookkeeper] -->|upload invoice| FE[Web Frontend<br/>React + bbox overlay]
    FE -->|REST| API[Backend API<br/>Node/TS or Python/FastAPI]

    subgraph ALI[Alibaba Cloud · ECS / Function Compute]
        API --> ORCH[Agent Orchestrator<br/>Extract→Validate→Decide→Act]
        ORCH --> EXT[Extraction Service]
        ORCH --> VAL[Validation & Anomaly Engine]
        ORCH --> DEC[Decision Engine<br/>Qwen3 thinking mode]
        ORCH --> MCP[MCP Tool Layer]
        API --> DB[(Datastore<br/>docs · POs · vendors · audit)]
    end

    EXT -->|document parsing + bbox| QVL[Qwen3-VL<br/>via DashScope API]
    DEC -->|reasoning| QTXT[Qwen3 text model<br/>via DashScope API]
    MCP --> ERP[(Mock ERP / Accounting API)]
    MCP --> PODB[(PO / Vendor lookup)]

    ORCH -->|NEEDS_REVIEW| HITL[Approval Queue UI]
    HITL --> U
    ORCH --> AUDIT[Audit Trail<br/>append-only]
```

### 8.2 Data Flow (happy path + exception path)

```mermaid
sequenceDiagram
    participant U as Clerk
    participant FE as Frontend
    participant O as Orchestrator
    participant Q as Qwen3-VL
    participant V as Validator
    participant D as Decision (Qwen3)
    participant M as MCP/ERP

    U->>FE: Upload invoice (foto miring/blur)
    FE->>O: POST /documents
    O->>Q: Extract fields + bbox
    Q-->>O: Structured JSON + bbox + token stats
    O->>O: Derive per-field confidence
    O->>V: Validate (PO match, dup, arithmetic, anomaly)
    V-->>O: Flags + severity
    O->>D: Decide(confidence, flags) [thinking]
    alt All high-confidence & no critical flag
        D-->>O: AUTO_APPROVE + rationale
        O->>M: post_to_erp(payload)
        M-->>O: transaction_id
        O-->>FE: Done (audit logged)
    else Low-confidence field OR anomaly
        D-->>O: NEEDS_REVIEW + rationale
        O-->>FE: Show approval queue item
        U->>FE: Edit & Approve (1-click)
        FE->>O: POST /approvals/{id}/decision
        O->>M: post_to_erp(corrected payload)
        M-->>O: transaction_id
        O-->>FE: Done (correction + audit logged)
    end
```

---

## 9. Technical Stack

| Layer | Pilihan | Catatan |
|---|---|---|
| **Frontend** | React + Vite + Tailwind; canvas/SVG untuk bbox overlay | Product-design adalah diferensiasi kamu — buat UX confidence-gating yang clean |
| **Backend** | **Pilih satu, jangan dua:** Python + FastAPI **atau** Node + TypeScript | Saran: **Python/FastAPI** (ekosistem Qwen-Agent + pillow untuk image lebih mulus) |
| **VL model** | `qwen3-vl-plus` (dokumen sulit) + tier ringan untuk dokumen mudah | **Verifikasi model ID & tier flash/lite di DashScope model list** sebelum commit |
| **OCR/KIE** | `qwen-vl-ocr` untuk key-information-extraction multibahasa | Cek dukungan bbox/format di docs |
| **Text reasoning** | Qwen3 text model dengan **thinking mode** (pilih sesuai budget token) | Untuk decision rationale |
| **API gateway** | DashScope, OpenAI-compatible | Base URL: `https://dashscope-intl.aliyuncs.com/compatible-mode/v1` |
| **Agent framework** | Qwen-Agent **atau** custom loop + MCP | Custom loop lebih terkontrol untuk solo & demo |
| **MCP** | MCP server untuk tools (`post_to_erp`, `lookup_po`, dll) | Tunjukkan "custom skills / MCP integration" — eksplisit dihargai juri |
| **Datastore** | SQLite/Postgres (dev) → managed DB Alibaba Cloud (deploy) | Atau ApolloDB/RDS sesuai akses |
| **Compute** | Alibaba Cloud **ECS** atau **Function Compute** | **WAJIB** untuk proof of deployment |
| **Deploy proof** | **Rekaman video singkat** backend berjalan di Alibaba Cloud **+** link code file (`backend/app/core/config.py`) yang memakai endpoint Qwen Cloud | Syarat submission (screenshot TIDAK cukup) |

> ⚠️ **Verifikasi sebelum coding (Hari 1):** model ID persis, ketersediaan tier ringan VL, dan format output document-parsing (QwenVL HTML `data-bbox` vs JSON bbox). Akses Agent/Skills di Model Studio terbatas untuk akun tertentu — bangun orkestrasi via DashScope API langsung di kode agar aman.

---

## 10. Confidence Scoring & Gating Logic ⭐ *the differentiator*

VL model tidak selalu memberi calibrated confidence langsung. **Derive** confidence dari beberapa sinyal, lalu gating berbasis itu.

### 10.1 Confidence derivation (per field)
Kombinasikan sinyal (weighted):
- **Self-report** — minta model output `confidence: 0–1` per field via structured prompt (sinyal lemah, tapi murah).
- ~~**Cross-check consistency** — jalankan ekstraksi 2×~~ → **DIDROP** (menggandakan token vs voucher $40, tambah latensi). Bobotnya dipindah ke sinyal deterministik gratis (format-validity & arithmetic).
- **Format validity** — field lolos regex/format (tanggal valid, currency valid, tax-id pattern) → naik.
- **Arithmetic consistency** — `total` cocok dengan `Σ line items` → confidence `total` naik.
- **bbox sanity** — bbox ada & tidak overlap aneh → naik.

```
field_confidence = clamp(
    0.40 * self_report +
    0.35 * format_validity +
    0.15 * arithmetic_consistency +
    0.10 * bbox_sanity
)   # cross_check DIDROP; bobot dipindah ke format_validity & arithmetic
```

### 10.2 Gating thresholds (default — tunable)

| Kondisi | Status field | Aksi |
|---|---|---|
| confidence ≥ **0.90** & no flag | ✅ AUTO | Diterima otomatis |
| **0.70** ≤ confidence < 0.90 | 🟡 REVIEW | Masuk HITL |
| confidence < **0.70** | 🟡 REVIEW (highlight) | Masuk HITL, pre-focus |
| **Critical field** apa pun (`total_amount`, `bank_account`, `vendor_name`, `invoice_number`) < 0.95 | 🟡 REVIEW | Selalu HITL |
| **Anomaly flag** (dup, PO-mismatch, bank-change, arithmetic-fail) | 🔴 BLOCK | Selalu HITL, severity-critical |

### 10.3 Document-level decision
- Semua field AUTO & no critical/warning flag → **AUTO_APPROVE** → post to ERP.
- Ada ≥1 field REVIEW/BLOCK → **NEEDS_REVIEW** → approval queue.
- Agent selalu menulis rationale: *"Flagged: bank account differs from vendor record (last: ****1234, now: ****9876) — potential fraud, requires human approval."*

> **Pitch gold:** "LedgerPilot tidak mengklaim 100% otomatis. Ia otomatis ketika yakin, dan tahu kapan harus bertanya — itulah yang membuatnya layak dipakai di finance, di mana satu error mahal."

---

## 11. Data Model (ringkas)

```ts
Document {
  id, source_uri, thumbnail_uri, page_no,
  status: 'PROCESSING'|'AUTO_APPROVED'|'NEEDS_REVIEW'|'POSTED'|'REJECTED',
  created_at
}

ExtractedField {
  doc_id, key, value, raw_text,
  bbox: [x0,y0,x1,y1],        // normalized 0–1000
  confidence: number,          // 0–1, derived
  status: 'AUTO'|'REVIEW'|'BLOCK',
  corrected_value?: string
}

LineItem { doc_id, idx, description, qty, unit_price, amount, bbox }

ValidationFlag {
  doc_id, type: 'DUPLICATE'|'PO_MISMATCH'|'ARITHMETIC'|'BANK_CHANGE'|'OUTLIER'|'DATE',
  severity: 'info'|'warning'|'critical', reason
}

PurchaseOrder { po_number, vendor, total, currency, items[] }   // seed
Vendor { id, name, tax_id, bank_account, total_range_history }  // seed

AuditEntry {
  doc_id, ts, actor: 'agent'|'human',
  action, detail, model?, tokens?, rationale?, hash?  // hash optional (Web3 stretch)
}
```

---

## 12. API Design (ringkas)

| Method | Endpoint | Fungsi |
|---|---|---|
| POST | `/documents` | Upload invoice → trigger pipeline |
| GET | `/documents/{id}` | Status + extraction + flags |
| GET | `/documents/{id}/overlay` | Data bbox untuk overlay UI |
| GET | `/approvals` | Queue dokumen `NEEDS_REVIEW` |
| POST | `/approvals/{id}/decision` | `{action, field_corrections[]}` |
| POST | `/documents/{id}/post` | Trigger MCP `post_to_erp` (mock) |
| GET | `/audit/{id}` | Audit trail dokumen |

**MCP tools (server):** `lookup_po(po_number)`, `lookup_vendor(name)`, `check_duplicate(hash)`, `post_to_erp(payload)`.

---

## 13. MVP Scope — Real vs Mock

| Komponen | Status | Catatan |
|---|---|---|
| Qwen3-VL extraction + bbox | **REAL** | Core wow — prioritas #1 |
| Confidence derivation & gating | **REAL** | Diferensiasi utama |
| PO-match / duplicate / arithmetic / anomaly | **REAL** | Terhadap seed data |
| Agent decision (thinking mode) + rationale | **REAL** | Technical depth |
| MCP tool layer | **REAL** | "Custom skills/MCP" dihargai juri |
| HITL approval UI + bbox overlay | **REAL** | Product-design showcase |
| Audit trail | **REAL** | Append-only |
| Alibaba Cloud deployment + proof | **REAL** | Syarat submission |
| **ERP/accounting connection** | **MOCK** | MCP mock, return fake `transaction_id` |
| **Payment execution** | **MOCK** | Hanya "draft", tidak bayar |
| **Vendor/PO database** | **MOCK** | Seed sintetis multibahasa |
| **Invoice dataset** | **MOCK** | Sintetis + beberapa contoh realistis terkurasi |
| On-chain audit hash | **STRETCH** | Hanya jika core selesai lebih awal |

---

## 14. Milestones & Timeline (19 hari, part-time)

| Hari | Fokus | Deliverable | Gerbang |
|---|---|---|---|
| **1–2** | Setup & de-risk | Register, klaim voucher, provision Alibaba Cloud, **smoke-test Qwen3-VL extraction + bbox**, kumpulkan dataset sintetis, freeze scope | ✅ Bisa ekstrak 1 invoice dengan bbox |
| **3–6** | Extraction engine ⭐ | Pipeline Qwen3-VL → JSON+bbox, schema validation, confidence derivation, multibahasa | ✅ 5 sample invoice (3 bahasa) terekstrak akurat |
| **7–9** | Agent loop + validation | PO-match, dup, arithmetic, anomaly; decision engine (thinking); MCP mock tools | ✅ End-to-end auto path jalan |
| **10–12** | HITL UI + product design | Approval queue, bbox overlay, confidence colors, 1-click correct, rationale panel | ✅ Exception path jalan di UI |
| **13–14** | Deploy + proof | Deploy backend Alibaba Cloud, proof of deployment, architecture diagram, README, OSS license, audit trail polish | ✅ Public URL + proof siap |
| **15** | **CODE FREEZE** 🛑 | Bug-fix only, no new features | ✅ Sistem stabil untuk demo |
| **16–17** | Demo video | Rekam demo <3 menit (loop tertutup), edit, caption | ✅ Video <3 menit ter-upload |
| **18** | Blog post + docs | Tulis blog journey (Blog Post Award), finalize text description | ✅ Blog published |
| **19** | Buffer & submit | Cek 7 requirement, submit **lebih awal** | ✅ Submitted |

---

## 15. Demo Script (<3 menit — syarat submission)

**Struktur (target 2:40):**

1. **[0:00–0:20] Hook problem.** "Tim finance menghabiskan median $21 dan menit berharga per invoice. Tools yang ada gagal pada scan berantakan & multibahasa." (tampilkan tumpukan invoice miring/blur).
2. **[0:20–1:10] Wow extraction.** Drop foto invoice miring berbahasa campur → bbox + confidence muncul real-time. Tunjukkan field hijau (auto) vs kuning (review). "Qwen3-VL membaca dokumen yang OCR tradisional gagal."
3. **[1:10–1:50] Intelligence.** Tunjukkan flag: duplikat tertangkap + bank account berubah → agent **pause** minta approval, tampilkan rationale. "Ia otomatis ketika yakin, bertanya ketika ragu."
4. **[1:50–2:20] Close the loop.** 1-click Edit & Approve → agent post to ERP (mock) → `transaction_id` + audit trail muncul. "Loop tertutup — production-ready."
5. **[2:20–2:40] Why it wins.** Architecture diagram singkat + "Built on Qwen3-VL grounding + MCP, deployed on Alibaba Cloud, open-source."

**Aturan demo:** rekam layar t(actual working product), bukan slideshow. Gunakan 2–3 invoice terkurasi yang pasti jalan. Siapkan 1 invoice "hard mode" (sangat miring/blur) sebagai klimaks.

---

## 16. 3-Sentence Pitch Hook

> *"Tim finance menghabiskan median $21 dan menit berharga untuk memproses tiap invoice secara manual, dan tools yang ada gagal total pada scan berantakan & multibahasa. LedgerPilot adalah autonomous AP agent yang membaca invoice apa pun dengan Qwen3-VL document grounding, menangkap duplikat & anomali, dan hanya melibatkan manusia ketika benar-benar ragu — production-ready, bukan demo mainan. Kami menang karena mengeksploitasi kapabilitas Qwen3-VL yang hampir tak dipakai peserta lain, memecahkan pain bisnis berbayar yang nyata, dan menghadirkan UX confidence-gating yang bahkan incumbent belum punya."*

---

## 17. Submission Checklist (7 syarat — Rules Devpost)

- [ ] **Public repo** + OSI license (**file `LICENSE` di ROOT** + set field license di Devpost)
- [ ] **Proof of Alibaba Cloud deployment** = **rekaman video** backend live di Alibaba Cloud **+** link code file
- [ ] **Architecture diagram** (export ke PNG/SVG; pakai §8.1 / `docs/architecture.md`)
- [ ] **Demo video < 3 menit** (public di YouTube/Vimeo/Youku)
- [ ] **Text description** (problem, solution, tech, Qwen usage)
- [ ] **Track disebut** = Track 4 (Autopilot Agent)
- [ ] **Blog post** (opsional tapi = Blog Post Award $500+$500) — publish & link
- [ ] **Semua materi Bahasa Inggris** (README, teks, narasi/caption video, blog)
- [ ] **Deployment tetap live** & gratis 10–31 Juli (judging window)
- [ ] **Video tanpa trademark** pihak ketiga (vendor sintetis, "Mock ERP")
- [ ] **History commit** repo jelas setelah 26 Mei 2026
- [ ] **Stage One** lolos: Track 4 jelas + Qwen-on-Qwen-Cloud terlihat di code file

---

## 18. Success Metrics

**Hackathon (judging-aligned):**
- Extraction accuracy pada demo set ≥ 90% field-level.
- End-to-end loop tertutup (extract → validate → HITL → post → audit) jalan tanpa intervensi manual di luar approval.
- Demo <3 menit menyampaikan wow dengan jelas.
- Proof of deployment + architecture diagram + OSS repo lengkap.

**Product (post-hackathon, untuk pitch/PMF):**
- Auto-rate (% invoice yang lolos tanpa HITL) — target naik seiring correction store tumbuh (data moat).
- Time-per-invoice turun dari menit → detik.
- Exception precision (flag yang benar-benar masalah).

---

## 19. Risks & Mitigations

| # | Risiko | Dampak | Mitigasi |
|---|---|---|---|
| 1 | **Overscoping** (pembunuh #1) | Tidak selesai | Mock semua integrasi; 1 vertical; **freeze Hari 15**; Non-Goals ketat |
| 2 | Akurasi Qwen3-VL pada dokumen ekstrem | Demo gagal/embarrassing | Confidence gating (ragu → HITL, bukan salah otomatis); kurasi demo set; `qwen-vl-ocr` untuk KIE; cross-check |
| 3 | Proof of deployment gagal / voucher $40 habis | Disqualified / mahal | Deploy & uji proof sejak Hari 13; tiered model + caching; monitor kuota token harian |
| 4 | Model ID/format VL berbeda dari asumsi | Rework | Verifikasi di Hari 1 sebelum coding; abstraksi extraction service |
| 5 | Confidence terasa "magic"/tidak kredibel ke juri | Innovation score turun | Tampilkan sinyal derivation eksplisit di UI + rationale; jelaskan di video |
| 6 | Waktu solo mepet | Scope creep | Timeline §14 sebagai kontrak; potong stretch (on-chain) tanpa ragu |

---

## 20. Post-Hackathon Roadmap (untuk narasi "real business")

- **V1.1** — Integrasi ERP nyata (QuickBooks/Xero) via koneksi resmi.
- **V1.2** — Vendor learning: correction store → few-shot template per vendor (data moat aktif).
- **V1.3** — Multi-tenant + RBAC + approval workflow (multi-approver).
- **V2** — Ekspansi vertical (expense receipts, contracts) + payment rails.
- **GTM** — PLG self-serve untuk bookkeeper/accounting firm di emerging market (multibahasa sebagai wedge); jalur cloud credits Alibaba + AI Catalyst; open-source core untuk distribusi.

---

## 21. Appendix — Contoh Prompt Extraction (starting point)

> Sesuaikan dengan format output Qwen3-VL aktual (verifikasi document-parsing vs JSON mode di DashScope).

```
System: You are an invoice extraction engine. Extract fields from the
invoice image. For EACH field return: value, bounding box as [x0,y0,x1,y1]
normalized to 0-1000, raw_text, and a self-assessed confidence 0-1.
Support multilingual documents (Indonesian, English, Chinese, Arabic).
Return ONLY valid JSON matching this schema: { ... }.
If a field is absent, return null with confidence 0.

User: <image> Extract all invoice fields and line items.
```

**Decision prompt (thinking mode):**
```
Given extracted fields with confidences and validation flags below,
decide AUTO_APPROVE / NEEDS_REVIEW / REJECT. Critical fields
(total_amount, bank_account, vendor_name, invoice_number) require
confidence >= 0.95. Any critical anomaly forces NEEDS_REVIEW.
Output decision + one-sentence human-readable rationale.
Fields: {...}  Flags: {...}
```

---

*Dokumen ini scoped untuk solo execution dalam ~19 hari. Setiap fitur di luar §3.1 Goals harus di-mock atau dipotong. Verifikasi semua klaim teknis Qwen/DashScope di Hari 1 sebelum commit arsitektur.*
