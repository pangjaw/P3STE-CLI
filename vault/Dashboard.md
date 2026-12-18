# Dashboard P3-STE CLI

Terakhir diperbarui: 2026-12-17. Indeks lengkap: `VAULT.md`.

## Status

- GUI lokal: `python web_server.py` → `http://localhost:8765` (`app_gui.html`).
- Gateway: `web_server.py` (`ThreadingHTTPServer`, port 8765).
- Klien KAI: `p3ste_client.py` → `https://api.kai.id/p3ste`.
- Form/Excel: `checklist_form.py`. Menu terminal: `cli.py`.
- Entrypoint serverless: `api/index.py` (kelas `handler`, turunan `P3SteHandler`). Deploy hanya jika user minta.
- Patch web 2026-12-17: Konfirmasi PPKA Organik memakai `POST /otp/verify`; status **OTP Valid** hanya dari profil yang cocok dengan NIPP dan WO aktif. Uji offline lulus; NIPP `64789` pada WO `976965` belum diuji live. Detail di [[Changelog_dan_Bugfix]].
- Patch web 2026-12-11: foto Pemeriksaan tipe form 2 dikirim dengan `progress` `0/1/2`. Uji offline lulus; tampilan Approval QC dan kirim ulang foto WO `958536` belum diuji di KAI. Detail di [[Changelog_dan_Bugfix]].
- Selesai 2026-12-04: `activity` + tombol Submit, foto per-aset tidak lagi terkirim `funcloc: null`, mode foto tersimpan per WO, badge/banner + filter REJECTED. Detail di [[Changelog_dan_Bugfix]].
- Selesai 2026-12-10: penerapan folder foto memperbarui preview dan data siap unggah untuk path sama atau berbeda. Folder parsial mempertahankan slot yang tidak ditemukan. Detail di [[Changelog_dan_Bugfix]].
- Catatan data: WO 910695 masih menyimpan 3 foto `funcloc: null` di KAI; perbaikan datanya (kirim ulang dengan `funcloc: TRA11353`) menunggu izin user.

## Modul

| Berkas | Peran |
| :--- | :--- |
| `app_gui.html` | SPA vanilla + Tailwind CDN. Satu `<script>`. `init()` memuat akun, WO, PNC. |
| `web_server.py` | API lokal: akun, WO, detail, jadwal, proxy foto, PPKA. |
| `p3ste_client.py` | Login, token, checklist, users. |
| `checklist_form.py` | Flatten checklist, ekspor/impor XLSX. |
| `cli.py` | Alur yang sama lewat terminal. |
| `accounts.json` / `session.json` | Kredensial dan token. Jangan diubah agen kecuali user minta. |

## Vault

- [[Changelog_dan_Bugfix]] — log bug/update
- [[Architecture]] — alur komponen
- [[API_Specification]] — endpoint KAI
- [[Workflow_and_SOP]] — cara pakai di lapangan
- [[Troubleshooting_Guide]] — bug lama yang sudah beres
