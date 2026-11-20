# PLAN.md — 2026-11-20: Login "Failed to Fetch" (server lokal + KAI lambat)

## Goal

Kegagalan login ke server KAI harus tampil sebagai pesan error yang bisa dibaca
di GUI ("KAI tidak merespons / kredensial salah"), bukan "Failed to fetch".

## Gejala (dikonfirmasi user, 19:46)

- Klik akun (NIPP 72347) di GUI → log: "Beralih ke akun NIPP: 72347 ..." lalu
  "[!] Error: Failed to fetch".
- Server lokal HIDUP (`GET /api/status` → 200), jadi bukan server mati.

## Akar Masalah (bukti langsung, 2026-11-20 malam)

1. **KAI sangat lambat**: `GET https://api.kai.id/p3ste/get-banner` connect 0,07s
   tapi total **25,7 detik**. `client.login()` memakai `timeout=15`
   (`p3ste_client.py:194` via `request_with_retry:115` — tanpa try/except) →
   `requests` melempar `Timeout`/`ConnectionError`.
2. **Tidak ada penangan exception di rantai handler**:
   - `web_server.py:490` `/api/accounts/switch` → `client.login(...)` tanpa try/except.
   - Sama di `/api/login` (`:478`) dan `/api/accounts/save` (`:525`).
   - `do_POST` (`web_server.py:468-472`) tidak punya try/except global
     (beda dengan beberapa endpoint GET yang sudah punya).
3. **Akibat**: exception → `BaseHTTPRequestHandler` menutup koneksi tanpa respons →
   browser `TypeError: Failed to fetch`. **Tereproduksi**: `curl -X POST
   /api/accounts/switch -d {"nipp":72347}` → **exit 52 "Empty reply from server"**.
4. `resp.json()` di `login()` (`p3ste_client.py:195`) juga bisa raise bila KAI
   membalas non-JSON (halaman error proxy) — jalur crash yang sama.
5. BUKAN penyebab: perubahan plan foto (uncommitted) — diff `web_server.py`
   hanya `else: continue` di jalur save-checklist foto (`:596-598`), tidak
   menyentuh login.

## Task Berurutan

1. **Task 1 — `p3ste_client.py:188-205` (`login`)**: bungkus `request_with_retry`
   + `resp.json()` dalam try/except → kembalikan
   `(False, "KAI tidak merespons (timeout/koneksi): <e>")`. Naikkan timeout
   login 15 → 30 detik (KAI terbukti >25s; 30 = default `request_with_retry`,
   pilihan paling aman, dicatat di PLAN sesuai AGENTS.md tahap A langkah 5).
   → Verifikasi: `python -m py_compile p3ste_client.py`.
2. **Task 2 — `web_server.py:468+` (`do_POST`)**: bungkus SELURUH body `do_POST`
   dalam try/except → `send_json({'status': 500, 'message': str(e)}, 500)`.
   Error transport KAI kembali sebagai JSON 500 yang bisa dibaca GUI, bukan
   koneksi kosong.
   → Verifikasi: `python -m py_compile web_server.py`; server harus direstart
   oleh user agar kode baru aktif.
3. **Task 3 — Reproduksi ulang (non-invasif)**: `curl -X POST
   /api/accounts/switch` saat KAI masih lambat → harus balas JSON 500 dengan
   pesan jelas (bukan empty reply). GUI akan menampilkan alert "Gagal beralih
   akun: KAI tidak merespons..." — tidak perlu ubah `switchAccount`
   (`app_gui.html:886-893` sudah menangani `d.status !== 200`).
   Login sukses sebenarnya baru terjadi saat KAI pulih — user retry sendiri.
4. **Task 4 — Tahap C**: lengkapi entri Changelog (solusi + verifikasi), lapor
   `git status --short` + `git diff --stat`, commit (termasuk hasil plan foto
   yang belum ter-commit, secara terpisah).

## Mitigasi Risiko

- Try/except di `login()` hanya mengubah jalur error (return False + pesan);
  jalur sukses tidak berubah.
- Try/except global `do_POST` tidak mengubah endpoint yang sudah punya guard
  sendiri; hanya menutup celah yang belum tertangani.
- Timeout 30s: paling lama GUI menunggu 30s per klik akun (sebelumnya 15s
  lalu crash). Acceptable; KAI memang >25s saat ini.
- Tidak menulis `accounts.json`/`session.json` secara manual oleh agen (tulis
  hanya lewat alur login normal aplikasi).

## Status

Tahap A selesai. **Berhenti — menunggu konfirmasi user untuk eksekusi Task 1-4.**
Catatan: hasil eksekusi plan foto (app_gui.html, web_server.py) masih uncommitted
dan belum diverifikasi uji nyata — ikut di-commit di Task 4 setelah login pulih.
