# System Architecture & Component Design
**P3-STE Desktop Web App & CLI Tool**  
*Sistem Otomasi dan Manajemen Lembar Perawatan Sinyal, Telekomunikasi, dan Listrik (P3-STE) PT Kereta Api Indonesia (Persero)*

---

## 1. Arsitektur Umum Sistem

Sistem P3-STE dirancang dengan arsitektur modular yang menggabungkan antarmuka grafis desktop modern berbasis peramban (Single Page Application) dengan backend *headless* Python ringan dan *reverse-engineered* client ke server resmi KAI (`https://api.kai.id/p3ste`).

```mermaid
graph TD
    User["Teknisi Sintelis / PNC"] -->|HTTP / GUI| WebBrowser["Desktop Web App (app_gui.html)"]
    WebBrowser -->|Port 8765| PyServer["Python Server (web_server.py)"]
    PyServer --> Client["Core API Client (p3ste_client.py)"]
    PyServer --> FormEngine["Form & Excel Engine (checklist_form.py)"]
    PyServer --> AccountsDB["Multi-Account Store (accounts.json)"]
    PyServer --> ScheduleDB["Daily Tracker (daily_schedule.json)"]
    Client -->|HTTPS Bearer Token| KaiApi["Server KAI P3-STE (api.kai.id)"]
    KaiApi --> MobileApp["Aplikasi Mobile P3-STE (Android/Flutter)"]
```

---

## 2. Rincian Modul Utama

### 2.1 Backend HTTP Server (`web_server.py`)
- Berjalan di localhost port `8765` menggunakan `ThreadingHTTPServer`.
- Berfungsi sebagai API gateway lokal dan jembatan CORS antara peramban dengan server `api.kai.id`.
- Fitur kunci:
  - **Account Switching & Management**: Manajemen akun multi-teknisi dengan verifikasi kredensial langsung ke server KAI sebelum disimpan.
  - **Authorized Photo Proxying**: Membuka foto cloud KAI (`/api/proxy-image`) dengan *auto-recovery token* dan header anti-cache (`no-cache, no-store`).
  - **Payload Normalizer**: Mengonversi gambar URL cloud menjadi Base64 saat simpan dan memastikan integritas data *officer*.
  - **Verifikasi PPKA Organik**: `POST /api/ppka/confirm` meneruskan HID dan NIPP ke `POST /otp/verify` tanpa menyimpan WO.

### 2.2 Core API Client (`p3ste_client.py`)
- Mengenkapsulasi protokol komunikasi REST HTTP ke `https://api.kai.id/p3ste`.
- Mengimplementasikan `request_with_retry` dengan deteksi 401 dan auto-login transparan.
- Mengelola sesi (`session.json`) dan token otorisasi Bearer.
- Endpoint terintegrasi:
  - Otentikasi: `/auth/login`
  - Daftar Work Order: `/checklist` (dengan filter status & tipe)
  - Detail Butir Checklist: `/checklist/content`
  - Metadata Detail WO: `/checklist/detail/{id}`
  - Simpan Draft & Update: `/checklist/save`
  - Finalisasi Selesai: `/checklist/done`
  - Verifikasi PPKA Organik: `/otp/verify`
  - Pencarian Personil & PPKA: `/pkptb/users/all`, `/pkptb/users`, `/users`

### 2.3 Desktop Web GUI (`app_gui.html`)
- Dibangun dengan arsitektur murni *vanilla JavaScript* dan *Tailwind CSS* untuk keandalan maksimal tanpa ketergantungan node_modules.
- Fitur-fitur unggulan:
  - **Multi-Account Switcher & Modal**: Menu *dropdown* di header kanan atas untuk beralih antara akun teknisi dalam hitungan detik.
  - **PNC Team Selector**: Pemilihan rekan teknisi yang bertugas dengan persistensi riwayat otomatis.
  - **Auto-Fill Normal**: Satu tombol untuk mengisi seluruh form checklist bernilai standar (Ya / Baik / Nilai Acuan).
  - **Dokumentasi Foto Per Aset**: 
    - 3 slot foto per baris aset (0% Sebelum, 50% Proses, 100% Selesai).
    - Fitur **Drag & Drop** langsung ke slot foto manapun.
    - Input folder otomatis per aset atau disamakan ke seluruh aset.
    - **Client-Side Canvas Compression**: Otomatis mengecilkan foto kamera smartphone 5MB+ menjadi ~150KB JPEG (1280px) secara instan.
  - **Pengesahan PPKA**:
    - **PPKA Organik**: tombol **Konfirmasi** mengisi nama dan jabatan dari hasil verifikasi untuk NIPP dan WO aktif. Draft tidak memulihkan indikator **OTP Valid**.
    - Pilihan **PPKA Non-Organik** (nama bebas, email otomatis `-`).
  - **Evaluasi / Kegiatan Form**: Lengkap dengan 4 field (Hasil Penilaian, Penggantian Komponen, Identifikasi Masalah, Rencana Tindak Lanjut).

### 2.4 Form & Excel Processing Engine (`checklist_form.py`)
- Mengonversi struktur hirarki butir checklist server KAI menjadi daftar *flattened* yang mudah dibaca teknisi.
- Ekspor lembar checklist ke berkas spreadsheet XLSX berformat rapi untuk pencatatan lapangan luring.
- Impor data kembali dari XLSX dengan pencocokan akurat berbasis `item_id` dan `funcloc`.

---

## 3. Keamanan & Persistensi Data

| Komponen | Mekanisme |
| :--- | :--- |
| **Kredensial Akun** | Disimpan di `accounts.json` lokal; diverifikasi sebelum pergantian akun. |
| **Sesi Token KAI** | Token disimpan di `session.json` dan otomatis di-refresh saat kedaluwarsa. |
| **Form Cache & Resilience** | Seluruh data form kegiatan dan PPKA didukung *localStorage* per WO (`p3ste_kegiatan_{hid}`, `p3ste_ppka_{hid}`) sehingga formulir tidak akan pernah hilang/kosong secara tiba-tiba. |
| **Proteksi Payload Gambar** | Gambar otomatis dikompresi sebelum transmisi untuk mencegah *socket timeout* atau *payload size rejection*. |
