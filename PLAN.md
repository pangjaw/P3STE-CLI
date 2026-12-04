# PLAN.md — Foto per-aset terkirim sebagai baris global (WO 3526 / HID 910695)

Status: TAHAP A selesai. Belum ada kode diubah. Eksekusi menunggu konfirmasi.

## Goal

1. Foto yang diunggah ke slot **per aset** harus terkirim dengan `funcloc` aset tersebut — tidak boleh di-null-kan karena mode foto berubah.
2. Pilihan mode foto user (per aset / global) **tidak boleh di-reset** otomatis saat detail dimuat ulang (draft, final, refresh, ganti WO).
3. Kasus lama WO 910695 (3 foto `funcloc: null`, wait kaur): bisa diperbaiki hanya dengan izin eksplisit user.

## Gejala & Akar Masalah (bukti)

**Gejala:** WO 3526 (`3526/KP.401/X/D.1/OSV/2026`, HID 910695, PERAWATAN SERAT OPTIK 1 BULANAN, aset tunggal `TRA11353`, status wait kaur): user mengunggah 3 foto ke slot per aset, tetapi di KAI semua `image_kegiatan` tersimpan `funcloc: null` (progress 0/50/100) → tampilan kaur (memfilter per funcloc) kosong.

**Akar masalah — 3 lapis, semua di `app_gui.html`:**

| # | Lokasi | Masalah |
| :-- | :--- | :--- |
| A1 | `app_gui.html:2278` | `globalKeywords` memuat `'SERAT OPTIK'` → `detectDefaultPhotoMode` **selalu** return `'global'` untuk judul WO ini. |
| A2 | `app_gui.html:2336` | `initAssetPhotos` menimpa `photoUploadMode` dengan hasil heuristik **setiap** detail dimuat ulang — dipicu setelah simpan draft (`:3185`), final (`:3188`), refresh (`:3317`), ganti WO/akun. Pilihan user tidak pernah dipersist (tidak ada localStorage untuk mode). |
| A3 | `app_gui.html:2335` | Di payload: `funcloc: (isGlobalPhoto \|\| p.funcloc === 'GLOBAL' \|\| !p.funcloc) ? null : ...` — saat mode ter-reset ke `'global'`, **semua** funcloc foto di-null-kan walau foto diunggah ke slot per aset. |
| A4 | `app_gui.html:2273-2274` | `hasNullFl` (ada 1 foto server `funcloc: null`) atau `serverImgs.length <= 3` → paksa `'global'`. Self-reinforcing: sekali null, selamanya global. |

**Rantai kejadian WO 3526:** upload per aset → simpan draft → reload detail → mode dipaksa `'global'` (A1/A2) → klik final → `isGlobalPhoto` = true → payload null (A3) → kaur kosong. Reload berikutnya A4 mengunci mode global.

**Bukti pembanding (sehat):** HID 960191 (satu aset WSL11089, 3 foto progress 0/50/100) semua `funcloc` terisi → tampil benar. Jadi tampilan kaur tidak rusak; yang salah payload kita.

