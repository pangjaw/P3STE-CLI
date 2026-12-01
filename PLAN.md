# PLAN.md — Fix Error `BlobToImage` Upload Foto & Kembalikan `initAssetPhotos()`

Status: TAHAP A selesai. **Belum ada kode diubah.** Menunggu konfirmasi user sebelum eksekusi.

## Goal

1. Memulihkan inisialisasi & reset panel foto aset (`initAssetPhotos()`) setiap kali WO dibuka, berpindah WO, atau selesai disimpan.
2. Memastikan `/api/save-checklist` hanya mengirim Base64 gambar valid (JPEG) ke server KAI, dan tidak pernah mengirim string path `/api/photo-file?...` atau `/api/proxy-image?...` yang menyebabkan error ImageMagick `no decode delegate for this image format '' @ error/blob.c/BlobToImage/481`.

## Akar Masalah & Bukti

1. **`initAssetPhotos()` terhapus saat refactor `applyActiveWODetailToUI` (`app_gui.html:1625-1626`)**:
   - Komentar `// 4. Inisialisasi & Render Foto Per Aset...` masih ada di baris `1625`, namun pemanggilan `initAssetPhotos();` hilang (`rg "initAssetPhotos" app_gui.html` hanya menyisakan definisi di `2297`).
   - Akibatnya, saat pindah WO atau setelah `saveChecklist` memanggil `loadActiveWODetail(activeHid, true)` (`3141, 3144`), `assetPhotosState` tidak pernah di-reset (`2298`) dan tidak disinkronkan ulang dengan `activeDetail.image_kegiatan`.
2. **Mutasi `p.source = 'server'` tanpa `rawUrl` + fallback `p.url` relatif (`app_gui.html:3097, 3129-3131`)**:
   - Setelah simpan pertama sukses, `3129-3131` mengubah `p.source = 'server'` pada foto lokal tanpa mengisi `p.rawUrl`.
   - Karena `initAssetPhotos()` tidak dipanggil di `3144`, pada simpan berikutnya (atau setelah pindah WO), ekspresi `image: p.source === 'local' ? p.b64 : (p.rawUrl || p.url)` (`3097`) menghasilkan `p.url` yang berisi path relatif `/api/photo-file?path=...` (dari scan folder `web_server.py:353`) atau `/api/proxy-image?...`.
   - *(Selain itu, log `3099` selalu mencetak `${allFilledPhotos.length} lokal` tanpa mengecek `p.source === 'local'`).*
3. **Tidak ada validasi image/base64 di `/api/save-checklist` (`web_server.py:603-621`)**:
   - `web_server.py:604` hanya menangani `http://`/`https://` dan data URL (`,`). String `/api/photo-file?path=...` langsung lolos ke `formatted_images` dan dikirim sebagai `image` base64 mentah ke `api.kai.id/p3ste/checklist/save`.
   - Server KAI men-decode string path URL tersebut → blob rusak/kosong → PHP Imagick gagal: `no decode delegate for this image format '' @ error/blob.c/BlobToImage/481`.

## Pilihan Desain

- Kembalikan `initAssetPhotos();` di akhir `applyActiveWODetailToUI(hid)` (`app_gui.html:1625`).
- Di `saveChecklist` (`app_gui.html:3091-3102`), prioritaskan `p.b64` bila ada, tolak/lewati URL relatif `/api/...` agar tidak pernah dikirim sebagai `image` ke backend, dan hitung `localCount` sesuai `p.source === 'local'`. Tidak perlu mutasi `p.source = 'server'` di `3129-3131` jika tidak memiliki `rawUrl` karena `loadActiveWODetail(activeHid, true)` akan memuat ulang status foto server.
- Di `web_server.py:600-622`, validasi tiap item foto dengan decode base64 + `PIL.Image.open` (bila Pillow terpasang) dan konversi ke JPEG jika format non-JPEG; jika ada input invalid/kosong/URL relatif tak valid, kembalikan status `400` dengan pesan jelas sebelum memanggil API KAI.

## Task Berurutan

1. **Task 1 — `app_gui.html` (`1625, 3091-3102, 3128-3133`)**:
   - Tambahkan `initAssetPhotos();` di `applyActiveWODetailToUI(hid)` (`1625-1626`).
   - Perbaiki penyusunan `imagesPayload` dan hitungan log `lokal` di `3091-3102`; hindari mutasi `p.source = 'server'` tanpa `rawUrl` (`3128-3133`).
   - Verifikasi: extract `<script>` → `node --check`, dan pastikan `initAssetPhotos` dipanggil di `applyActiveWODetailToUI`.
2. **Task 2 — `web_server.py` (`599-622`)**:
   - Validasi `raw_b64` di `/api/save-checklist` (tolak URL relatif `/api/...` atau string non-base64/non-image dengan error 400 yang jelas; cek `PIL.Image` & normalisasi ke JPEG bila perlu).
   - Verifikasi: `python -m py_compile web_server.py` dan uji unit kecil terhadap helper validasi gambar.
3. **Task 3 — Tutup Tahap C (`vault/Changelog_dan_Bugfix.md`, `vault/Dashboard.md`)**: Lengkapi solusi + verifikasi, perbarui dashboard, lapor `git status --short` & `git diff --stat`.

## Mitigasi Risiko

- Validasi di `web_server.py` memastikan payload rusak tertangkap di lokal sebelum dikirim ke KAI.
- Pemulihan `initAssetPhotos()` menjamin `assetPhotosState` selalu sinkron saat pindah WO maupun setelah simpan.
