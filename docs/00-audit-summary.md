# 00 — Audit Summary & Verified Findings

> Hasil pengecekan detail `LedgerPilot-PRD.md` terhadap **aturan resmi hackathon yang sudah diverifikasi live** (Devpost, diambil 2026-06-20) + **verifikasi teknis Qwen/DashScope** (riset multi-agent + adversarial verification). Dokumen ini adalah sumber kebenaran (source of truth) yang mengoreksi bagian PRD yang keliru/asumtif.

**Tanggal audit:** 2026-06-20 · **Auditor:** multi-agent readiness audit (tech feasibility + judging + scope + compliance + adversarial verify)

---

## 1. Verdict Ringkas

LedgerPilot adalah rencana yang **sangat selaras dengan Track 4** dan **secara teknis bisa dibangun** — tetapi memenangkannya bergantung pada eksekusi yang disiplin, bukan ide. Penilaian per-axis:

| Axis | Bobot | Estimasi daya saing | Catatan kunci |
|---|---|---|---|
| Problem Value & Impact | 25% | **Strong** | Pain nyata & terkuantifikasi; tapi *value harus DITUNJUKKAN, bukan diklaim* (impact tally on-screen). |
| Technical Depth & Engineering | 30% | **Strong (di atas kertas)** | Bbox belum diverifikasi empiris; belum ada eval harness; cost under-engineered. |
| Innovation & AI Creativity | 30% | **Moderate** | "AP automation" itu kategori ramai di field 4.000+ peserta. Menang hanya jika 2 diferensiator difoto-depankan + confidence dibuat *measured*, bukan *magic*. |
| Presentation & Documentation | 15% | **Strong (rencana)** | Risiko: bahasa Inggris, dokumen dijadwalkan terlalu akhir, blog & trademark. |

**Stage One (PASS/FAIL):** Theme fit Track 4 = kuat. Satu-satunya eksposur serius = (a) membuktikan penggunaan **Qwen-on-Qwen-Cloud secara terlihat** (linked code file), dan (b) **proof of deployment 2-bagian**. Gagal salah satunya = **nilai 0**, bukan sekadar kehilangan poin.

**Peluang realistis:** kandidat kuat untuk **Honorable Mention**, dan *winnable* untuk **Track 4 Grand Prize** jika 7 highest-leverage moves (§5) dieksekusi.

---

## 2. Fact-Check: Klaim PRD vs Aturan Terverifikasi

| # | Klaim PRD | Status | Kebenaran terverifikasi |
|---|---|---|---|
| 1 | Deadline 9 Juli 2026, 14:00 PDT | ✅ Benar | **9 Juli 2026, 2:00 PM PT.** Window dibuka 26 Mei 2026. Judging 10–31 Juli. Standarkan tulis "PT". |
| 2 | Target Track 4 — Autopilot Agent | ✅ Benar & ideal | Fokus juri Track 4 = *ambiguous input · external tools · human-in-loop checkpoints · production-readiness* — map ~1:1 ke LedgerPilot. |
| 3 | Bobot juri (TD30/PV25/Innov30/Pres15) | ✅ Benar | Persis. **Tambahan:** ada **Stage One PASS/FAIL** sebelum scoring (PRD tak menyebut). Innovation eksplisit menghargai *custom skills / MCP*. |
| 4 | Voucher $40 | ⚠️ Sebagian | Benar $40, **tapi inference-only**. Compute (ECS/FC) **tidak** ditanggung voucher. |
| 5 | Prize stack: Grand + Blog + Honorable Mention | ❌ Keliru | Satu proyek hanya menang **1 grand prize**; Honorable Mention **tidak** bisa di-stack dengan grand prize. Yang bisa stack = **Grand Prize + Blog Post Award**. Grand prize = **$7.000 cash + $3.000 credits**. |
| 6 | Proof deployment = "screenshot console" | ❌ Keliru | Aturan: **rekaman video singkat** backend berjalan di Alibaba Cloud **+ link ke code file** yang memakai layanan Alibaba Cloud. Screenshot **tidak cukup**. |
| 7 | License OSI (MIT/Apache) | ⚠️ Sebagian | Harus **file `LICENSE` di ROOT repo** (auto-detect GitHub) + dirujuk di atas README + field license Devpost. |
| 8 | Demo video <3 mnt di YouTube/Vimeo/Youku | ✅ Benar | Tambah: **public** (bukan unlisted), **tanpa trademark pihak ketiga**, tetap live sampai 31 Juli. |
| 9 | Bahasa materi | ❌ Tak disebut | **Semua materi submission wajib Bahasa Inggris** (atau terjemahan). PRD & demo script saat ini Indonesia. |
| 10 | Keep-alive deployment | ❌ Tak disebut | Deployment wajib **live, gratis, tanpa login** dari **10–31 Juli** (judging window). Timeline PRD berhenti di Day 19. |
| 11 | Project baru | ❌ Tak disebut | Wajib **baru / di-update signifikan setelah 26 Mei 2026** — history commit harus jelas post-26-Mei. |

