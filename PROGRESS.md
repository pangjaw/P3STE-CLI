# PROGRESS.md — Foto per-aset terkirim global (WO 3526 / HID 910695)

Rencana: `PLAN.md`. Tahap A selesai. Eksekusi setelah user konfirmasi.

- [x] Task 1 — `app_gui.html:3129-3138`: hapus `isGlobalPhoto ||` dari kondisi funcloc null di `imagesPayload`. Verifikasi: `node --check` OK; uji logika payload (per-aset → `TRA11353`, global → `null`) OK.
- [x] Task 2 — `app_gui.html:2283-2312,2351`: persist mode foto per WO ke `localStorage['p3ste_photo_mode_<hid>']`; pilihan user menang atas heuristik. Verifikasi: `node --check` OK.
- [x] Task 3 — `app_gui.html:2271-2280`: hapus `hasNullFl ||` dan `serverImgs.length <= 3` dari `detectDefaultPhotoMode`. Verifikasi: `node --check` OK.
- [ ] Task 4 — (opsional, butuh izin) kirim ulang 3 foto 910695 dengan `funcloc: TRA11353`. **Tidak dieksekusi** (menulis ke KAI).
- [x] Task 5 — `vault/Changelog_dan_Bugfix.md` Tahap C + `vault/Dashboard.md`.

Item 2 — Status REJECTED tidak terlihat + filter (WO wait kaur/kares sengaja TETAP bisa diedit; lihat PLAN.md "Item 2"):

- [x] Task 6 — `app_gui.html:1249-1258,1273-1275,1481-1500`: badge merah `REJECTED` (deteksi `is_rejected` / `status_checklist` reject) + banner "ditolak kaur, silakan perbaiki"; form tetap aktif. Verifikasi: `node --check` OK.
- [x] Task 7 — `app_gui.html:84-89,1063,1292,1197` + `web_server.py:182-190,224-253`: pill filter REJECTED. KAI tidak punya kode status rejected (status 6/7 → 0 hasil); WO rejected berstatus `4` (process) dengan `is_rejected: true` → server memakai `status=4` + saring `is_rejected`. Verifikasi: 7 WO rejected dari 9 WO process.
- [x] Task 8 — dokumentasi Item 2.

Bukti kunci (2026-12-04):
- WO 3526 = HID 910695, "PERAWATAN SERAT OPTIK 1 BULANAN", aset tunggal TRA11353, wait kaur.
- KAI: 3 foto `image_kegiatan` semua `funcloc: null` (progress 0/50/100).
- `'SERAT OPTIK'` ada di `globalKeywords` (`app_gui.html:2278`) → mode selalu dipaksa global utk judul ini.
- Mode di-reset tiap `initAssetPhotos` (`:2336`), dipicu setelah simpan (`:3185`, `:3188`).
- Pembanding sehat: HID 960191, 3 foto satu aset, semua funcloc terisi.
