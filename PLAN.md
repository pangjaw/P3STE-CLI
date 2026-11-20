# PLAN.md — 2026-11-20: Waktu WO Global Hanya 1 Slot, Harus Ikut Jumlah FUNCLOC (REVISI 3 — FINAL)

> **HANDOFF untuk agent eksekutor.** Task 1 & 1B sudah dieksekusi (jangan diulang)
> tapi TERBUKTI BELUM MEMADAI untuk WO jenis PDSE. Jalankan **Task 1C** di bawah.
> Ikuti `AGENTS.md`: max 2-3 task per giliran, lapor setelah selesai.

## Goal

Semua WO (khususnya jenis ini harus: PDSE/Catu Daya/Telkom, dll.) menampilkan dan
mengirim slot waktu per FUNCLOC sesuai daftar funcloc resmi di detail WO.
Contoh uji: WO 3811/KP.401/XI/D.1/OSV/2026 (PDSE BOGOR), **Header ID 947188**,
4 funcloc → 4 slot @15 menit (60 menit), range 07:00-08:03.

## Akar Masalah FINAL (bukti lengkap, WO 947188)

1. **Bukti langsung** `GET /api/wo-detail?hid=947188` (2026-11-20):
   - `detail.funcloc` = **4 funcloc**: INB10512, INB10513, INB10546, INB10547.
   - `detail.order_confirmation` = **4 baris** (INB10512 s/d INB10547) — server KAI
     sendiri memaketkan jadwal per funcloc dari daftar ini.
   - `items` = 39 butir, **semuanya berlabel `funcloc: INB10512`** (funcloc pertama saja).