---

## 3. Temuan Teknis Terverifikasi (mengikat untuk arsitektur)

Diverifikasi terhadap dokumen resmi Alibaba Cloud Model Studio, cookbook Qwen3-VL, dan docs.qwencloud.com (lihat citations di §6).

### 3.1 Model & endpoint
- **Tersedia & live di DashScope International (Singapore)** — bukan deprecated, bukan China-locked: `qwen3-vl-plus`, `qwen3-vl-flash`, `qwen-vl-ocr`, `qwen-plus`.
- **Endpoint (OpenAI-compatible):** `https://dashscope-intl.aliyuncs.com/compatible-mode/v1`.
- **"Qwen Cloud" = front-door inference API** (qwencloud.com) = endpoint DashScope yang sama. **BUKAN** penyedia hosting aplikasi.

### 3.2 Bounding box — ⚠️ koreksi penting
PRD mencampur dua jalur berbeda. Yang benar:
- **Jalur A (PAKAI INI):** `qwen3-vl-plus` **2D grounding** → JSON `bbox_2d` skala **normalized 0–1000** (rescale: `coord/1000*dim`). Bisa nge-ground **field semantik** ("invoice total", "vendor name"). **Inilah yang dibutuhkan LedgerPilot.**
- **Jalur B:** `qwen-vl-ocr` (`ocr_options`) → koordinat **PIXEL ABSOLUT** (4-vertex `location` + `rotate_rect`), **bukan 0–1000**, dan `key_information_extraction`-nya **TIDAK** mengembalikan bbox per-field (hanya value).
- **Aksi:** standarkan pada **Jalur A**, bungkus konversi koordinat dalam satu fungsi `normalize()` agar model bisa di-swap.

> **⚠️ CAVEAT load-bearing (hasil adversarial verify — verdict: *holds-with-caveats*):** Tidak ada dokumentasi first-party yang membuktikan grounding **field semantik dokumen** ("the invoice total") — semua contoh resmi adalah kategori objek (mobil, orang, dst). Kemampuan ini **strukturalnya ada** tapi **reliabilitasnya BELUM terbukti** untuk invoice. → **Validasi empiris di Minggu 1 (Day 1 spike), jangan diasumsikan.** Bangun fallback paralel.

### 3.3 Fallback bbox (bangun paralel sebagai jaring pengaman)
**Hybrid value+coord match** (paling reliabel, hanya pakai perilaku terdokumentasi): panggil `qwen-vl-ocr advanced_recognition` 1× → dapat semua text-line + box pixel; ekstrak field value via `qwen3-vl-plus`; **string-match** value ke text-line untuk dapat box per-field. Sidesteps semantic grounding sepenuhnya. Biaya sen-senan/invoice.

### 3.4 Structured output — ⚠️ batasan keras
- `response_format={"type":"json_object"}` didukung **(non-thinking)**. **Prompt WAJIB memuat kata "json"** (kalau tidak → error 400).
- **Tidak ada** strict `json_schema` mode → **validasi/repair client-side wajib** (Pydantic + retry). PRD sudah berencana ini (FR-2.5/NFR-5) ✅.
- **Thinking mode TIDAK kompatibel dengan json_object.** → Decision engine pakai **pola 2-panggilan**: (1) `qwen-plus` `enable_thinking=true` (streaming wajib) untuk rationale → (2) panggilan murah non-thinking untuk format keputusan JSON.

