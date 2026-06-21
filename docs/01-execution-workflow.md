# 01 — Execution Workflow (LedgerPilot → Submission-Ready)

> Workflow eksekusi end-to-end untuk membawa LedgerPilot dari PRD → submission yang menang-able di **Track 4**, mengikuti standar industri (de-risk-first, vertical slice, MoSCoW sebagai kontrak, trunk-based + CI, Definition of Done per milestone, risk-driven scheduling).
>
> **Pegangan:** sumber kebenaran teknis = `00-audit-summary.md`. Compliance gate = `02-compliance-checklist.md`. Risiko = `03-risk-register.md`.

**Konteks:** solo, part-time (~3–5 jam/hari ≈ 60–95 jam net, di mana ~45–70 jam adalah window koding D1–D14). Deadline **9 Juli 2026, 2:00 PM PT**. Hari ini **20 Juni 2026 (D0)**.

---

## 1. Prinsip Eksekusi (non-negotiable)

| # | Prinsip | Konsekuensi praktis |
|---|---|---|
| P1 | **De-risk first** | Bukti teknis paling berisiko (bbox grounding) dibuktikan di **D1**, sebelum arsitektur dikunci. |
| P2 | **Vertical slice** | Satu invoice end-to-end (upload→post→audit) tembus di layar paling lambat **D9**, baru lebar-kan fitur. |
| P3 | **MoSCoW = kontrak** | Kalau D11 belum ada closed loop di layar → potong `Could` & sebagian `Should` tanpa ragu. |
| P4 | **Deploy early, deploy twice** | Hello-world ke Alibaba Cloud + rekam proof di **D5–D6** (bukan D13). Redeploy backend asli D13–14. |
| P5 | **Demo & teks = produk** | Juri boleh menilai **tanpa menjalankan app**. Effort condong ke yang tampil di kamera. |
| P6 | **English-first** | Semua artefak submission ditulis Inggris **sejak awal**, bukan diterjemahkan di akhir. |
| P7 | **Measured, not magic** | Confidence wajib punya eval/kalibrasi yang bisa ditunjukkan. |
| P8 | **Budget guard** | Free-tier ECS untuk host; voucher $40 hanya untuk inference; billing alert $30; cache demo. |

---

## 2. Revised Timeline (de-risked) — 19 hari

Perubahan kunci vs PRD §14: **deploy ditarik ke D5–6**, **eval harness masuk**, **English-first**, **blog skeleton dini**, **keep-alive task pasca-submit**, **proof = rekaman**.

| Hari | Tgl (2026) | Fokus | Milestone / Gate |
|---|---|---|---|
| **D0** | Jum 20 Jun | **Admin lead-time** (lihat §3) | Repo + LICENSE@root + voucher requested |
| **D1** | Sab 21 Jun | **De-risk spike** (bbox/grounding, structured-output, thinking+stream, model IDs) | **M0 GATE** ✅ |
| **D2–D3** | 22–23 Jun | Scaffold (FastAPI+React), data model, seed sintetis, extraction service abstraction + Pydantic repair, kurasi 3 invoice demo | Foundations ready |
| **D4–D6** | 24–26 Jun | **Extraction engine ⭐** (grounding primary + OCR-match fallback, multibahasa, confidence derivation) **+ DEPLOY hello-world + REKAM proof v1** | **M1 GATE** ✅ |
| **D7–D9** | 27–29 Jun | Validators (dup/arithmetic/PO/bank-change) + decision engine (2-call) + **MCP real `post_to_erp`** + audit log → **vertical slice** | **M3 GATE** ✅ (closed loop) |
| **D10–D12** | 30 Jun–2 Jul | **HITL UI** (queue, bbox overlay, confidence colors, 1-click correct, rationale) + observability + impact tally + **eval harness (25 invoice)** | Exception path + eval artifact ✅ |
| **D13–D14** | 3–4 Jul | **Redeploy backend asli** + proof v2 final + code-file permalink + export diagram PNG + README EN + draft text description + **replay mode** | **M4 GATE** ✅ |
| **D15** | Sab 5 Jul | **CODE FREEZE** 🛑 (bug-fix only) + rehearsal demo (throwaway) + finalisasi blog draft | **M5 GATE** ✅ |
| **D16–D17** | 6–7 Jul | **Demo video <3 mnt** (EN captions, trademark-clean) record→edit→upload PUBLIC | **M6 GATE** ✅ |
| **D18** | Sel 8 Jul | Finalize text desc + publish blog + jalankan compliance checklist + isi Devpost → **SUBMIT EARLY** | **M7 GATE** ✅ |
| **D19** | Rab 9 Jul (<2pm PT) | Buffer & verifikasi semua link public/resolve | Submitted ✅ |
| **POST** | 10–31 Jul | **Keep-alive** (cek URL+voucher ~15 & ~25 Jul) | **M8** (judging window) |

