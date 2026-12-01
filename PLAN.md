# PLAN.md — Percepat Load Daftar & Detail WO dari Server P3STE

Status: TAHAP A selesai. **Belum ada kode diubah.** Menunggu konfirmasi user sebelum eksekusi.

## Goal

1. Mengurangi waktu buka detail WO (`/api/wo-detail`) dengan memparalelkan 2 request independen ke API KAI dan menambahkan cache detail WO in-memory di GUI.
2. Mengurangi waktu load daftar WO saat filter tipe (`perawatan`/`pemeriksaan`) aktif dengan memparalelkan pengambilan halaman lanjutan di `/api/wos`.
3. Mengurangi beban antrean request ke server `api.kai.id` dengan membatasi background prefetch dari 15 halaman menjadi maksimal 1 halaman berikutnya.
4. Catatan batas eksternal: latensi server `api.kai.id/p3ste` sendiri tidak dapat dipercepat dari sisi lokal.

## Akar Masalah & Bukti

1. **Detail WO sekuensial (`web_server.py:254-255`)**:
   - `det = client.get_checklist_detail(hid)` dan `cont = client.get_content_checklist(hid)` dijalankan berurutan, padahal keduanya independen (hanya butuh `hid`). Total tunggu = $T_{\text{detail}} + T_{\text{content}}$.
2. **Klik ulang WO selalu fetch ke KAI (`app_gui.html:1470-1478`)**:
   - `loadActiveWODetail(hid)` selalu memanggil `/api/wo-detail?hid=${hid}` tanpa cache. Berpindah antar WO atau kembali ke WO yang baru dibuka memicu fetch ulang ke KAI.
3. **Filter tipe `/api/wos` loop sekuensial hingga 5 halaman (`web_server.py:193-232`)**:
   - Saat `type_filter` (`pemeriksaan`/`perawatan`) aktif dan halaman pertama belum memenuhi `limit=25`, `while` memanggil `client.get_daftar_perawatan(...)` satu per satu sampai `max_pages = 5` (hingga 5× RTT KAI berurutan).
4. **Background prefetch terlalu agresif (`app_gui.html:1128, 1335-1369`)**:
   - `WO_PREFETCH_MAX_PAGES = 15` memicu prefetch hingga 15 halaman di belakang layar. `AbortController` di browser hanya memutus fetch client, sedangkan request Python di `web_server.py` ke KAI tetap berjalan dan berbagi satu `requests.Session` (`p3ste_client.py:87`).

## Pilihan Desain (Default Aman)

- **Thread-safety request paralel (`p3ste_client.py` / `web_server.py`)**: Untuk pemanggilan paralel (`ThreadPoolExecutor`), gunakan helper yang membuat `requests.Session` ringan per-worker dengan header `Authorization` & `verify=False` dari `client` (fallback ke `request_with_retry` bila kena 401), agar tidak terjadi race condition pada satu `requests.Session` bersama.
- **Cache detail WO (`app_gui.html`)**: Gunakan `Map` in-memory di JS (TTL 3 menit mengikuti `WO_CACHE_TTL_MS = 180000`) dengan parameter `forceRefresh` pada `loadActiveWODetail(hid, forceRefresh = false)`. Otomatis di-invalidate saat ganti akun (`clearWOCacheForAccount` di `1174`), setelah Simpan (`3125-3131`), dan tombol Refresh (`3225-3236`). Tidak menyimpan detail checklist besar ke `localStorage` agar quota `localStorage` tidak penuh.
- **Prefetch hemat (`app_gui.html:1335-1369`)**: Ubah agar hanya prefetch halaman berikutnya (`startPage + 1`, maks 1 halaman) jika belum ada di cache, bukan 15 halaman.

## Task Berurutan

1. **Task 1 — `p3ste_client.py` (`85-94, 372-390`) & `web_server.py` (`248-263`)**: Tambah helper paralel aman untuk `get_checklist_detail` + `get_content_checklist` memakai `ThreadPoolExecutor(max_workers=2)` dan pakai di `/api/wo-detail`.
   - Verifikasi: `python -m py_compile p3ste_client.py web_server.py`.
2. **Task 2 — `web_server.py` (`179-245`)**: Saat `type_filter` aktif dan halaman pertama (`page`) belum mencapai `limit`, ambil sisa halaman kandidat (`page+1` s/d `page+4`) secara paralel (`ThreadPoolExecutor(max_workers=4)`), gabungkan berurutan sesuai nomor halaman hingga `limit` terpenuhi.
   - Verifikasi: `python -m py_compile web_server.py`.
3. **Task 3 — `app_gui.html` (`1125-1135, 1174-1184, 1335-1369, 1470-1479, 3125-3131, 3225-3236`)**:
   - Batasi prefetch background hanya ke halaman `startPage + 1` (1 halaman berikutnya, hapus loop 15 halaman).
   - Tambah `woDetailCache` in-memory (TTL 3 menit) di `loadActiveWODetail(hid, forceRefresh = false)`, serta bersihkan cache di `clearWOCacheForAccount()` dan force-refresh setelah `saveChecklist` (`3127, 3130`) dan `refreshData` (`3234`).
   - Verifikasi: Extract blok `<script>` `app_gui.html` lalu `node --check`.
4. **Task 4 — Tutup Tahap C (`vault/Changelog_dan_Bugfix.md`, `vault/Dashboard.md`)**: Lengkapi entri changelog dengan solusi + verifikasi, perbarui dashboard, lapor `git status --short` dan `git diff --stat`.
   - Verifikasi: Cek isi entri dan status git.

## Mitigasi Risiko

- Jika ada error 401 pada request paralel, tetap tangani dengan `request_with_retry` atau kembalikan 401 ke GUI agar tidak memicu loop login ganda bersamaan.
- Cache detail WO hanya di memori tab aktif (hilang saat reload halaman) dan selalu di-bypass saat `saveChecklist` selesai maupun saat klik Refresh, sehingga data form tidak basi.
