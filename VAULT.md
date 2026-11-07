# P3-STE Sintelis Knowledge Vault

Selamat datang di repositori dokumentasi dan pengetahuan teknis sistem **P3-STE Sintelis Desktop Web Application**.

Vault ini dirancang untuk pengembang, teknisi sintelis, dan administrator yang ingin memahami arsitektur sistem, spesifikasi API reverse-engineered, panduan operasional lapangan, serta pemecahan masalah teknis.

---

## 📚 Daftar Dokumen Vault

| Dokumen | Deskripsi | Tautan |
| :--- | :--- | :--- |
| **Arsitektur Sistem** | Gambaran umum arsitektur desktop web app, komponen utama, diagram alur data, dan mekanisme proxy lokal. | [vault/Architecture.md](file:///d:/Dika/Project/P3STE-CLI/vault/Architecture.md) |
| **Spesifikasi API KAI** | Dokumentasi lengkap endpoint reverse-engineered REST API KAI P3-STE: autentikasi, checklist, foto, PPKA, dan validasi skema. | [vault/API_Specification.md](file:///d:/Dika/Project/P3STE-CLI/vault/API_Specification.md) |
| **SOP & Workflow Lapangan** | Panduan operasional langkah demi langkah penggunaan aplikasi di lapangan: multi-akun, PNC, auto-fill, foto, konfirmasi PPKA, dan submit final. | [vault/Workflow_and_SOP.md](file:///d:/Dika/Project/P3STE-CLI/vault/Workflow_and_SOP.md) |
| **Troubleshooting Guide** | Catatan solusi mendalam untuk kendala teknis: socket reset foto resolusi tinggi, anti-cache proxy, skema PPKA, dan persistensi form. | [vault/Troubleshooting_Guide.md](file:///d:/Dika/Project/P3STE-CLI/vault/Troubleshooting_Guide.md) |

---

## 🚀 Ringkasan Modul Utama

1. **`p3ste_client.py`**:
   - SDK Python murni untuk interaksi dengan API KAI.
   - Mengelola sesi token JWT, refresh autentikasi, pencarian PPKA, dan payload submit.
2. **`web_server.py`**:
   - HTTP Server lokal berbasis `http.server` tanpa dependensi eksternal yang rumit.
   - Berfungsi sebagai reverse proxy CORS, image proxy stream, dan API gateway desktop.
3. **`app_gui.html`**:
   - Single-Page Application (SPA) modern yang dibangun dengan Tailwind CSS.
   - Dilengkapi fitur Drag & Drop foto, kompresi gambar berbasis Canvas di sisi klien, manajemen multi-akun personil, validasi NIPP PPKA, dan auto-save draft ke `localStorage`.

---

*Terakhir diperbarui: 7 November 2026 • Resor Sintelis 1.1 BOO*
