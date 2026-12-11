# PLAN.md — Foto Pemeriksaan terlihat di web, kosong di Approval QC

Status: Tahap C selesai. Patch web dan verifikasi offline lulus. Tampilan Approval QC dan data WO lama belum diuji ulang di KAI.

## Goal

Pastikan foto WO Pemeriksaan yang dikirim dari web muncul di slot aset yang tepat pada Approval QC, termasuk setelah pengiriman ulang WO rejected. Pertahankan alur Perawatan dan foto lama sampai kontrak Pemeriksaan terverifikasi.

## Akar Masalah & Bukti

- WO `3964/KP.401/XI/D.1/OSV/2026` (`958536`, `tipe_kegiatan=1`, `tipe_form=2`): web teknisi menampilkan 2 dari 6 slot, dua foto **Cloud Server**, 0 lokal. Capture QC menampilkan tiga slot kosong per aset `SIN11735` dan `SIN11736`.
- GET read-only `/api/wo-detail` (`web_server.py:289–304`, `p3ste_client.py:445–462`) mengembalikan `image_kegiatan`: `(SIN11735,50)` dan `(SIN11736,50)`, `image_pemeriksaan: null`, `images: []`. GET `/api/proxy-image` untuk keduanya memberi HTTP 200 dan JPEG dengan akun teknisi. Jadi dua foto tersimpan dan `funcloc` benar untuk WO ini; belum ada bukti akses gambar akun QC.
- WEB: `app_gui.html:2368–2397,2452–2456` membaca `image_kegiatan` dan menyediakan slot `0/50/100` plus progres tambahan dari server. `app_gui.html:3191–3226` mengirim progres apa adanya. `web_server.py:633–680` meneruskan progres sebagai integer. `p3ste_client.py:628–666` menulis `image_kegiatan` untuk kedua tipe dan memilih `save` atau `done`; tidak ada pemetaan foto Pemeriksaan atau jalur khusus rejected. `app_gui.html:1489–1496` menangani banner rejected.
- Task 1: Pemeriksaan resmi `957779` (`TRA50143`) dan `957781` (`TRA50422`), keduanya `tipe_form=2`, menyimpan `0/1/2` per aset di `image_kegiatan`; `image_pemeriksaan: null`. `957799` punya slot `1`. Perawatan `959579` memakai `0/50/100`. Tipe form 1 hanya punya bukti parsial (`0`/`1`); batasi patch pemetaan ke tipe form 2. Format `50` di WO `958536` tidak sesuai kontrak pembanding; tampilan QC sesudah koreksi belum diverifikasi.
- `958535` punya pola serupa: dua foto per aset di progres 50. `958537` punya satu foto progres 50 dengan `funcloc: null`; itu kasus terpisah, bisa valid jika form/approval memang global. Belum ada bukti penolakan menghapus foto. Status rejected terlihat di tangkapan layar; endpoint detail teknisi tidak menyediakan status tersebut untuk kasus ini.
- Risiko tambahan untuk kirim ulang: `web_server.py:642–650` diam-diam melewati URL foto lama bila unduh gagal. Ini belum terbukti terjadi pada WO contoh; dua JPEG masih bisa diunduh lewat jalur teknisi.

## Task berurutan — Tahap B oleh subagent

1. **Konfirmasi kontrak foto Pemeriksaan sebelum patch** — `p3ste_client.py:445–462,662–666`, `vault/API_Specification.md:107–128`, `handover.md:30–49`. User tidak punya akun QC. Gunakan dokumentasi, bukti aplikasi resmi yang tersedia, atau GET detail lewat akun teknisi untuk WO Pemeriksaan `tipe_form=2` yang fotonya dikirim dari aplikasi resmi. Bandingkan field, progres, dan `funcloc` dengan `958536`; bedakan kontrak kirim yang terbukti dari tampilan QC yang belum dicek. Jika bukti belum cukup, laporkan gap lewat `temuan.md`; jangan menebak pemetaan atau melakukan POST. Jika tersedia, petugas QC dapat mengonfirmasi tampilan tanpa memberikan kredensial.
2. **Perbaiki alur sesuai kontrak yang terbukti** — `app_gui.html:2368–2397,2452–2456,2680–2795,3191–3226`, `web_server.py:633–696`. Pertahankan slot UI/folder `0/50/100`; pada Pemeriksaan `tipe_kegiatan=1`, `tipe_form=2`, tampilkan foto resmi `0/1/2` di slot terkait dan kirim `0/1/2` untuk unggah satuan/folder dan foto cloud, termasuk foto lama yang tersimpan di `50/100`. Pertahankan `funcloc` riil, jangan tebak kode aset untuk foto global tanpa `funcloc`. Cegah dua foto untuk slot/aset sama tertimpa diam-diam. Jika unduh foto cloud gagal, batalkan simpan dengan pesan. Verifikasi `node --check` blok `<script>` dan `python -m py_compile` untuk Python yang diubah, plus fixture payload/slot.
3. **Verifikasi tanpa menulis ke KAI** — gunakan fixture dari Task 1 untuk draft/final Pemeriksaan, rejected dengan foto cloud, mode global/per aset, dan Perawatan. Cek payload dan pemetaan slot/`funcloc`; jalankan `git diff --check`. Verifikasi tampilan QC setelah perbaikan data WO lama hanya pada WO yang secara eksplisit diizinkan user. Tahap C lengkapi changelog/dashboard dan spesifikasi hanya jika kontrak berubah.

## Mitigasi Risiko

- Default: GET read-only dengan sesi teknisi yang sudah ada. Jangan tulis token/kredensial, simpan/finalisasi, atau migrasi foto lama tanpa izin WO yang jelas.
- Jangan ganti nama field, ubah progres historis, atau mengisi `funcloc: null` secara otomatis tanpa kontrak yang terbukti. Pertahankan perubahan lokal `daily_schedule.json`.
- Catat dan sampaikan `temuan.md` ke planner dan user sebelum task terdampak diteruskan.
