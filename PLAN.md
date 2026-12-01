# PLAN.md — Fix Jam Kembali 06:00, HTTP 500 Filter Tanpa Tanggal, & Refresh Daftar WO

Status: TAHAP A selesai. **Belum ada kode diubah.** Menunggu konfirmasi user sebelum eksekusi.

## Goal

1. Membuka WO dari cache (`woDetailCache`) mengembalikan seluruh isi form (jam mulai, durasi, tanggal, PPKA, evaluasi, PNC) sama persis seperti fetch dari server, sehingga kembali ke WO yang sudah disimpan tidak mereset jam ke `06:00`.
2. Klik Filter saat kolom tanggal kosong tidak mudah jatuh ke `Server API HTTP 500` akibat timeout 30s / parallel fetch berlebih, dan menampilkan pesan error asli bila server gagal.
3. Menambahkan tombol **Refresh** langsung di kartu **Daftar Lembar Perawatan (WO)** untuk menyegarkan daftar WO dari server KAI tanpa mereset sesi/form yang sedang dibuka.

## Akar Masalah & Bukti

### 1. Jam kembali ke `06:00` saat pindah WO lalu kembali (`app_gui.html:1473-1484`)
- `loadActiveWODetail(hid, forceRefresh = false)` pada cabang **cache hit** (`1477-1484`) hanya menjalankan `renderTable()`, `updateWorkTimeSummary()`, dan `initAssetPhotos()`, lalu `return`.
- Seluruh blok sinkronisasi form DOM (`1494-1640`: PPKA, Evaluasi, PNC, dan `#work-date`, `#work-start-time`, `#work-duration-min`) dilewati.
- Akibatnya, setelah Simpan WO A → buka WO B (kosong, DOM `#work-start-time` berubah jadi `06:00`) → klik kembali WO A (cache hit), input `#work-start-time` di DOM tetap `06:00` milik WO B.

### 2. `Gagal memuat WO: Server API HTTP 500` saat tanggal dikosongkan (`web_server.py`, `p3ste_client.py`, `app_gui.html`)
- **Query KAI tanpa tanggal jauh lebih lambat:** terukur `date=2026-12-01` = **2.52s** vs tanpa `date` = **9.83–11.12s** (`all`) hingga **26.14s** (`status=1&type=perawatan`). Batas `timeout=30` (`p3ste_client.py:192, 438`) mudah memicu `ReadTimeout` → HTTP 500 (`web_server.py:252-253`).
- **Parallel fetch tidak cek batas halaman & tidak tahan error parsial:** `web_server.py:226-233` memanggil `get_daftar_perawatan_pages_parallel(range(page+1, page+5))` meski `total_from_kai` sudah habis. Di `p3ste_client.py:194, 202`, kegagalan 1 dari 4 worker menjatuhkan seluruh `/api/wos` ke HTTP 500.
- **Pesan error disembunyikan:** `app_gui.html:1311-1312` hanya melempar `Server API HTTP ${res.status}` tanpa menyertakan `data.message`.

### 3. Tombol Refresh WO di kartu Daftar WO (`app_gui.html:74-79`)
- Saat ini tombol Refresh hanya ada di header global (`57-59` `refreshData()`, yang memanggil `init()` dan me-reset tampilan/akun bila belum login). Kartu **Daftar Lembar Perawatan (WO)** (`74-79`) hanya memiliki badge `#wo-count` tanpa tombol refresh khusus daftar WO.

## Pilihan Desain

- **Cache hit sync (`app_gui.html`):** Ekstrak blok `1494-1640` menjadi helper `applyActiveWODetailToUI()` yang dipanggil oleh cabang cache hit **dan** cache miss (tanpa duplikasi).
- **Filter tanpa tanggal (`p3ste_client.py` + `web_server.py`):** Naikkan `timeout=60` pada `/checklist`, turunkan `max_workers=2`, bungkus tiap worker dengan `try/except`, dan batasi `candidate_pages` sesuai `total_from_kai`.
- **Tombol Refresh WO (`app_gui.html:74-79`):** Tambah tombol `🔄 Refresh` di samping `#wo-count` (serasi dengan tombol `🔄 Update` di kartu PNC `128-133`) yang memanggil `refreshWOList()` → `clearWOCacheForAccount()` lalu `await loadWOs(true)` sambil menampilkan status loading/spin tanpa mereset `init()` atau isian form WO yang sedang aktif.

## Task Berurutan

1. **Task 1 — `app_gui.html` (`1311-1312, 1473-1648`)**:
   - Ekstrak sinkronisasi PPKA, Evaluasi, PNC, dan Jam/Tanggal (`1494-1640`) ke helper `applyActiveWODetailToUI()`, panggil juga pada cabang cache hit (`1477-1484`).
   - Di `fetchWOPageFromServer` (`1311-1312`), sertakan `data?.message` di error HTTP `!res.ok`.
   - Verifikasi: extract `<script>` `app_gui.html` → `node --check`.
2. **Task 2 — `p3ste_client.py` (`179-204, 438`) & `web_server.py` (`225-240`)**:
   - `p3ste_client.py`: naikkan `timeout=60` pada `get_daftar_perawatan` (`438`) & `get_daftar_perawatan_pages_parallel` (`192`), `max_workers=2`, bungkus tiap worker/future dengan `try/except`.
   - `web_server.py`: batasi `candidate_pages` hanya jika halaman pertama tidak kosong dan masih ada halaman tersisa menurut `total_from_kai` dan `limit`.
   - Verifikasi: `python -m py_compile p3ste_client.py web_server.py`.
3. **Task 3 — `app_gui.html` (`74-79` & sekitar `1430`)**:
   - Tambah tombol `<button id="btn-refresh-wo" onclick="refreshWOList()" ...>` di samping `#wo-count` pada header kartu Daftar Lembar Perawatan (WO).
   - Tambah fungsi `async function refreshWOList()` yang cek `sessionChosen`, jalankan `clearWOCacheForAccount()`, panggil `await loadWOs(true)`, dengan indikator spin/disable selama proses.
   - Verifikasi: extract `<script>` `app_gui.html` → `node --check`.
4. **Task 4 — Tutup Tahap C (`vault/Changelog_dan_Bugfix.md`, `vault/Dashboard.md`)**: Lengkapi solusi + hasil verifikasi, perbarui dashboard, cek `git status --short` & `git diff --stat`.

## Mitigasi Risiko

- `refreshWOList()` tidak memanggil `init()` dan tidak menimpa form WO yang sedang diedit; `clearWOCacheForAccount()` membersihkan cache daftar & detail sehingga klik WO berikutnya mengambil data terbaru.
