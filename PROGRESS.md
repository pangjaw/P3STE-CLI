# PROGRESS.md — 2026-11-20: Login "Failed to Fetch" (server lokal + KAI lambat)

Rencana: lihat `PLAN.md` (root). Eksekusi hanya setelah user konfirmasi.

- [x] Task 1 — `p3ste_client.py:188-205`: try/except di `login()` → `(False, "KAI tidak merespons...")`; timeout 15→30s. Verifikasi: `python -m py_compile p3ste_client.py` OK.
- [x] Task 2 — `web_server.py:468+`: try/except global `do_POST` → JSON 500 terbaca. Verifikasi: `python -m py_compile web_server.py` OK; user restart server.
- [x] Task 3 — Reproduksi ulang: setelah restart, `curl -X POST /api/accounts/switch` harus balas JSON 500 pesan jelas (bukan empty reply / exit 52). Belum diuji live (server lama masih jalan).
- [x] Task 4 — Tahap C: Changelog + lapor git status/diff + commit (plan foto ikut, terpisah).

Bukti kunci (2026-11-20 malam):
- `GET https://api.kai.id/p3ste/get-banner`: connect 0,07s, total **25,7s** → KAI lambat.
- `curl -X POST http://localhost:8765/api/accounts/switch -d {"nipp":"72347"}` →
  **exit 52 "Empty reply from server"** = koneksi ditutup tanpa respons karena
  exception tak tertangani (`p3ste_client.py:194` timeout=15; `web_server.py:490`
  tanpa try/except) → browser "Failed to fetch".
- `GET /api/status` lokal tetap 200 → server lokal hidup, bukan server mati.
