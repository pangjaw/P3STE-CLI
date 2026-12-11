# PROGRESS.md — Foto per aset tidak terganti saat menerapkan folder

Rencana: `PLAN.md`. Tahap A, B, dan C selesai. Tahap B dikerjakan subagent `ds/deepseek-v4.1-flash` (thinking `low`).

- [x] Task 1 — `app_gui.html`: preview terbaru, path aktif Aset 1, respons scan lama diabaikan. Verifikasi: ekstrak blok `<script>`, jalankan `node --check <file.js>` dan cek regresi runnable.
- [x] Task 2 — `cli.py`: kenali foto bernama standar pada folder parsial. Verifikasi: `python -m py_compile cli.py` dan uji matcher dengan fixture sementara.
- [x] Task 3 — `app_gui.html`, `cli.py`, `web_server.py`: verifikasi alur lokal dengan path ZP 13 MSG dan fixture. Verifikasi: cek regresi, `node --check <file.js>`, `python -m py_compile cli.py`, `git diff --check`, dan GET `/api/scan-photos` lokal tanpa simpan/submit ke KAI.

Review Tahap B (2026-12-10): batch diberi `assetBatchVersion`; scan/batch menyimpan `activeHid` sehingga batch lama berhenti dan respons WO lama diabaikan walau `initAssetPhotos` tertunda. `cli.py` memakai early return trio standar; fallback posisi hanya memakai kandidat yang belum terpakai. Regresi JS, fixture CLI duplikat, `node --check`, `py_compile`, `git diff --check`, dan e2e loopback Task 3 lulus.
