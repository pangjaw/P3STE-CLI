# PLAN.md - Cetak Biru Fleksibilitas Upload Foto (Single-Row vs Multi-Asset) P3STE-CLI

Dokumen ini adalah cetak biru teknis dan spesifikasi perbaikan fitur upload foto dokumentasi pada aplikasi P3STE-CLI (`app_gui.html`, `web_server.py`, dan `cli.py`).

---

## 1. Akar Masalah & Bukti Lapangan

### A. Temuan Struktur Data Server KAI
Berdasarkan hasil audit langsung terhadap data historis WO berstatus `done` pada endpoint `/checklist/detail/{hid}`:
1. **Pola Multi-Asset Murni (Per-Funcloc):**
   - Contoh: WO `#928664` (*PERAWATAN WESEL ELEKTRIK 2 MINGGUAN*), `#936790` (*PERAWATAN AXLE COUNTER*).
   - Memiliki $N$ funcloc dan di database tersimpan $N \times 3$ foto dokumentasi dengan atribut `funcloc` terisi kode aset masing-masing (misal `WSL11097`, `WSL11098`).
2. **Pola Global / 1 Baris Saja (Single-Row):**
   - Contoh: WO `#939945` (*PERAWATAN CATU DAYA 1 BULANAN* - 3 Funcloc `CDA10137`, `CDA10247`, `CDA10333`), WO `#939949` (*PERAWATAN TELEKOMUNIKASI LUAR STASIUN* - 3 Funcloc `TWR10052`, `TLK10773`, `TLK10939`).
   - Meskipun di WO tercatat banyak funcloc (karena satu instalasi/ruangan mencakup beberapa modul), di server KAI **hanya tersimpan 3 foto total (1 baris: 0%, 50%, 100%)** dengan nilai `"funcloc": null`.
3. **Pola Pemeriksaan (Single Progress):**
   - Contoh: WO `#936817` (*PEMERIKSAAN AXLE COUNTER*), `#935522` (*PEMERIKSAAN PERAGA SINYAL*).
   - Nilai `progress` bernilai `1` (atau `0, 1, 2`), bukan tahapan persentase `0, 50, 100`.

### B. Titik Masalah pada Kode Saat Ini
1. **`app_gui.html` (Baris 2136–2201 & 2299–2312):**
   - `renderAssetPhotoGrid()` selalu merender kartu terpisah untuk setiap elemen dalam `getActiveAssetList()`. Jika ada 3 funcloc pada WO Catu Daya, GUI memaksa membuat 3 kartu (9 slot foto) dan menampilkan status peringatan keliru `"3/9 Foto Terisi"`.
   - `initAssetPhotos()` (Baris 2141–2155): Jika server mengembalikan `s.funcloc === null`, kode memaksa fallback ke `assetList[0]?.id`, sehingga kartu aset ke-2 dan ke-3 terlihat kosong/bolong.
2. **`app_gui.html` (Baris 2871–2876 - `executeSavePayload`):**
   - Hanya mengambil `Object.values(assetPhotosState)` apa adanya tanpa opsi mode global yang mengirim `funcloc: null`.
3. **`cli.py` (Baris 570–630):**
   - Selalu melakukan iterasi `for u in unique_fl:`, tidak ada opsi "Upload 1 set foto global untuk seluruh WO".

---

## 2. Rincian Rencana & Task Breakdown

Perbaikan dipecah menjadi 4 task modular:

### Task 1: Auto-Detection & State Management Mode Foto di GUI
- **Target File:** `app_gui.html` (sekitar baris 2108–2160)
- **Logika:**
  - Tambahkan variabel state: `let photoUploadMode = 'auto'; // 'per_asset' | 'global'`
  - Buat fungsi pendeteksi:
    ```javascript
    function detectDefaultPhotoMode(title, assetCount, serverImgs) {
      if (serverImgs && serverImgs.length > 0) {
        const hasNullFl = serverImgs.some(img => !img.funcloc);
        if (hasNullFl || serverImgs.length <= 3) return 'global';
      }
      const t = (title || '').toUpperCase();
      const globalKeywords = ['CATU DAYA', 'TELEKOMUNIKASI', 'SERAT OPTIK', 'RUANG RELAY', 'CATUDAYA'];
      if (globalKeywords.some(k => t.includes(k))) return 'global';
      return assetCount > 1 ? 'per_asset' : 'global';
    }
    ```

