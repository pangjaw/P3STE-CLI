# PLAN.md — Jam berubah saat Simpan + auto-lanjut jam dari WO sebelumnya

Status: TAHAP A selesai, keputusan user sudah masuk. **Belum ada kode diubah.** Eksekusi menunggu perintah lanjut.

## Goal

1. Jam mulai / estimasi selesai **tidak berubah sendiri** setelah klik Simpan (draft maupun final).
2. Saat user membuka WO yang **belum diisi**, jam mulai otomatis = `jam selesai WO final terakhir yang disimpan + 1 menit`.
3. WO yang sudah punya isi **tidak** disentuh fitur auto-lanjut (tetap pakai riwayatnya sendiri).
4. Default jam mulai untuk WO kosong tanpa riwayat = **06:00** (sekarang 07:00).

## Keputusan user (2026-11-21)

- Jeda auto-lanjut: **+1 menit** (bukan +1 detik) → format `HH:MM:SS` tetap berdetik `:00`, tidak ada risiko normalisasi KAI.
- Acuan "WO sebelumnya": **WO final terakhir yang disimpan** (bukan jam selesai paling akhir / bukan `/api/schedule`).
- Belum ada WO tersimpan: default **06:00**.

## Akar Masalah & Bukti

Server **tidak** mengubah jam:
- `web_server.py:615-628` → `order_confirmation` dan `submit_date` verbatim ke `client.save_checklist`, lalu `save_daily_schedule`.
- `p3ste_client.py:538-539` `payload["order_confirmation"] = order_confirmation` (tanpa transformasi).
- `p3ste_client.py:474-479` satu-satunya nilai terhitung: header `start` = `order_confirmation[0].actual_start_date`, atau `datetime.now()` bila OC kosong.
- `p3ste_client.py:548-549` `submit_date` hanya `str()`.

Perubahan jam di layar datang dari **writeback setelah re-fetch**, semuanya di `app_gui.html`:

| # | Lokasi | Penyebab |
| :-- | :--- | :--- |
| P1 | `3091-3095` → `1470-1477` → `1577-1595` | Setelah 200, GUI `loadActiveWODetail()` lalu menimpa `#work-start-time` dengan `firstOc.actual_start_date`. `find(oc => oc.actual_start_date)` ambil **baris pertama non-null**, bukan yang paling awal → urutan OC KAI tidak kronologis = jam melompat. |
| P2 | `1591-1593` | `#work-duration-min` ditimpa `firstOc.waktu_pekerjaan` → `calc-end-time` (`2101`) dan `submit_date` ikut bergeser walau jam mulai tetap. |
| P3 | `2042-2044` | `parseInt(startParts[0]) \|\| 7` — jam `00:xx` falsy → dikirim `07:00`. |
| P4 | `1582-1586` | Format diasumsikan `"YYYY-MM-DD HH:MM:SS"`. KAI balas ISO (`T`/`Z`) → `split(' ')[1]` kosong → jam tidak ditulis, tanggal direset `activeDate` (`2086-2088`). |
| P5 | `1578` | `order_confirmation.length > 0` — bila KAI balas **objek** bukan array (`_dbg_917378.json` baris 325), `length` = `undefined` → blok dilewati, jam tetap nilai lama. |
| P6 | `1584`, `2100-2101` | `substring(0,5)` membuang detik saat menampilkan/menulis balik. |

Efek: payload pertama benar; input tertimpa; save berikutnya pakai jam yang sudah tergeser → drift berulang.

## Fakta pendukung fitur auto-lanjut

- `app_gui.html:1431-1440` `selectWO()` tidak reset `#work-start-time`; hanya `#work-date` diisi `tanggal || today`. Jam "nyangkut" dari WO sebelumnya, bukan hasil aturan.
- Prefill jam hanya jalan bila detail punya `order_confirmation` (`1577-1595`). WO kosong tidak diisi apa pun.
- Penanda "belum diisi" andal: `status_checklist === 'new'` (`1243-1248`). Draft (`'process'`) sudah punya OC dan sudah menulis `daily_schedule.json` (`web_server.py:627-628`).
- `lastEndTime` sudah dihitung saat save di `app_gui.html:3038-3039` → tinggal disimpan.
- `localStorage` yang ada dipakai untuk WO pages (`1126`), PPKA (`1484`), kegiatan (`1539`), PNC (`1572`), akun (`766`). Tidak ada key jam. `sessionStorage` tidak dipakai.
- Default jam sekarang: `app_gui.html:186` `value="07:00"`, fallback `2095`/`2944` `|| '07:00'`, fallback `submit_date` `3068` `07:15:00`, generator CLI `p3ste_client.py:579-630` mulai 07:00.
- Tidak ada auto-advance ke WO berikutnya setelah save; pemilihan WO manual (`1259-1265`).
- `/api/schedule` (`web_server.py:264-276`, `p3ste_client.py:693-717`) ada tapi tidak dipanggil GUI; tidak dipakai pada rencana ini.

