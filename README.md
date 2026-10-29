# P3STE-CLI 🚀

CLI Tool untuk Otomasi Lembar Perawatan dan Batch Upload Foto (0%, 50%, 100%) Aset Sintelis / Telekomunikasi pada Sistem **P3-STE (PT Kereta Api Indonesia)** langsung dari PC / Terminal.

---

## 📌 Latar Belakang

Pada aplikasi mobile P3-STE lapangan, petugas sering kali harus:
1. Membuka galeri HP berulang kali untuk tiap aset yang tidak memiliki filter tanggal praktis.
2. Mengunggah 3 foto tahapan (0% Sebelum, 50% Proses, 100% Selesai) secara manual satu per satu untuk puluhan aset.

**P3STE-CLI** dibuat untuk mengatasi kendala tersebut dengan memanfaatkan komunikasi API langsung ke server internal KAI (`https://api.kai.id/p3ste`) via koneksi intranet / Tailscale di PC.

---

## ✨ Fitur Utama

- 🔑 **Otentikasi & Penyimpanan Sesi Aman**:
  - Login menggunakan NIPP dan Password akun P3-STE KAI.
  - Token sesi disimpan secara lokal (`session.json`) dan tidak perlu login berulang kali.
- 📋 **Monitoring Tugas & Lembar Perawatan**:
  - Menampilkan daftar Work Order (WO) / Lembar Perawatan aktif dan terarsip beserta statusnya.
  - Menampilkan rincian butir pemeriksaan dan daftar aset (`funcloc` & deskripsi).
- 📸 **Batch Auto-Matching 3 Foto Sekaligus**:
  - Membaca direktori foto hasil dokumentasi lapangan (misal output OCR / timemark).
  - Otomatis mencocokkan kode funcloc / nama aset dengan 3 foto tahapannya:
    - **0%** : Foto sebelum perawatan / awal.
    - **50%** : Foto proses pelaksanaan.
    - **100%**: Foto hasil akhir perawatan.
  - Memberikan ringkasan tabel pratinjau sebelum eksekusi unggah massal.
- 🩺 **Diagnostik Jalur Jaringan KAI**:
  - Memverifikasi konektivitas IP/DNS dan handshake API gateway Kong.

---

## 🛠️ Persyaratan Sistem

- Python 3.8 atau versi lebih baru.
- Koneksi ke jaringan internal KAI (via Tailscale / VPN KAI aktif di PC).
- Library pendukung:
  ```bash
  pip install -r requirements.txt
  ```

---

## 🚀 Cara Penggunaan

1. **Jalankan Aplikasi:**
   - Melalui File Explorer: Klik ganda file `Jalankan_P3STE_CLI.bat`
   - Melalui Command Prompt / Terminal:
     ```bash
     python cli.py
     ```

2. **Alur Kerja:**
   - **Menu [1]**: Masukkan NIPP dan Password untuk otentikasi.
   - **Menu [2]**: Cek daftar Lembar Perawatan untuk mendapatkan `checklist_header_id`.
   - **Menu [3]**: Lihat butir checklist dan kode aset yang ada di dalam lembar perawatan tersebut.
   - **Menu [4]**: Masukkan folder foto dan `checklist_header_id`, lalu konfirmasi unggah batch 3 foto per aset.

---

## 📁 Struktur Direktori

```text
P3STE-CLI/
├── cli.py                   # Antarmuka CLI Interaktif
├── p3ste_client.py          # HTTP Client & Handler API P3-STE
├── Jalankan_P3STE_CLI.bat   # Script 1-klik Windows
├── requirements.txt         # Dependensi Python
├── .gitignore               # Pengecualian file sensitif / sesi lokal
└── README.md                # Dokumentasi proyek
```

---

## 🔒 Catatan Keamanan

- File `session.json` menyimpan bearer token sesi pribadi Anda dan telah dimasukkan ke dalam `.gitignore` agar tidak pernah terunggah ke repositori publik.
- Selalu pastikan kredensial NIPP Anda terjaga kerahasiaannya.

---

**Dikembangkan untuk efisiensi operasional tim Sintelis / PNC Daop 1 Jakarta.**