### 3.5 Deployment & biaya
- Butuh **DUA hal**: (1) panggil Qwen model via endpoint dashscope-intl (penuhi "uses Qwen on Qwen Cloud"); (2) host FastAPI di **Alibaba Cloud ECS** (penuhi "backend running on Alibaba Cloud").
- **Rekomendasi: ECS** burstable kecil (1c1g). **Akun Alibaba Cloud baru dapat free ECS trial 12 bulan → host ~$0 sampai 31 Juli.** Hindari Function Compute (cold-start, stateless, SQLite tak persist, "prove it running" lebih ribet).
- **Biaya inference:** $40 + ~4 juta token gratis (1M/model) = **lebih dari cukup**. ~$0.002–0.01/invoice di qwen3-vl-plus. Risiko biaya sebenarnya = **compute hosting** (pakai free-tier ECS) + **keep-alive sampai 31 Juli**.
- **Cost control:** tiered model (flash→plus), kompres gambar (≤1500px), cache hasil per-hash dokumen, billing alert $30, "Free quota only" saat dev.

---

## 4. Risiko Utama yang Disurahkan (detail di `03-risk-register.md`)

1. **Bbox semantic grounding belum terbukti** — wow #1 + 60% bobot (Innov+TD). Mitigasi: Day-1 spike + fallback paralel.
2. **Proof deployment = rekaman, bukan screenshot**; 2 bagian; dijadwalkan terlalu akhir.
3. **Keep-alive 10–31 Juli** + biaya — diabaikan timeline PRD.
4. **Voucher latency** (form kupon, eksternal) — mulai Day 0.
5. **Bahasa Inggris** semua materi.
6. **Trademark** di video demo (vendor sintetis).
7. **Confidence terasa "magic"** — perlu eval/kalibrasi artifact.
8. **Overscoping** untuk solo 19 hari (~45–70 jam koding) — Goals over-scoped 40–60%.
9. **Stage One PASS/FAIL** — provenance kredensial Qwen Cloud + linked code file.

---

## 5. 7 Highest-Leverage Moves (diurutkan by score-per-effort)

1. **De-risk bbox di Day 1** + bangun abstraksi + fallback yang membuat confidence tetap jalan TANPA bbox.
2. **Kunci 2 hard submission gate lebih awal & tepat:** (a) proof deployment 2-bagian, (b) provenance Qwen Cloud. Ini *disqualifier*, bukan kehilangan poin.
3. **Ubah confidence dari "magic" → "measured":** eval artifact ~25 invoice sintetik (akurasi field-level + tabel kalibrasi). Mengangkat Innovation + Technical + Impact sekaligus.
4. **Video <3 mnt membawa segalanya** — front-load 2 diferensiator di 0:00–0:30; rehearsal cut Day 14.
5. **English-first docs, ditarik ke depan** (README + run instructions + LICENSE di root, Day 13–14).
6. **Lindungi prize kedua:** skeleton blog post lebih awal, isi sambil membangun ($500+$500 terpisah).
7. **Mode "replay" deterministik** agar loop bisa jalan tanpa latensi/kegagalan model live (lindungi judging window).

---

## 6. Sumber (citations terverifikasi)

- https://www.alibabacloud.com/help/en/model-studio/vision
- https://www.alibabacloud.com/help/en/model-studio/qwen-vl-ocr
- https://www.alibabacloud.com/help/en/model-studio/models
- https://www.alibabacloud.com/help/en/model-studio/qwen-structured-output
- https://www.alibabacloud.com/help/en/model-studio/deep-thinking
- https://github.com/QwenLM/Qwen3-VL/blob/main/cookbooks/2d_grounding.ipynb
- https://deepwiki.com/QwenLM/Qwen3-VL/5.2-spatial-understanding-and-2d-grounding
- http://docs.qwencloud.com/developer-guides/getting-started/introduction
- https://docs.qwencloud.com/resources/free-quota
- https://qwencloud-hackathon.devpost.com/ (+ /rules)
