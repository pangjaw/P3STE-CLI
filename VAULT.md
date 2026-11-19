# P3-STE Sintelis Knowledge Vault

Selamat datang di repositori dokumentasi dan pengetahuan teknis sistem **P3-STE Sintelis Desktop Web Application**.

Vault ini dirancang untuk pengembang, teknisi sintelis, dan administrator yang ingin memahami arsitektur sistem, spesifikasi API reverse-engineered, panduan operasional lapangan, serta pemecahan masalah teknis.

---

## 📚 Daftar Dokumen Vault

| Dokumen | Deskripsi | Tautan |
| :--- | :--- | :--- |
| **Dashboard** | Status modul dan isu terbuka. | [vault/Dashboard.md](vault/Dashboard.md) |
| **Changelog & Bugfix** | Log agen. Analisa di tahap rencana, solusi setelah eksekusi. | [vault/Changelog_dan_Bugfix.md](vault/Changelog_dan_Bugfix.md) |
| **Arsitektur Sistem** | GUI, server lokal 8765, klien KAI, form Excel. | [vault/Architecture.md](vault/Architecture.md) |
| **Spesifikasi API KAI** | Endpoint yang dipakai klien: auth, checklist, foto, PPKA. | [vault/API_Specification.md](vault/API_Specification.md) |
| **SOP & Workflow Lapangan** | Cara pakai di lapangan: akun, PNC, isi form, foto, submit. | [vault/Workflow_and_SOP.md](vault/Workflow_and_SOP.md) |
| **Troubleshooting Guide** | Bug lama yang sudah beres: foto besar, cache, PPKA, form. | [vault/Troubleshooting_Guide.md](vault/Troubleshooting_Guide.md) |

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

*Terakhir diperbarui: 19 November 2026 • Resor Sintelis 1.21 BOO*
