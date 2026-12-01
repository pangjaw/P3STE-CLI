# PROGRESS.md — 2026-12-01: Fix Error `BlobToImage` Foto & Pulihkan `initAssetPhotos()`

Rencana: `PLAN.md` (root). Eksekusi hanya setelah user perintah lanjut.

- [x] Task 1 — `app_gui.html:1625, 3091-3102, 3128-3133`: Pulihkan `initAssetPhotos();` di `applyActiveWODetailToUI`, amankan `imagesPayload` + hitungan foto lokal, dan bersihkan mutasi `source = 'server'` tanpa `rawUrl`. Verifikasi: extract `<script>` + `node --check` OK.
- [x] Task 2 — `web_server.py:599-622`: Validasi decode base64 & format gambar di `/api/save-checklist` sebelum kirim ke KAI. Verifikasi: `python -m py_compile web_server.py` OK; uji validasi JPEG/base64/URL relatif OK.
- [x] Task 3 — `vault/Changelog_dan_Bugfix.md` + `vault/Dashboard.md`: Lengkapi catatan Tahap C dan cek `git status --short` / `git diff --stat`.
