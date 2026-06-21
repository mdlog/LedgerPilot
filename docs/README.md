# LedgerPilot — Planning & Execution Docs

Paket dokumen perencanaan untuk membawa **LedgerPilot** (Qwen Cloud Hackathon — **Track 4, Autopilot Agent**) dari PRD → submission yang menang-able. Disusun mengikuti standar industri (de-risk-first, MoSCoW, Definition of Done per milestone, risk register, compliance gate).

| Dok | Isi | Pakai kapan |
|---|---|---|
| [`../LedgerPilot-PRD.md`](../LedgerPilot-PRD.md) | PRD asli (produk). ⚠️ Ada koreksi faktual — lihat audit. | Referensi produk |
| [`00-audit-summary.md`](00-audit-summary.md) | **Source of truth.** Fact-check PRD vs aturan live + temuan teknis terverifikasi (model, bbox, cost) + highest-leverage moves. | Baca **pertama** |
| [`01-execution-workflow.md`](01-execution-workflow.md) | **Workflow utama.** Prinsip, timeline de-risked 19 hari, WBS+MoSCoW, critical path, milestone+DoD, engineering standards, Go/No-Go. | Eksekusi harian |
| [`02-compliance-checklist.md`](02-compliance-checklist.md) | Tracker syarat submission (disqualifier vs score-affecting). | D0 + pre-submit D18 |
| [`03-risk-register.md`](03-risk-register.md) | 15 risiko berperingkat + mitigasi + early-warning. | Tiap Go/No-Go |

## Fakta kunci (terverifikasi 2026-06-20)
- **Deadline:** 9 Juli 2026, 2:00 PM PT · **Judging:** 10–31 Juli (deployment wajib tetap hidup).
- **Prize:** Track-4 Grand Prize **$7k cash + $3k credits**; Blog Post Award **$500+$500** (bisa stack).
- **Stage One PASS/FAIL** lalu Innovation 30 / Technical 30 / Problem Value 25 / Presentation 15.
- **Deploy:** backend di **Alibaba Cloud ECS** (free-tier) + **rekaman proof** + code-file link. $40 voucher = inference-only.
- **Tech:** bbox 0–1000 via `qwen3-vl-plus` 2D grounding (fallback OCR-line-match); `json_object` ⊥ thinking-mode; endpoint `dashscope-intl.aliyuncs.com/compatible-mode/v1`.

## Mulai dari sini
1. Baca `00-audit-summary.md` (15 menit).
2. Kerjakan **D0 Admin Lead-Time** di `01-execution-workflow.md` §3 — **hari ini** (voucher & akun punya latency).
3. Ikuti timeline; lewati gate hanya setelah DoD terpenuhi.

> Catatan: koreksi faktual untuk PRD asli tercatat di `00-audit-summary.md` §2. PRD belum di-patch — patch atas permintaan.
