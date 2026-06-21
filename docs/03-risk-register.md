# 03 — Risk Register

> Risk-driven scheduling. L = Likelihood, I = Impact (1 rendah – 5 kritis), Skor = L×I. Diurut dari paling kritis. Tiap risiko punya **early-warning trigger** dan **mitigasi** yang sudah dijadwalkan di `01-execution-workflow.md`.

| ID | Risiko | L | I | Skor | Kategori | Mitigasi (dijadwalkan) | Early-warning trigger | Status |
|---|---|---|---|---|---|---|---|---|
| **R1** | **Semantic-field bbox grounding tidak reliabel** pada invoice nyata (tidak terbukti di docs first-party). Mengancam wow #1 + ~60% bobot (Innov+TD). | 3 | 5 | **15** | Teknis | Day-1 spike (M0) + **fallback OCR-line-match dibangun paralel** + abstraksi `normalize()` + Plan B confidence tanpa bbox (bbox-sanity→0, reweight). | Day-1 spike: box meleset/format beda dari asumsi. | Open |
| **R2** | **Overscoping** untuk solo 19 hari (~45–70 jam koding). Goals over-scoped 40–60%. | 4 | 4 | **16** | Scope | MoSCoW sebagai kontrak (P3); vertical slice D9; potong agresif di Go/No-Go; cut cross-check/thinking/tiered/anomaly-breadth. | D9 tanpa closed loop di layar. | Open |
| **R3** | **Proof of deployment salah bentuk** (PRD: screenshot; aturan: **rekaman**) atau dikerjakan terlalu akhir. Disqualifier. | 3 | 5 | **15** | Compliance | Deploy hello-world + **rekam proof v1 di D5–6**; redeploy + proof v2 di D14; checklist 02 §B. | D6 lewat tanpa proof terekam. | Open |
| **R4** | **Keep-alive 10–31 Juli gagal / voucher habis** saat judging (timeline PRD berhenti D19). | 3 | 5 | **15** | Compliance/Cost | Free-tier ECS (~$0); billing alert $30; cache demo; cek URL+voucher ~15 & ~25 Jul (M8). | Billing alert trigger / URL down. | Open |
| **R5** | **Stage One PASS/FAIL gagal** — penggunaan Qwen-on-Qwen-Cloud tidak terlihat / provenance kredensial salah. Nilai 0. | 2 | 5 | **10** | Compliance | Day-1 konfirmasi kredensial Qwen Cloud; config terpusat → code-file proof; pernyataan eksplisit di teks/video. | Kredensial dev dari akun Alibaba acak, bukan program. | Open |
| **R6** | **Voucher/coupon approval latency** (eksternal) memblok semua paid VL call. | 3 | 3 | **9** | Eksternal | Request **D0**; pakai free quota dulu; tidak memblok Day-1 spike. | Voucher belum muncul di billing H+2. | Open |
| **R7** | **Confidence terasa "magic"** → Innovation deflate (Risk #5 PRD). | 3 | 3 | **9** | Penilaian | Eval harness 25 invoice + tabel kalibrasi; sinyal derivasi terlihat di UI; pakai sinyal deterministik. | Reviewer tak bisa jelaskan kenapa field di-flag. | Open |
| **R8** | **$40 voucher jebol** karena cross-check double-extraction / banyak live call. | 2 | 4 | **8** | Cost | DROP cross-check; tiered+cache; kompres gambar ≤1500px; cap live call; log token dari call #1. | Spend > $20 sebelum D10. | Open |
| **R9** | **Materi tidak Bahasa Inggris** (PRD & demo script saat ini Indonesia). | 3 | 3 | **9** | Compliance | English-first sejak D1 (P6); README/teks/caption/blog EN; invoice non-EN OK. | Draft README/teks muncul dalam Bahasa Indonesia. | Open |
| **R10** | **Trademark pihak ketiga di video** (logo vendor/incumbent/ERP/musik). | 2 | 4 | **8** | Compliance | Vendor & logo sintetis; "Mock ERP" generik; musik royalty-free; trademark pass pra-upload. | Invoice "realistis" memakai nama perusahaan nyata. | Open |
| **R11** | **Thinking mode ⊥ json_object** / butuh streaming — decision engine pecah jika 1-call. | 3 | 3 | **9** | Teknis | Pola 2-panggilan (think→format); streaming handler di FastAPI; verifikasi D1. | Error/empty saat enable_thinking + response_format bersamaan. | Open |
| **R12** | **Juri tak pernah menjalankan app** → video/teks = produk; effort salah alokasi. | 3 | 3 | **9** | Penilaian | Demo & teks = prioritas (P5); rough capture dari D12; video membawa segalanya. | Banyak waktu ke robustness yang tak tampil di kamera. | Open |
| **R13** | **Deploy pertama kali ke Alibaba Cloud** lebih lama dari dugaan. | 3 | 3 | **9** | Teknis | Deploy early (D5–6) saat masih ada recovery room; infra notes; instance termurah. | D6 lewat tanpa public URL. | Open |
| **R14** | **Buffer ≈ 0** (D16–19 adalah kerja, bukan buffer) → satu hari sakit/outage tak terserap. | 4 | 3 | **12** | Jadwal | Deploy ditarik depan; video dari D12; blog pre-skeleton; submit D18 (bukan D19). | Slip 1 hari di milestone manapun. | Open |
| **R15** | **Dokumen/blog dikorbankan** saat code mepet (15% axis + prize kedua hilang). | 3 | 3 | **9** | Penilaian | README/diagram/teks ditarik ke D13–14; blog skeleton dini, diisi dari `BUILD-JOURNAL.md`. | D14 tanpa README/diagram. | Open |

---

## Top 5 Fokus Mitigasi (skor tertinggi)

1. **R2 Overscoping (16)** — MoSCoW kontrak + vertical slice D9.
2. **R1 Bbox grounding (15)** — Day-1 spike + fallback paralel.
3. **R3 Proof deployment (15)** — rekam early, dua kali.
4. **R4 Keep-alive (15)** — free-tier ECS + jadwal cek pasca-submit.
5. **R14 Buffer ≈ 0 (12)** — deploy & video ditarik ke depan, submit D18.

> **Review cadence:** evaluasi register ini di tiap Go/No-Go point (`01-execution-workflow.md` §9). Update kolom Status (Open/Mitigated/Closed) di `BUILD-JOURNAL.md`.
