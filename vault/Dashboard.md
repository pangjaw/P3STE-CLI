# Dashboard P3-STE CLI

Terakhir diperbarui: 2026-12-01. Indeks lengkap: `VAULT.md`.

## Status

- GUI lokal: `python web_server.py` → `http://localhost:8765` (`app_gui.html`).
- Gateway: `web_server.py` (`ThreadingHTTPServer`, port 8765).
- Klien KAI: `p3ste_client.py` → `https://api.kai.id/p3ste`.
- Form/Excel: `checklist_form.py`. Menu terminal: `cli.py`.
- Entrypoint serverless: `api/index.py` (kelas `handler`, turunan `P3SteHandler`). Deploy hanya jika user minta.
- Isu terbuka: evaluasi/kegiatan `null` di server KAI — hipotesis lama `tipe_form: 2` **terbantah**
  2026-12-01; sebab = `save_checklist` dipanggil tanpa `evaluation` (probe PPKA `find_employee`,
  `cli.py` foto/auto-fill) sehingga save parsial menimpa evaluasi. Tahap A selesai, menunggu
  konfirmasi eksekusi (`PLAN.md`). WO kosong palsu beres 2026-11-19. Detail di [[Changelog_dan_Bugfix]].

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