**Bukti live:** `detail_910695.json` di `%TEMP%\opencode\foto\` — 3 entri `image_kegiatan` `funcloc: null`, aset tunggal `TRA11353`.

## Task berurutan

1. **Payload kirim funcloc slot asli** — `app_gui.html:3133-3137`: hapus `isGlobalPhoto ||` dari kondisi null. Baru: `funcloc: (p.funcloc === 'GLOBAL' || !p.funcloc) ? null : (p.funcloc || p.slotFuncloc)`. Foto slot per-aset tetap ter-tag walau mode UI ter-flip; foto slot global tetap null.
   Verifikasi: `node --check` blok `<script>`.
2. **Persist pilihan mode per WO** — `app_gui.html:2269` + `initAssetPhotos` (`:2336`): simpan `localStorage['p3ste_photo_mode_<hid>']` saat `setPhotoMode`; `initAssetPhotos` memakai nilai tersimpan bila ada, heuristik hanya untuk kasus belum pernah memilih.
   Verifikasi: `node --check`; pilih "per aset" → simpan draft → mode tetap "per aset" setelah reload.
3. **Hentikan paksaan global yang salah** — `app_gui.html:2271-2281`: hapus `hasNullFl ||` dan `serverImgs.length <= 3` dari `detectDefaultPhotoMode` (keduanya menimpa pilihan user dan self-reinforcing). Default tinggal: keyword judul → `global`, else `assetList.length > 1 ? per_asset : global`.
   Verifikasi: `node --check`; WO 3526 dibuka pertama kali (tanpa pilihan tersimpan) → mode default masih `global` (karena keyword), tapi setelah user pilih "per aset" tidak pernah diubah lagi.
4. **Perbaiki data lama 910695 (opsional, butuh izin)** — kirim ulang 3 foto yang sama (URL KAI) dengan `funcloc: TRA11353` lewat `POST /api/save-checklist` `image_kegiatan`. WO sudah wait kaur; risiko kecil tapi nyata. **Tidak dieksekusi tanpa perintah user.**
5. **Dokumentasi** — `vault/Changelog_dan_Bugfix.md` (Tahap C) + `vault/Dashboard.md`.

## Mitigasi Risiko

- Task 1-3 murni GUI (`app_gui.html`), tidak menyentuh server/Python; payload hanya berubah pada nilai `funcloc` foto.
- WO yang memang global (CATU DAYA dll.) tetap benar: slot global tetap mengirim `funcloc: null` (task 1), dan default heuristik tetap `global` untuk keyword itu (task 3).
- Kunci `GLOBAL_x` lama di state tetap ikut terkirim null (perilaku lama, tidak regressi).
- Task 4 satu-satunya yang menulis ke KAI; menunggu izin eksplisit + HID jelas.
- Verifikasi statis: `node --check`; tidak ada build.

---

# Item 2 — Status REJECTED tidak terlihat + filter hilang (WO wait kaur/kares tetap bisa diedit)

Status: TAHAP A selesai, keputusan user masuk. **Belum ada kode diubah.** Eksekusi menunggu perintah lanjut.

## Keputusan user (2026-12-04)

1. WO **wait kaur/kares tetap bisa diedit** — sengaja TIDAK dikunci (banyak foto salah perlu diperbaiki). Gerbang kunci dibatalkan.
2. WO yang **rejected** (ditolak kaur): harus bisa diedit ulang, statusnya harus **tampil jelas "REJECTED"**, dan ditambah **filter "Rejected"** di daftar.

## Gejala & Akar Masalah (bukti)

- `app_gui.html:1247-1253` — badge daftar WO hanya mengenal `process`, `done/selesai`, `wait kaur/kares/qc`; sisanya jatuh ke `new` (abu-abu). `is_rejected` tidak pernah dibaca → WO ditolak kaur tampil seperti WO biasa.
- `app_gui.html:84-87` — pill filter hanya ada SEMUA / PROCESS(4) / SELESAI(5) / BARU(1). Tidak ada REJECTED.
- `app_gui.html:1479-1483` — badge panel aktif hanya `done` vs lainnya; tidak ada tanda rejected.
- Field tersedia di list KAI (bukti WO 910695): `is_rejected: false` dan `status_checklist`. Kode status KAI yang sudah terverifikasi: `1`=baru (submit_date null), `2`=wait kaur, `4`=process, `5`=selesai. Kode untuk "rejected" **belum diketahui** — perlu dicek live saat eksekusi (GET saja).
- Mobile punya menu terkait: `History Waiting Re-Send`, `History Draft Cancel`, endpoint `/checklist/reject|resend` — jadi alur rejected ada di KAI.

## Task berurutan

6. **Badge + banner REJECTED** — `app_gui.html:1247-1253` + `:1479-1483`: deteksi `w.is_rejected === true` ATAU `status_checklist` mengandung `reject` → badge merah `REJECTED` di daftar dan di panel aktif, plus banner kuning "WO ditolak kaur — silakan perbaiki dan kirim ulang". Form tetap bisa diedit (tidak ada kunci).
   Verifikasi: `node --check`; buka 1 WO `is_rejected` (cari live) → badge/banner tampil, form aktif.
7. **Filter pill REJECTED** — `app_gui.html:84-87` + `setStatusFilter` (`:1063`) + `web_server.py:185`: tambah pill REJECTED. Langkah eksekusi: (a) GET live ke KAI untuk cari kode status rejected (coba param `is_rejected`/status 6-8, baca juga `History Waiting Re-Send`), (b) kalau KAI punya kode → pakai; kalau tidak → fallback filter client-side pada daftar SEMUA (`is_rejected === true`).
   Verifikasi: pill menampilkan hanya WO rejected; hitungannya sesuai.
8. **Dokumentasi** — lengkapi entri changelog (Tahap C) + `vault/Dashboard.md`.

## Mitigasi Risiko

- Tidak ada kunci edit → tidak menghalangi perbaikan foto wait kaur (kasus 3526).
- Deteksi rejected memakai 2 sinyal (`is_rejected` + `status_checklist`) supaya tahan terhadap variasi respons KAI.
- Filter fallback client-side tidak menambah request ke KAI.
- Eksekusi task 7 butuh pengecekan GET live untuk kode status; tanpa izin tambahan karena read-only.