### Task 2: UI Switcher Mode Foto & Render Kartu Global vs Per-Aset
- **Target File:** `app_gui.html` (sekitar baris 310–335 dan baris 2160–2298)
- **Spesifikasi Tampilan:**
  - Tambahkan control bar di atas container foto:
    - Pill Toggle: `[🔘 1 Baris Foto Global (Seluruh WO)]` dan `[👥 Foto Per-Aset (N x 3 Foto)]`.
    - Tombol bantuan: `[📋 Terapkan Foto Baris 1 ke Semua Aset]` (saat mode per-aset aktif).
  - Modifikasi `renderAssetPhotoGrid()`:
    - Jika `photoUploadMode === 'global'`: Render hanya **1 baris foto (1 kartu saja)** berlabel `DOKUMENTASI GLOBAL WO` (0%, 50%, 100%).
    - Jika `photoUploadMode === 'per_asset'`: Render $N$ kartu sesuai daftar funcloc.
  - Perbaiki penghitungan statistik `photo-global-stats` agar jika mode global, total slot dihitung 3 foto, bukan $N \times 3$.

### Task 3: Normalisasi Sinkronisasi Foto Server & Payload Simpan
- **Target File:** `app_gui.html` (sekitar baris 2140–2156 & baris 2871–2876)
- **Spesifikasi:**
  - Di `initAssetPhotos()`: Jika foto server memiliki `funcloc === null` atau mode adalah `'global'`, simpan dengan key global: `GLOBAL_${sProg}`.
  - Di `executeSavePayload()`:
    - Jika mode `'global'`: mapping foto menghasilkan `{ funcloc: null, progress: p.progress, image: ... }`.
    - Jika mode `'per_asset'`: mapping foto menyertakan `funcloc: p.funcloc`.

### Task 4: Penyesuaian CLI Menu Upload Foto
- **Target File:** `cli.py` (sekitar baris 584–630)
- **Spesifikasi:**
  - Tambahkan opsi di menu CLI:
    `[3] Upload 1 Baris Foto Global (Representasi Seluruh WO, funcloc=null)`.
  - Jika dipilih, kirim hanya 1 set foto (0%, 50%, 100%) dengan `"funcloc": None`.

---

## 3. Mitigasi Risiko & Cara Pengujian

### Mitigasi Risiko:
1. **Regresi WO Perawatan Wesel:** Jangan sampai perubahan ini merusak WO yang memang wajib per-aset (seperti Wesel Elektrik dengan 4 aset terpisah). Default auto-detection harus tetap memilih `per_asset` untuk wesel/sinyal.
2. **Kesesuaian Validasi Server KAI:** Endpoint `/checklist/save` menerima baik `funcloc: null` (seperti yang ada di WO Catu Daya `#939945`) maupun `funcloc: "WSL..."`. Pastikan tidak mengirim string `"null"` (harus tipe data `null` JSON).

### Cara Verifikasi:
1. Jalankan web server: `python web_server.py`.
2. Buka WO `#939945` (Catu Daya) di browser `http://localhost:5000`:
   - Pastikan otomatis terpilih mode **1 Baris Foto Global** (hanya 3 slot).
   - Status menampilkan `3 / 3 Foto Terisi` bukan `3 / 9`.
3. Buka WO `#928664` (Wesel Elektrik):
   - Pastikan otomatis terpilih mode **Per-Aset** (4 kartu, 12 slot).
4. Coba toggle manual antara mode Global dan Per-Aset.
5. Uji simpan Draft / Save Payload dan periksa JSON di konsol jaringan browser.
