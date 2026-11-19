# PLAN.md — Evaluasi tidak tersimpan di server KAI

Status: Tahap A (analisa). Belum eksekusi.

## Goal

Evaluasi (`result`, `change_component`, `identification_problem`, `plan_problem`) yang diisi di web app tersimpan di server KAI dan tampil di P3STE mobile.

## Akar Masalah & Bukti

- GET `/api/wo-detail?hid=941543` (diisi web app): `result/change_component/identification_problem/plan_problem = null`, `tipe_form: 2`. PPKA, PNC, `image_kegiatan` tersimpan.
- GET `/api/wo-detail?hid=941551` (diisi mobile): `result: "baik"`, lainnya `"-"`, `tipe_form: 1`.
- `p3ste_client.py:486-533` kirim evaluasi di `checklist_header`, root payload, dan `kegiatan`. Server KAI abaikan semuanya untuk 941543.
- `app_gui.html:2990-2992` simpan evaluasi ke `localStorage`; `app_gui.html:1530-1549` tampilkan dari cache, jadi web app terlihat "terisi" padahal server kosong.
- `p3ste_client.py:483,520` hardcode `tipe_kegiatan: 2`; `tipe_form` tidak pernah dikirim.

Dugaan (belum terbukti): KAI simpan evaluasi beda jalur per `tipe_form` (2 = form wesel), atau `result` wajib format lain.

## Task

**Task 1** — Uji kirim evaluasi ke 941543 saja (WO sendiri, sudah tersimpan).
- Variasi payload satu per satu: (a) tambah `tipe_form` dari detail; (b) `result: "Baik"`; (c) evaluasi hanya di root.
- Setelah tiap save: GET detail, cek `result != null`.
- **Butuh izin user**: ini POST `/checklist/save` ke KAI (bukan `done`).

**Task 2** — `p3ste_client.py:478-533` terapkan varian yang lolos.
- Verifikasi: `py_compile`; GET detail 941543 menampilkan evaluasi.

**Task 3** — `app_gui.html:1530-1549` prioritaskan data server, cache hanya fallback; tampilkan peringatan jika server `null` tapi cache terisi.
- Verifikasi: `node --check`.

## Mitigasi Risiko

- Uji hanya di 941543, isi sama dengan yang sudah ada (item, PPKA, PNC, foto dikirim ulang apa adanya) supaya tidak menimpa data.
- Jangan kirim `done`.
- Bila tidak ada varian yang lolos: evaluasi diisi manual lewat mobile, dan web app beri peringatan (Task 3 saja).