2. **Sumber salah label**: `checklist_form.py:30-39` — `flatten_checklist_items()`
   set `default_fl = funcloc_list[0].id` dan mewarisinya ke semua item yang tidak
   membawa funcloc sendiri (`fl = item.get("funcloc") or current_fl`). Konten KAI
   untuk WO PDSE diorganisir per KATEGORI (bukan时 (mis. "Ruangan Peralatan"),
   bukan per aset → semua item mewarisi funcloc pertama.
3. **Akibatnya di GUI**: `getUniqueFunclocs()` (`app_gui.html:1993-2007`) mengambil
   funcloc unik dari `currentItems` → hasil `["INB10512"]` (1 aset). Karena daftar
   TIDAK kosong, fallback Task 1 ke `activeDetail.funcloc` tidak pernah jalan.
   → Badge "1 Aset", total "15 Menit (1 Aset)". (Terverifikasi browser, WO 947188,
   halaman baru dimuat + patch 1/1B aktif: `nUnique=1`, `nDetailFuncloc=4`.)
4. WO Wesel/Sinyal/AXC/Serat Optik benar karena kontennya memang dibagi per aset —
   item membawa funcloc asing masing-mаш… masing-masing.

## Task Berurutan (REVISI 3)

### Task 1C — Balik prioritas `getUniqueFunclocs()` (file: `app_gui.html`, baris 1993-2007)

`activeDetail.funcloc` (daftar resmi server KAI, konsisten dengan order_confirmation)
harus menjadi sumber UTAMA; item hanya fallback.

Kode sekarang (setelah Task 1):

```js
function getUniqueFunclocs() {
  const list = [];
  const seen = new Set();
  (currentItems || []).).forEach(it => {
    const fl = it.funcloc ? it.funcloc.trim() : '';
    if (fl && !seen.has(fl)) {
      seen.add(fl);
      list.push(fl);
    }
  });
  if (list.length === 0 && activeDetail.funcloc && Array.isArray(activeDetail.funcloc) && activeDetail.funcloc.length > 0) {
    activeDetail.funcloc.forEach(f => {
      const id = typeof f === 'object' ? (f.id || f.funcloc || '') : String(f);
      if (id && !seen.has(id)) {
        seen.add(id);
        list.push(id);
      }
    });
  }
  if (list.length === 0) {
    list.push('ASET-1');
  }
  return list;
}
```

Ganti menjadi (prioritas dibalik):

```js
function getUniqueFunclocs() {
  const list = [];
  const seen = new Set();
  // Sumber utama: daftar funcloc resmi dari detail WO (server KAI)
  if (activeDetail.funcloc && Array.isArray(activeDetail.funcloc) && activeDetail.funcloc.length > 0) {
    activeDetail.funcloc.forEach(f => {
      const id = typeof f === 'object' ? (f.id || f.funcloc || '') : String(f);
      if (id && !seen.has(id)) {
        seen.add(id);
        list.push(id);
      }
    });
  }
  // Fallback: funcloc dari butir item (jika detail tidak menyediakan)
  if (list.length === 0) {
    (currentItems || []).forEach(it => {
      const fl = it.funcloc ? it.funcloc.trim() : '';
      if (fl && !seen.has(fl)) {
        seen.add(fl);
        list.push(fl);
      }
    });
  }
  if (list.length === 0) {
    list.push('ASET-1');
  }
  return list;
}
```

Alasan aman:
- WO per-aset (Wesel/Sinyal): `active.: activeDetail.funcloc` memuat funcloc yang sama
  dengan item → hasil tidak berubah.
- WO tanpa detail.funcloc → jalur item seperti lama.
- Urutan berasal dari server (konsisten dengan `detail.order_confirmation`).

Verifikasi Task 1C:
1. Extract blok `<script>` → `node --check` exit 0.
2. `git diff app_gui.html` — hanya fungsi `getUniqueFunclocs()` yang berubah.

### Task 2 — Cek manual GUI (WAJIB reload F5/Ctrl+F5 dulu)

Matriks uji (data `verifikasi 2026-11-20, semua `GET /api/wo-detail`):

| HID | Jenis | detail.funcloc | GUI saat ini | Diharapkan setelah Task 1C |
| :--- | :--- | :--- | :--- | :--- |
| 947188 | PDSE (INB) — 3811/KP.401/XI/D.1/OSV/2026 | 4 | 1 Aset | **4 Aset, 60 Menit, 07:00-08:03** |
| 939945 | Catu Daya (CDA) | 3 | 1 Aset | **3 Aset, 45 Menit** |
| 941551 | Catu Daya (CDA) | 3 | 1 Aset | **3 Aset, 45 Menit** |
| 928664 | Wesel (WSL) | 4 | 4 Aset | 4 Aset (regresi, tidak boleh berubah) |
| 941543 | Wesel (WSL) | 4 | 4 Aset | 4 Aset (regresi, tidak boleh berahn) |
| 936790 | AXC (AXL) | 3 | 3 Aset | 3 Aset (regresi, tidak boleh berubah) |

Minimal uji: 947188 (target) + 1 WO Wesel/Sinyal (regresi). Sisanya opsional.
Catatan untuk user: JS dimuat sekali per halaman; tab yang terbuka-reload akan
tetap menampilkan angka lama (F5 cukup; server menyajikan file baru + no-cache).

### Task 3 — Tahap C

1. Lengkapi entri `vault/Changelog_dan_Bugfix.md` 2026-11-20 (solusi + verifikasi +
   bukti WO 947188).
2. Perbarui `vault/Dashboard.md` bila perlu.
3. Lapor `git status --short` + `git diff --stat`.

## Catatan untuk Eksekutor (jangan dikerjakan, hanya sadahui)

- JANGAN ubah `checklist_form.py` untuk masalah ini. Salah label funcloc di items

  (`flatten_checklist_items`) juga memengaruhi label `checklist_items` pada payload
  simpan — itu perilaku yang sudah lama ada dan di luar lingkup permintaan ini.
  Catat sebagai potensi isu terpisah di Changelog bila dirasa perlu.
- JANGAN ubah `p3ste_client.py`, `cli.py`, `web_server.py` (CLI sudah benar:
  memakai `raw_funclocs` dari detail WO → untuk 947188 CLI menghasilkan 4 slot).
- JANGAN tulis `accounts.json`/`session.json`; JANGAN kirim simpan/selesai ke KAI.

## Riwayat

- Task 1 (fallback saat daftar kosong): dieksekusi, benar tapi TIDAK cukup —
  item WO PDSE tidak kosong,ṣemua salah label funcloc pertama.
- Task 1B (perbaiki display 2076/2098/2106): dieksekusi, benar, dipertahankan.
- Task 1C: BARU — balik prioritas sumber funcloc. Menunggu eksekutor.
