# PLAN.md — Hilangkan duplikasi file export checklist di folder repo

Status: TAHAP A selesai. **Belum ada kode diubah.** Menunggu konfirmasi user sebelum eksekusi.

## Goal

1. Saat user mengunduh/export checklist dari GUI (`GET /api/export-excel`), file `.xlsx` hanya dikirim ke browser (folder Downloads user) tanpa menulis atau menyisakan file `WO_<hid>_form_checklist.xlsx` di folder repo.
2. Fungsi CLI (`cli.py:495-504`) tetap bisa menyimpan file lokal bila dipanggil langsung dari menu CLI.

## Akar Masalah & Bukti

1. Di `app_gui.html:1719-1730`, tombol download memicu `GET /api/export-excel?hid=${activeHid}&title=...` melalui `window.location.href`.
2. Di `web_server.py:279-298`, handler `/api/export-excel`:
   - Baris `288`: `out_path = Path(f"WO_{hid}_form_checklist.xlsx").resolve()` mengarah ke working directory server (root repo).
   - Baris `289`: `checklist_form.export_to_excel(hid, title, flat, str(out_path))` memanggil `wb.save(output_path)` (`checklist_form.py:267`) sehingga menulis file fisik ke root repo.
   - Baris `296`: `self.wfile.write(out_path.read_bytes())` membaca kembali file tersebut untuk dikirim sebagai HTTP attachment, **tanpa pernah menghapus `out_path`**.
3. Akibatnya, setiap kali export dari GUI, terbentuk salinan permanen `WO_<hid>_form_checklist.xlsx` di root repo (saat ini sudah menumpuk 36 file `WO_*_form_checklist.xlsx`, meski diabaikan `.gitignore:48`).

## Pilihan Desain (Default Aman)

- Gunakan `io.BytesIO()` di memori pada `web_server.py:/api/export-excel` dan teruskan langsung ke `checklist_form.export_to_excel(hid, title, flat, buf)`. `openpyxl` `Workbook.save()` mendukung stream biner in-memory, sehingga `checklist_form.py` dan `cli.py` tidak perlu diubah sama sekali, tanpa file sementara di disk.
- Pembersihan 36 file `WO_*_form_checklist.xlsx` yang sudah terlanjur ada di root repo **tidak** otomatis dimasukkan ke eksekusi wajib untuk menghindari kehilangan data bila masih ada yang dibutuhkan; akan ditanyakan ke user saat konfirmasi.
- Catatan di luar cakupan (tidak diubah): `/api/import-excel` (`web_server.py:645-651`) juga sempat menulis `_temp_<filename>` ke root repo sebelum `os.remove` (berisiko tertinggal jika exception terjadi sebelum baris `649`).

## Task Berurutan

1. **Task 1 — `web_server.py:1-10` dan `279-298`**: Tambah `import io`, lalu ubah handler `/api/export-excel` agar memakai `buf = io.BytesIO()` sebagai target `checklist_form.export_to_excel(hid, title, flat, buf)` dan mengirim `buf.getvalue()` ke `self.wfile.write(...)` tanpa menulis ke disk.
   - Verifikasi: `python -m py_compile web_server.py` serta uji unit in-memory `checklist_form.export_to_excel` dengan `io.BytesIO()` menghasilkan bytes valid ZIP/XLSX (`PK`) tanpa membuat file baru di folder repo.
2. **Task 2 — Tutup Tahap C (`vault/Changelog_dan_Bugfix.md`, `vault/Dashboard.md`)**: Lengkapi entri di `vault/Changelog_dan_Bugfix.md` dengan solusi & hasil verifikasi, perbarui `vault/Dashboard.md`, lalu lapor `git status --short` dan `git diff --stat`.
   - Verifikasi: Cek isi entri dan status git.

## Mitigasi Risiko

- Pastikan header `Content-Length` (opsional/aman) dan `Content-Disposition` tetap identik agar perilaku download di browser tidak berubah.
- Verifikasi langsung dengan memanggil `checklist_form.export_to_excel(..., io.BytesIO())` setelah edit untuk memastikan versi `openpyxl` terpasang menerima stream `BytesIO` tanpa error.