## Task berurutan

1. **Helper normalisasi jam** — `app_gui.html:1577-1595`: satu fungsi kecil yang menerima `"YYYY-MM-DD HH:MM:SS"` maupun ISO (`T`/`Z`), mengembalikan `{date, hhmmss}` atau `null`. Blok hanya menulis input bila hasil tidak `null`.
   Verifikasi: `node --check` blok `<script>`; buka WO tersimpan, jam identik sebelum & sesudah save.
2. **Ambil OC paling awal + dukung objek** — `app_gui.html:1578-1583`: bungkus `order_confirmation` ke array bila objek; pilih baris dengan `actual_start_date` paling awal (bandingkan string hasil normalisasi).
   Verifikasi: WO dengan >1 OC → jam mulai = OC paling awal.
3. **Fallback jam & default 06:00** — `app_gui.html:2042-2044` ganti `parseInt(x) || 7` dengan cek `Number.isNaN` dan default `6`; `186` `value="06:00"`; fallback `2095` dan `2944` jadi `'06:00'`; fallback `submit_date` `3068` jadi `${workDateVal} 06:15:00`.
   Verifikasi: jam `00:30` tidak jadi `07:00`; buka WO kosong tanpa riwayat → `06:00`; estimasi selesai `06:15` untuk 1 aset 15 menit.
4. **Simpan jam selesai terakhir** — `app_gui.html:3038-3075`: pada respons 200 dan `isFinal === true`, tulis `localStorage['p3ste_last_end_<nipp>'] = lastEndTime` (NIPP dari akun aktif, lihat `766`). Draft tidak menulis.
   Verifikasi: save final → key muncul dengan nilai `actual_end_date` aset terakhir; save draft → key tidak berubah.
5. **Auto-lanjut +1 menit** — `app_gui.html:1577-1595`: bila `status_checklist === 'new'` **dan** detail tanpa `order_confirmation` → `#work-start-time` = jam dari key tersimpan + 1 menit (parse `HH:MM`, tambah 1, clamp 24 jam; tanggal tetap dari WO). Bila key tidak ada → `06:00` (hasil task 3).
   Verifikasi: WO A final `06:00-06:45` → buka WO B `new` → `06:46`; buka WO A lagi → jam tetap `06:00`.
6. **Dokumentasi** — `vault/Changelog_dan_Bugfix.md` (solusi + verifikasi pada entri 2026-11-21) dan `vault/Dashboard.md`.
   Verifikasi: bagian Tahap C terisi.

## Mitigasi Risiko

- **Draft sudah menulis OC + `daily_schedule.json`** → penanda kosong wajib `status_checklist === 'new'`, bukan ada/tidaknya OC.
- **Tanggal UTC vs WIB**: `new Date().toISOString()` (`1439`, `2047`, `2085`, `2943`, `3038`) memberi tanggal UTC. Mitigasi: auto-lanjut hanya memakai bagian jam; tanggal tetap `#work-date` dari WO. Tidak ada perubahan `base_date`.
- **Save di luar urutan**: fitur hanya untuk WO `new`; nilai dari save final terakhir, jadi backdate WO lama tidak menggeser acuan.
- **Perubahan `submit_date` fallback `07:15:00` → `06:15:00`** hanya menyentuh kasus OC kosong (tidak normal). Bila user ingin fallback lama dipertahankan, sebutkan sebelum task 3.
- **Default 06:00 di CLI tidak diubah** (`p3ste_client.py:579-630` tetap 07:00) agar diff kecil. Tambah bila user ingin konsisten.
- Tidak ada perubahan payload save selain nilai jam yang diketik. Verifikasi hanya `node --check` + `python -m py_compile`; tidak ada POST uji ke KAI tanpa izin.
