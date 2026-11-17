# PROGRESS.md - Papan Kontrol Implementasi Fleksibilitas Foto

Status pengerjaan fitur fleksibilitas upload foto (Mode 1 Baris Global vs Mode Per-Aset) pada P3STE-CLI.

---

## Daftar Tugas

- [x] **Task 1: Auto-Detection & State Management Mode Foto di GUI**
  - Definisikan state `photoUploadMode` ('global' | 'per_asset')
  - Implementasikan logika `detectDefaultPhotoMode(title, assetCount, serverImgs)`
  - Hubungkan dengan pemuatan WO detail di `initAssetPhotos()`

- [x] **Task 2: UI Switcher Mode Foto & Render Kartu Global vs Per-Aset**
  - Buat komponen pill toggle (Mode 1 Baris Global vs Mode Per-Aset) pada UI Tab 2 `app_gui.html`
  - Update `renderAssetPhotoGrid()` agar mendukung rendering 1 kartu tunggal untuk mode global
  - Sesuaikan formula statistik `photo-global-stats` (3 slot pada mode global vs N*3 pada mode per-aset)
  - Tambahkan tombol replikasi `[📋 Samakan ke Semua Aset]` pada kartu per-aset

- [x] **Task 3: Normalisasi Pemuatan Foto Server & Payload Simpan**
  - Tangani foto server dengan `funcloc: null` agar tidak error/terpental ke Aset 1
  - Modifikasi `executeSavePayload` agar mengirim `funcloc: null` saat mode global aktif

- [x] **Task 4: Opsi Upload 1 Baris Foto Global di CLI**
  - Tambahkan pilihan metode upload foto global di menu `cli.py` (menu 4 opsi 3)
  - Bangun payload `images_payload` dengan `funcloc: None` untuk representasi seluruh WO

---

## Log Riwayat Sesi
- **2026-11-17 10:29:** Penyusunan dokumen perencanaan teknis `PLAN.md` dan papan kontrol `PROGRESS.md`.
- **2026-11-17 10:54:** Selesai implementasi Task 1, Task 2, Task 3 di `app_gui.html` dan Task 4 di `cli.py`. Verifikasi regresi unit test lulus.
