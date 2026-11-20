# PROGRESS.md — 2026-11-20: Waktu WO Global Harus Ikut Jumlah FUNCLOC (REVISI 3)

Rencana: lihat `PLAN.md` (root). Eksekutor: max 2-3 task per giliran, centang tiap task lulus.

- [x] Task 1 — Patch `getUniqueFunclocs()` fallback `activeDetail.funcloc` saat daftar kosong (dieksekusi agent lain; terverifikasi WO hid 3811 = 5 aset. TIDAK cukup untuk WO PDSE — lihat Task 1C).
- [x] Task 1B — Perbaiki tampilan `updateWorkTimeSummary()` 2076/2098/2106 (dieksekusi agent lain; benar, dipertahankan).
- [x] Task 1C — Balik prioritas `getUniqueFunclocs()`: `activeDetail.funcloc` jadi sumber utama, item jadi fallback. Kode lengkap ada di PLAN.md. Verifikasi: `node --check` exit 0.
- [x] Task 2 — Cek manual GUI oleh user (WAJIB F5 dulu): matriks uji di PLAN.md — minimal WO 947188 → "4 Aset"/"60 Menit" + 1 regresi Wesel/Sinyal (928664/941543/936790 tidak boleh berubah); opsional: 939945 & 941551 → "3 Aset". (Dikonfirmasi user 2026-11-20.)
- [x] Task 3 — Tahap C: lengkapi entri `vault/Changelog_dan_Bugfix.md` 2026-11-20, perbarui `vault/Dashboard.md` bila perlu, lapor `git status --short` + `git diff --stat`.

Bukti kunci WO 947188 (2026-11-20, `GET /api/wo-detail?hid=947188`):
- `detail.funcloc` = 4 funcloc (INB10512, INB10513, INB10546, INB10547).
- `detail.order_confirmation` server KAI = 4 baris per funcloc tersebut.
- `items` = 39 butir SEMUA berlabel `funcloc: INB10512` (funcloc pertama) karena
  `checklist_form.py:30-39` mewariskan `funcloc_list[0]` ke item tanpa funcloc —
  konten KAI PDSE diorganisir per kategori, bukan per aset.
- Hasil browser (halaman baru, patch 1+1B aktif): `getUniqueFunclocs()` = ["INB10512"]
  → badge "1 Aset" — bug terekonfirmasi, Task 1C diperlukan.
