# 02 — Submission Compliance Checklist

> Tracker kepatuhan terhadap aturan resmi yang **sudah diverifikasi** (Devpost /rules, 2026-06-20). Centang sebelum submit. Item **DISQUALIFIER** = gagal → entry tidak dinilai sama sekali.

Legend: 🔴 Disqualifier/Hard-gate · 🟡 Score-affecting · ⚪ Awareness · Owner: solo (Jumardi)

---

## A. Stage One — PASS/FAIL Gate (🔴 wajib lolos sebelum scoring)

- [ ] 🔴 **Fits Track 4** — proyek jelas mengotomasi workflow bisnis end-to-end (AP). *Aksi:* di teks & video, tiru bahasa Track 4: "automates the AP workflow end-to-end with human-in-the-loop checkpoints". *(M7)*
- [ ] 🔴 **Applies Qwen-on-Qwen-Cloud (terlihat)** — Qwen model benar-benar dipanggil & dibuktikan di **linked code file**. *Aksi:* pusatkan config model/endpoint di satu file; link permalink-nya. Konfirmasi kredensial dari program Qwen Cloud (qwencloud.com), bukan akun Alibaba acak. *(D1, M7)*
- [ ] 🔴 **Built new / significantly updated after 26 Mei 2026** — history commit repo jelas post-26-Mei. *Aksi:* repo baru; catat di README. *(D0)*

## B. Core Submission Requirements

- [ ] 🔴 **Public repo** + semua source + setup instructions (README: env, API key, cara start FE+BE, seed). *(M4/M7)*
- [ ] 🔴 **LICENSE OSI di ROOT repo** — file bernama `LICENSE` (auto-detect GitHub) + dirujuk di atas README + **set field license di form Devpost**. *(D0)*
- [ ] 🔴 **Proof of Alibaba Cloud deployment — Bagian A: REKAMAN VIDEO singkat** backend berjalan di Alibaba Cloud (console instance running + request live → response). **Bukan screenshot.** *Terpisah dari demo video.* *(D6 v1, M4 final)*
- [ ] 🔴 **Proof — Bagian B: code-file permalink** yang demonstrably memakai layanan/endpoint Alibaba Cloud / Qwen Cloud. *(M4)*
- [ ] 🔴 **Architecture diagram** di-export ke **PNG/SVG** untuk gallery Devpost; komponen sesuai yang benar-benar deployed; stack difinalisasi (Python/FastAPI). *(M4)*
- [ ] 🔴 **Demo video <3:00**, **PUBLIC** di YouTube/Vimeo/Youku, menampilkan loop berfungsi; link resolve tanpa login. *(M6)*
- [ ] 🔴 **Text description** (EN): fitur + fungsi, Track 4, Qwen usage, MCP/HITL. *(M7)*
- [ ] 🔴 **Identify Track** = **Track 4 (Autopilot Agent)** di form Devpost. *(M7)*
- [ ] 🟡 **Blog/social post** (opsional, untuk **Blog Post Award $500+$500**) — EN, build-journey QwenCloud, link di submission. *(M5 draft, M7 publish)*

## C. Project Quality Requirements

- [ ] 🟡 **Installable & runs consistently** + berfungsi sesuai video/teks. *Aksi:* replay/demo mode + health check. *(M4)*
- [ ] 🔴 **Keep-alive**: deployment **live, gratis, tanpa login/paywall** dari **10–31 Juli**. *Aksi:* free-tier ECS; cek ~15 & ~25 Jul; pastikan voucher/token tak habis. *(M8)*
- [ ] 🟡 **Working project tersedia untuk judging** (URL public; jika ada kredensial, sertakan). *(M7)*

## D. Media & Bahasa

- [ ] 🔴 **Semua materi Bahasa Inggris** (atau terjemahan): README, text description, narasi/caption video, blog, label UI di demo. *(Invoice non-Inggris OK sebagai data.)* *(semua milestone)*
- [ ] 🔴 **Tanpa trademark/hak cipta pihak ketiga** di video: vendor & logo **sintetis**; mock ERP bernama generik ("Mock ERP" — bukan QuickBooks/Xero/SAP); jangan tampilkan logo/UI BILL/Tipalti/Stampli; musik royalty-free. *Aksi:* trademark pass sebelum upload. *(M6)*

## E. Awareness (accept-on-submit, no build action)

- [ ] ⚪ Deadline **9 Juli 2026, 2:00 PM PT** — submit beberapa jam lebih awal.
- [ ] ⚪ Tata kelola: hukum Singapura / arbitrase SIAC; sponsor dapat lisensi non-eksklusif + hak name/likeness 3 tahun.
- [ ] ⚪ Eligibility: usia mayoritas; bukan restricted jurisdiction — verifikasi negara domisili tidak dikecualikan.
- [ ] ⚪ Prize realistis: **Track-4 Grand Prize ($7k+$3k) + Blog Post Award** (Honorable Mention TIDAK stack dengan grand prize).

---

## F. Must-Fix Sebelum Submit (ringkasan kritis)

1. Rekaman proof backend di Alibaba Cloud (video, bukan screenshot) + code-file permalink.
2. LICENSE di root + field license Devpost.
3. Semua materi English.
4. Keep-alive sampai 31 Juli + budget cukup.
5. Video trademark-clean, public, <3:00.
6. Commit history post-26-Mei.
7. Diagram di-export ke image; stack difinalisasi.
8. Pernyataan eksplisit Track 4 + Qwen-on-Qwen-Cloud + MCP/HITL di teks & video.

> **Pre-submit (D18):** isi 100% checklist ini. Jika ada 🔴 belum centang → **jangan submit** sampai beres.
