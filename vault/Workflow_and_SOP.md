# Standard Operating Procedure (SOP) & Field Workflow

Panduan operasional lapangan pelaksanaan perawatan dan pemeriksaan sarana sintelis menggunakan P3-STE Desktop Web App.

---

## 1. Persiapan Akun & Sesi Kerja

1. **Jalankan Aplikasi**:
   - Klik ganda `Jalankan_P3STE.bat` (atau `python web_server.py`).
   - Browser akan membuka `http://localhost:8765`.
2. **Pilih Akun Aktif**:
   - Di pojok kanan atas, pilih teknisi yang bertugas (contoh: **Dika Armansyah (72347)** atau **Raihan Herpian (75276)**).
   - Akun yang terpilih akan menjadi sesi aktif pembuat lembar perawatan (`created_by`).
   - Jika perlu menambah teknisi baru, gunakan tombol **Kelola Akun** di menu navigasi.

---

## 2. Pengaturan Tim Personil (PNC)

1. Pada panel samping kiri bagian bawah **Tim Personil (PNC)**:
   - Centang seluruh rekan teknisi yang ikut bertugas di lapangan.
   - NIPP teknisi yang login otomatis selalu tercentang.
   - Tekan **Update** jika ada pergantian regu.
   - Pilihan personil ini otomatis berlaku untuk seluruh WO yang diproses pada hari tersebut.

---

## 3. Pemilihan Lembar Kerja (Work Order)

1. Gunakan filter status di panel kiri:
   - **BARU**: Lembar kerja yang belum dikerjakan.
   - **PROCESS**: Lembar kerja yang sedang berjalan atau tersimpan draft.
   - **SELESAI**: Lembar kerja yang sudah disetujui / selesai.
2. Filter tanggal dapat dikosongkan untuk melihat seluruh WO aktif bulan berjalan, atau diisi tanggal spesifik (format: `YYYY-MM-DD`).
3. Klik salah satu kartu WO untuk memuat butir checklist ke tabel utama.

---

## 4. Pengisian Butir Form Checklist

1. **Auto-Fill Normal**:
   - Klik tombol biru **Auto-Fill Normal** di sudut kanan atas.
   - Seluruh butir akan terisi dengan nilai standar acuan (parameter `ryt` terisi `Ya`, `rbt` terisi `Baik`, dan butir ukur angka terisi nilai referensi).
2. **Koreksi Manual**:
   - Bila terdapat pengukuran berbeda di lapangan (misal tegangan catu daya 110V terukur 112V), ubah langsung pada kolom **Hasil (Input)**.
3. **Export / Import Excel**:
   - Anda dapat menekan **Export Excel** untuk mencetak form fisik atau pengisian offline, lalu mengunggahnya kembali dengan **Import Excel**.

---

## 5. Dokumentasi Foto Lapangan (3 Foto per Aset)

Setiap aset wajib memiliki 3 progres dokumentasi:
- `0%`: Sebelum pengerjaan (Kondisi awal perangkat).
- `50%`: Saat proses pembersihan / pengukuran berlangsung.
- `100%`: Setelah pengerjaan selesai (Kondisi bersih & beroperasi normal).

### Cara Unggah Foto:
- **Terapkan Folder Sekaligus**:
  Ketik path folder foto yang berisi berkas `0.jpg`, `50.jpg`, dan `100.jpg`, lalu tekan **Terapkan Folder**.
  Jika seluruh aset berada di folder yang sama, tekan **Samakan ke Semua Aset**.
- **Drag & Drop / File Picker**:
  Tarik berkas foto langsung ke kotak slot aset atau klik **Pilih Foto (0%)**.
  Foto otomatis dikompresi ke 1280px (~150KB) sehingga pengunggahan sangat cepat tanpa risiko timeout jaringan.

---

## 6. Pengesahan PPKA, Evaluasi Kegiatan, & Lokasi GPS

Masuk ke tab **Evaluasi, PPKA & Lokasi GPS**:

1. **Pengesahan PPKA**:
   - **PPKA Organik**: Ketik 5 digit NIPP PPKA dinas (contoh: `64465`), lalu klik **🔍 Konfirmasi**. Sistem akan menampilkan nama dan jabatan PPKA resmi dari server KAI.
   - **Non-Organik**: Pilih radio **Non-Organik**, lalu ketik nama lengkap dan email petugas stasiun.
2. **Evaluasi / Menu Kegiatan**:
   - Hasil Penilaian: Pilih **Baik**, **Tidak Baik**, atau **-**.
   - Komponen Diganti: Masukkan keterangan komponen atau `-`.
   - Identifikasi Masalah: Keterangan temuan atau `-`.
   - Rencana Tindak Lanjut: Keterangan rencana atau `-`.
   *(Seluruh isian otomatis disimpan ke browser localStorage agar tidak hilang jika terjadi refresh).*
3. **Lokasi GPS**:
   - Klik tombol **Deteksi Lokasi GPS** untuk mencatat koordinat lintang-bujur posisi teknisi saat pengerjaan.

---

## 7. Simpan Draft & Kirim Final ke Kares

1. **Simpan Draft (PROCESS)**:
   - Menyimpan seluruh isian dan foto ke server KAI sebagai draft kerja sementara.
   - Anda dapat melanjutkan WO ini kapan saja.
2. **KIRIM FINAL KE KARES**:
   - Digunakan setelah seluruh butir, 3 foto per aset, PPKA, dan jam kerja lengkap.
   - Modal konfirmasi akan merangkum seluruh parameter.
   - Setelah konfirmasi diklik, status WO di sistem KAI berubah menjadi **Process/Selesai**, masuk ke antrean persetujuan Kaur Sintelis dan Kepala Resor (Kares).