> **Float nyata:** D19 pagi + slack di D10–12. Kalau slip, korban pertama (urut): thinking-mode→rule, anomaly breadth, tiered routing, blog (HINDARI mengorbankan blog — pre-skeleton dini).

---

## 3. D0 — Admin Lead-Time Checklist (kerjakan HARI INI)

Item eksternal punya latency di luar kendali → mulai duluan.

- [ ] Register tim/akun di **Devpost** hackathon (email konsisten).
- [ ] Sign up **Qwen Cloud** (qwencloud.com); cek free quota di home.qwencloud.com/benefits.
- [ ] **Request voucher $40** via coupon form (lead-time! bisa berhari-hari) — verifikasi muncul di billing.
- [ ] Buat **akun Alibaba Cloud baru** (klaim **free ECS trial 12 bulan**); konfirmasi region **Singapore**.
- [ ] Buat **GitHub repo public** baru (history mulai post-26-Mei otomatis) + **`LICENSE` (MIT/Apache-2.0) di ROOT** + README skeleton (English) + `.gitignore`.
- [ ] Aktifkan **"Free quota only"** guard di Qwen Cloud selama dev; set **billing alert $30** di Alibaba Cloud.
- [ ] Buat file `BUILD-JOURNAL.md` — catat progres harian (bahan blog post; lihat §7).

---

## 4. Work Breakdown Structure (WBS)

Per workstream. Tag MoSCoW: **[M]**ust · **[S]**hould · **[C]**ould · **[W]**on't. DoD = Definition of Done.

### WS-1 · Extraction Engine ⭐ (core wow)
- **[M]** Extraction service abstraction + `normalize()` coord wrapper (swap-able model).
- **[M]** Jalur A: `qwen3-vl-plus` grounding → `{value, bbox_2d(0–1000), raw_text, self_conf}` per field; prompt memuat kata "json"; Pydantic validate+repair+retry.
- **[M]** Fallback paralel: `qwen-vl-ocr advanced_recognition` (text-line pixel boxes) + string-match value→line.
- **[M]** Field target invoice (§6.2 PRD) + `line_items[]`.
- **[S]** Multibahasa: ID + EN + 1 non-Latin (pilih **Mandarin** — paling reliabel).
- **[C]** Tiered routing flash→plus. **[C]** Per-vendor layout cache.
- **DoD:** 3 invoice kurasi (1 clean / 1 multibahasa / 1 hard) ter-ekstrak akurat + box tampil; fallback teruji.

### WS-2 · Confidence Derivation & Gating (diferensiator)
- **[M]** Derivasi dari sinyal **gratis/deterministik**: self-report + format-validity (regex tgl/currency/tax-id) + arithmetic-consistency + bbox-sanity. **(DROP paid cross-check.)**
- **[M]** Gating thresholds (§10.2 PRD) + status field AUTO/REVIEW/BLOCK + critical-field rule + anomaly→BLOCK.
- **[M]** Sinyal derivasi **terlihat di UI** (anti-"magic").
- **DoD:** field hijau/kuning/merah konsisten dengan threshold; reasoning terlihat.

