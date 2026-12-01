# PROGRESS.md — 2026-12-01: Fix Jam Kembali 06:00, HTTP 500 Filter, & Refresh List WO

Rencana: `PLAN.md` (root). Eksekusi hanya setelah user perintah lanjut.

- [x] Task 1 — `app_gui.html:1311-1312, 1473-1648`: Terapkan `applyActiveWODetailToUI()` juga pada cache hit `woDetailCache` + tampilkan `data.message` saat error HTTP. Verifikasi: extract `<script>` + `node --check` OK.
- [x] Task 2 — `p3ste_client.py:179-204, 438` + `web_server.py:225-240`: Naikkan `timeout=60`, `max_workers=2`, tahan error per-halaman, dan batasi `candidate_pages` sesuai `total_from_kai`. Verifikasi: `python -m py_compile p3ste_client.py web_server.py` OK.
- [x] Task 3 — `app_gui.html:74-79, ~1430`: Tambah tombol `🔄 Refresh` di kartu Daftar Lembar Perawatan (WO) dan fungsi `refreshWOList()`. Verifikasi: extract `<script>` + `node --check` OK.
- [x] Task 4 — `vault/Changelog_dan_Bugfix.md` + `vault/Dashboard.md`: Lengkapi catatan Tahap C dan cek `git status --short` / `git diff --stat`.
