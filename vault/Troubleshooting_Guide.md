# P3-STE Technical Troubleshooting Guide

Panduan pemecahan masalah teknis, riwayat bug yang telah diselesaikan, dan solusi arsitektur aplikasi P3-STE.

---

## 1. Masalah Pengunggahan Foto Kamera (WinError 10053 / Socket Reset)

### Gejala:
- Saat menekan simpan dengan banyak foto resolusi tinggi dari kamera HP (ukuran 10MB–20MB per foto), koneksi terputus dengan galat `ConnectionResetError: [WinError 10053] An established connection was aborted by the software in your host machine`.

### Akar Masalah:
- Payload Base64 dari 15 foto berukuran asli mencapai lebih dari 250 Megabytes. Socket HTTP lokal Windows dan reverse proxy memutus request karena melebihi batas buffer.

### Solusi Arsitektur:
1. **HTML5 Canvas Compression**:
   Pada `app_gui.html` fungsi `processSinglePhotoFile`, setiap foto yang dipilih langsung dikompresi di sisi klien menjadi resolusi maksimal `1280x1280px` dengan kualitas JPEG `82%`.
2. **Pillow Optimization pada Server**:
   Pada `web_server.py` dan `p3ste_client.py`, pembacaan file lokal dikompresi menggunakan `PIL.Image.Resampling.LANCZOS`.
3. **Hasil**: Ukuran payload per foto turun drastis dari 15MB menjadi ~150KB (penurunan 99%), pengiriman 15 foto memakan waktu kurang dari 3 detik secara stabil.

---

## 2. Foto Berubah Menjadi Kotak Hijau Setelah Disimpan

### Gejala:
- Foto yang baru diganti tampak kembali ke gambar placeholder hijau atau status slot berubah kosong setelah halaman dimuat ulang.

### Akar Masalah:
- Header HTTP proxy image mengirimkan cache browser (`Cache-Control: public, max-age=3600`), sehingga browser menampilkan gambar cache lama alih-alih mengambil gambar baru dari server KAI.
- Script frontend sempat mengalami SyntaxError duplikasi pada `saveChecklist`, menyebabkan fungsi `initAssetPhotos()` berhenti sebelum membaca data foto dari server.

### Solusi:
1. Penambahan parameter anti-cache unik timestamp `_t=${Date.now()}` pada URL proxy gambar.
2. Penambahan header HTTP tanpa-cache:
   ```http
   Cache-Control: no-cache, no-store, must-revalidate
   Pragma: no-cache
   Expires: 0
   ```
3. Pembersihan blok duplikasi kode dan validasi sintaks menggunakan Node.js.

---

## 3. Galat HTTP 422: `officer.type in validation fails`

### Gejala:
- Pengiriman checklist ditolak oleh server KAI dengan respon `HTTP 422 Unprocessable Entity` atau pesan `officer.type fails validation`.

### Akar Masalah:
- Schema backend KAI menetapkan enum ketat untuk tipe petugas PPKA: `"organic"` dan `"non organic"` (dengan spasi). Variasi seperti `"non_organic"` atau `"nonorganic"` dianggap tidak valid.

### Solusi:
- Mengubah normalisasi payload di `p3ste_client.py` dan `app_gui.html`:
  ```python
  if "non" in str(ppka.get("type", "")).lower():
      officer_type = "non organic"
  else:
      officer_type = "organic"
  ```

---

## 4. Form PPKA dan Kegiatan Hilang / Kosong Setelah Simpan

### Gejala:
- Setelah mengisi form evaluasi/kegiatan dan PPKA lalu menekan simpan, form kembali kosong saat checklist dimuat ulang.

### Akar Masalah:
- Pada mode draft (`/checklist/save`), server KAI hanya menyimpan `result` dan `change_component` sebagai null di beberapa endpoint pembacaan sampai WO dikirimkan final (`/checklist/done`).

### Solusi:
1. **Pemisahan Tab PPKA Organik vs Non-Organik**:
   - Organik: Menampilkan input NIPP 5-digit dengan tombol **🔍 Konfirmasi** yang memanggil endpoint pencarian pegawai KAI (`/pkptb/users/all`).
   - Non-Organik: Menampilkan input nama lengkap dan email tanpa perlu pencarian NIPP.
2. **Auto-Persist LocalStorage**:
   Setiap karakter yang diketik pada form PPKA dan Kegiatan langsung disimpan ke `localStorage` browser (`p3ste_ppka_<hid>` dan `p3ste_kegiatan_<hid>`).
3. Saat WO dibuka kembali, data dipulihkan seketika dari `localStorage` jika server KAI belum mengembalikan data draft.

---

## 5. Galat `ReferenceError: availablePncUsers is not defined`

### Gejala:
- Muncul teks merah `Error: availablePncUsers is not defined` pada tabel lembar kerja.

### Akar Masalah:
- Referensi variabel lama pada sinkronisasi personil yang belum dimigrasi ke fungsi baru `getStoredPNCList()`.

### Solusi:
- Migrasi seluruh logika PNC ke `getStoredPNCList()`, `saveSelectedPNC()`, dan `renderPNCWidget()`.
- Penambahan header `no-cache` saat menyajikan `app_gui.html` agar browser pengguna selalu mendapatkan kode JavaScript termutakhir.