### WS-3 · Validation & Anomaly
- **[S]** Duplicate (hash vendor+invoice#+total), Arithmetic (Σ line+tax==total), PO-match (seed).
- **[M]** **Bank-account-change** anomaly (beat fraud dramatis di demo) → selalu HITL.
- **[C]** Outlier/future-date/currency-inconsistency.
- **DoD:** tiap flag punya `severity`+`reason` human-readable.

### WS-4 · Agent Decision Loop
- **[S]** Decision: **pola 2-panggilan** — `qwen-plus enable_thinking=true` (stream) → rationale; lalu panggilan murah non-thinking `json_object` → `AUTO_APPROVE/NEEDS_REVIEW/REJECT`.
- **[M]** Rationale natural-language ditampilkan ke approver.
- **[C]** Thinking mode penuh (kalau waktu) — kalau mepet, single structured call cukup.
- **DoD:** keputusan + 1 kalimat rationale per dokumen.

### WS-5 · MCP Tool Layer
- **[M]** Server MCP dengan **≥1 tool nyata: `post_to_erp`** (mock ERP generik, return fake `transaction_id`).
- **[S]** `lookup_po`, `lookup_vendor`, `check_duplicate` — boleh in-process function kalau waktu mepet.
- **DoD:** `post_to_erp` benar-benar dipanggil via MCP & terlihat di demo + audit.

### WS-6 · HITL Approval UI (product showcase)
- **[M]** Approval queue (status NEEDS_REVIEW), detail view: dokumen + **bbox overlay** (canvas/SVG) + panel field (value/confidence/flag) + warna gating + **koreksi 1-klik** + panel rationale.
- **[S]** Impact tally panel (X processed / Y auto / Z exceptions / errors caught).
- **[S]** Observability: token & latency per call.
- **DoD:** exception path penuh jalan di UI; koreksi tercatat ke audit.

### WS-7 · Audit Trail
- **[M]** Append-only log tiap event (upload/extract/validate/decide/HITL/post) + timeline statis.
- **[W]** Replay re-execution. **[W]** On-chain hash (stretch — JANGAN sentuh).
- **DoD:** timeline immutable terlihat per dokumen.

### WS-8 · Deployment & Proof (HARD GATE)
- **[M]** FastAPI di **Alibaba Cloud ECS** (free-tier), public URL, SQLite di instance.
- **[M]** **Rekaman proof** (console ECS instance running + request live hit endpoint → response). *Terpisah* dari demo video.
- **[M]** **Code-file permalink** yang jelas memakai layanan Alibaba Cloud / endpoint Qwen Cloud.
- **[M]** Architecture diagram di-**export ke PNG/SVG**.
- **[S]** Replay/demo mode (loop dari cache) untuk reliabilitas judging.
- **DoD:** URL live + proof recording final + code-file link + diagram image.

### WS-9 · Submission Assets
- **[M]** README (EN, run instructions, license badge, arsitektur, "built new for this hackathon").
- **[M]** Text description Devpost (EN): Track 4 + Qwen models@Qwen Cloud + MCP/HITL.
- **[M]** Demo video <3:00 (EN captions, trademark-clean, public YouTube).
- **[S]** Blog post (EN, build-journey) → Blog Post Award.
- **[M]** Eval artifact (25 invoice → akurasi + kalibrasi) committed.
- **DoD:** semua item `02-compliance-checklist.md` ✅.

---

## 5. Critical Path & Dependency Graph

```mermaid
flowchart LR
    A[D0 Admin: voucher + ECS acct + repo/LICENSE] --> B[D1 M0: bbox spike + API smoke-test]
    B --> C[D2-3 Scaffold + data model + seed + 3 demo invoices]
    C --> D[D4-6 M1: Extraction engine + confidence]
    A --> E[D5-6 Deploy hello-world + REKAM proof v1]
    D --> F[D7-9 M3: Validators + decision + MCP + audit = CLOSED LOOP]
    F --> G[D10-12 HITL UI + eval harness + impact tally]
    G --> H[D13-14 M4: Redeploy real + proof v2 + diagram + README EN]
    E --> H
    H --> I[D15 M5: FREEZE + rehearsal + blog draft]
    I --> J[D16-17 M6: Demo video EN public]
    J --> K[D18 M7: text desc + blog + compliance + SUBMIT]
    K --> L[D19 buffer + verify]
    L --> M[POST M8: keep-alive thru Jul 31]
```

**Critical path (yang menentukan tanggal):** Admin → bbox spike → extraction → closed loop → redeploy+proof → video → submit → keep-alive. Item di luar path (anomaly breadth, thinking-mode, tiered routing, lookup tools) = buffer yang bisa dipotong.

---

## 6. Milestones & Definition of Done (Quality Gates)

Tiap milestone adalah **gate**: jangan lanjut sebelum DoD terpenuhi. Catat hasil di `BUILD-JOURNAL.md`.

| ID | Milestone | Definition of Done (gate) |
|---|---|---|
| **M0** | De-risk spike (D1) | (1) 1 invoice → per-field box usable via grounding **ATAU** fallback tervalidasi; (2) `json_object` works (+ kata "json"); (3) `qwen-plus` thinking+stream menangkap `reasoning_content`; (4) 4 model ID balas 200 di dashscope-intl; (5) voucher terlihat di billing. **Keputusan jalur bbox dikunci hari ini.** |
| **M1** | Extraction + deploy proof (D6) | 3 invoice kurasi ter-ekstrak akurat + data overlay + confidence; **hello-world live di Alibaba Cloud public URL + proof recording v1 tersimpan.** |
| **M3** | Closed loop (D9) | Vertical slice tembus: upload→extract→flag→pause→approve→`post_to_erp`(MCP)→audit, pada ≥1 invoice. |
| **M4** | Deployed + assets (D14) | Backend penuh live di Alibaba Cloud; proof recording final + code-file permalink; diagram PNG; README EN + run instructions; eval artifact committed; replay mode jalan. |
| **M5** | Code freeze (D15) | Sistem stabil; bug-fix only; rehearsal recording selesai; blog draft siap. |
| **M6** | Demo video (D17) | Video <3:00, EN captions, trademark-clean, **public** di YouTube, menampilkan loop tertutup live; 2 diferensiator di 0:00–0:30. |
| **M7** | Submitted (D18) | Semua field Devpost terisi (Track 4, license, semua link), compliance checklist 100% ✅, submitted lebih awal. |
| **M8** | Keep-alive (Jul 31) | URL public masih live & voucher belum habis pada cek ~15 & ~25 Jul. |

---

## 7. Engineering Standards (industri)

### 7.1 Struktur repo
```
ledgerpilot/
├── LICENSE                 # di ROOT (auto-detect GitHub) — MIT/Apache-2.0
├── README.md               # English: overview, arch, run instructions, Qwen usage, license badge
├── BUILD-JOURNAL.md        # catatan harian (bahan blog)
├── docs/                   # PRD, audit, workflow, compliance, risk, diagram PNG/SVG, ADRs
├── backend/                # FastAPI
│   ├── app/                # api/ services/ (extraction, confidence, validation, decision) mcp/ models/ db/
│   ├── prompts/            # extraction & decision prompts (versioned)
│   ├── eval/               # eval harness + 25 labeled synthetic invoices
│   ├── tests/
│   ├── requirements.txt / pyproject.toml
│   └── .env.example        # DASHSCOPE_API_KEY=, BASE_URL=, MODEL_IDS=
├── frontend/               # React + Vite + Tailwind (queue, overlay, panels)
├── seed/                   # synthetic vendors/POs + 3 demo invoices (no trademarks)
├── infra/                  # deploy scripts/notes (ECS), proof-of-deployment notes
└── .github/workflows/ci.yml
```

### 7.2 Version control & CI
- **Trunk-based**: `main` selalu deployable; feature branch pendek `feat/…`, `fix/…`; PR self-review (checklist) sebelum merge.
- **Conventional Commits** (`feat:`, `fix:`, `docs:`, `chore:`) — rapi & jadi bahan changelog/blog.
- **CI (GitHub Actions):** lint (ruff/eslint) + format (black/prettier) + `pytest` + build frontend. Hijau = syarat merge.
- History harus **post-26-Mei-2026** (eligibility).

### 7.3 Secrets & config
- **Tidak ada secret di repo.** `.env` di-gitignore; `.env.example` sebagai template. Di ECS: env var / secret store. Jangan log secrets (NFR-6).
- Model ID + base URL terpusat di **satu config file** → file ini sekaligus jadi **code-file proof** "uses Qwen on Qwen Cloud".

### 7.4 Reliability & observability (production-readiness signal)
- Graceful: malformed JSON→repair; timeout→retry 1×→route HITL (NFR-5).
- Log token+latency per call (NFR-7) → tampilkan sekali di UI.
- **Replay/demo mode**: env flag yang menyajikan hasil cache untuk loop demo (lindungi recording + judging window).
- Health-check endpoint untuk verifikasi keep-alive.

### 7.5 Testing & evaluation
- Unit test untuk validators deterministik (dup hash, arithmetic, gating thresholds).
- **Eval harness** (`backend/eval/`): jalankan 25 invoice berlabel → cetak akurasi field-level + **tabel kalibrasi** (field ≥0.90 benar berapa kali). Ini artifact yang mengubah confidence "magic"→"measured".

### 7.6 Definition of Done global (tiap task)
Kode merged + CI hijau · test/eval relevan lulus · tidak ada secret · dokumen/README ter-update bila perlu · terlihat berfungsi (bukan klaim).

---

## 8. Cadence Harian (ritme solo)

- **Mulai hari:** baca gate milestone aktif; pilih 1 task critical-path dulu.
- **Akhir hari (10 mnt):** update `BUILD-JOURNAL.md` (progress, blocker, keputusan, screenshot); cek apakah gate hari ini tercapai; kalau di belakang jadwal → terapkan aturan potong MoSCoW (P3) **hari itu juga**.
- **Tiap milestone:** review DoD sebagai checklist; jangan lewati gate.

---

## 9. Go / No-Go Decision Points

| Titik | Pertanyaan | Jika "tidak" |
|---|---|---|
| Akhir **D1** | Bbox grounding ATAU fallback menghasilkan box usable? | Pakai fallback OCR-match; turunkan bobot bbox-sanity→0; reweight confidence. Jangan arsitektur data model sebelum ini jelas. |
| Akhir **D6** | Hello-world live di Alibaba Cloud + proof terekam? | Stop fitur; selesaikan deployment dulu (hard gate). |
| Akhir **D9** | Closed loop tembus di layar? | Potong `Could` + thinking-mode + anomaly breadth; fokus loop. |
| Akhir **D14** | Backend penuh live + semua proof + eval artifact? | Geser polish ke `Won't`; kunci yang ada; jangan tambah fitur. |
| **D15** | Stabil? | FREEZE total; sisanya hanya video/teks/submit. |

---

## 10. Ringkasan "Cara Menang"

1. **Lolos Stage One dulu** (Qwen-on-Qwen-Cloud terlihat + proof deployment 2-bagian) — ini biner.
2. **Foto-depankan 2 diferensiator** (per-field grounding overlay + derived-confidence gating) di 30 detik pertama video & paragraf pertama teks.
3. **Buktikan, jangan klaim** — eval/kalibrasi + impact tally on-screen.
4. **Loop tertutup yang mulus** di video <3 mnt, English, trademark-clean.
5. **Amankan prize kedua** (blog) tanpa mengorbankan core.
6. **Jaga deployment hidup** sampai 31 Juli.
