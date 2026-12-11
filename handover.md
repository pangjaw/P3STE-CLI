# Handover — Bug Evaluasi / Kegiatan Kosong (`null`) di Server KAI

Tanggal: 2026-12-01 (digabung + diringkas). Status: **Tahap B berhenti, menunggu keputusan user.**
Tujuan: agar agent berikutnya tidak mengulang analisa. Rencana detail di `PLAN.md`, checklist di `PROGRESS.md`.

## 0. Ringkasan (baca ini dulu)

- `/checklist/save` **menerima** request tapi **tidak menulis** `result`, `change_component`, `identification_problem`, `plan_problem`. Dibuktikan 10 varian payload, semuanya `200 Success`, nilai tetap `null`.
- Isi `checklist_header` diabaikan; hanya `id`, `start`, `longitude`, `latitude` yang dipakai validator + stamping. `ppka` yang dikirim di dalam header juga tidak berubah.
- `checklist_header.start` **selalu** ditulis menjadi `submit_date` (bahkan tanpa `submit_date` di body) → WO pindah status.
- Mobile (Flutter AOT) memakai `POST /checklist/save` **dan** `/checklist/done`. Evaluasi diduga ditulis lewat `done` — belum diuji (butuh izin).
- Jangan ulangi: casing `Baik` vs `baik`, duplikasi root/`kegiatan`, round-trip header. Semua sudah diuji dan **gagal**.

## 1. Baseline kode repo

- `p3ste_client.py:560-655` `save_checklist`: `header_data` (id, start, lon, lat, tipe_kegiatan) + 4 key evaluasi bila `evaluation` dict (kini casing `Baik`/`Tidak Baik`, `p3ste_client.py:582-587`); payload `{checklist_header, checklist, tipe_kegiatan}` + `order_confirmation`, `ppka`, `pnc`, `submit_date`, `image_kegiatan`; POST `{BASE_URL}/checklist/save`.
- Duplikasi 4 key di root + objek `kegiatan` **sudah dihapus** (2026-12-01).
- `web_server.py:581-664` `/api/save-checklist`: meneruskan `evaluation`, `order_confirmation`, `ppka`, `pnc`, `submit_date`, `images`; re-encode foto ke JPEG.
- `app_gui.html:3042-3126` mengirim `evaluation` pada draft **dan** final; `app_gui.html:1524-1536` membaca `activeDetail.result` dan jatuh ke `localStorage['p3ste_kegiatan_<hid>']` bila kosong (log: "KAI mengembalikan evaluasi kosong (result null)").
- `/checklist/detail/{hid}` → `content` punya key flat: `id, result, change_component, identification_problem, plan_problem, ppka, created_by, pnc, images, image_pemeriksaan, image_perawatan, image_kegiatan, tipe_kegiatan, tipe_form, funcloc, order_confirmation, submit_date`. **Tidak ada** `kegiatan`/`evaluasi`.

## 2. Bukti live (2026-12-01, akun 72347 DIKA ARMANSYAH)

- `959413` (PERAWATAN PERAGA SINYAL ELEKTRIK, `tipe_form 2`): `ppka` ada, 3 `image_kegiatan`, `order_confirmation` 19:04–19:19, `submit_date` ada — 4 key evaluasi `null`.
- `948748` (dibuat mobile, `created_by 75276`): `result: "baik"` (lowercase!), status process, `submit_date` ada.
- `958520`/`958521` (`created_by 72347`, finalisasi skrip kita 2026-11-30): `result: "baik"`.
- Pindai 50 WO status `process`: **50/50** `result: "baik"`; `created_by` 64465 / 69810 / 69699 / 75276; semua punya `submit_date`. Tidak ada satu pun milik alur web kita hari ini.
- WO status 1 (baru): `submit_date` & `result` `null` (contoh 960201, 960196, 960191, 960188).
- `2026-12-11` GET read-only kontrak foto Pemeriksaan: Pemeriksaan (`tipe_kegiatan=1`, `tipe_form=2`) dari aplikasi resmi menyimpan `image_kegiatan` dengan `progress` `0/1/2` per aset dan `funcloc` aset; contoh `957779` (`TRA50143`) dan `957781` (`TRA50422`, `created_by 46254`). `image_pemeriksaan` tetap `null`. WO web `958536` memakai `50` per aset, berbeda dari format pembanding; tangkapan QC menunjukkan slot kosong.

## 3. Bukti APK (`p3ste (3).apk`)

Framework: **Flutter AOT release**. Binary `lib/arm64-v8a/libapp.so` (SHA256 `E05312…53CA17`), string 1-byte, HTTP `package:http` (bukan Multipart/Dio).
`assets/flutter_assets/.env`: `BASEURL_API_PRODUCTION = https://api.kai.id/p3ste`, `USE_ENV = PRODUCTION`.

Endpoint di binary: `/auth/login|logout|validate-password`, `/checklist`, `/checklist/content`, `/checklist/save`, `/checklist/done`, `/checklist/detail`, `/checklist/history`, `/checklist/approve|reject|resend`, `/checklist/list-approval`, `/pkptb/*`, `/profile`, `/users*`, `/otp/*`, `/notification*`.

Alamat penting (ARM64, offset di `libapp.so`):
- `0x8a10d8` DataSource `POST /checklist/save` → body dari argumen opaque, `Content-Type: application/json` + `Authorization: Bearer` → `BL 0x44cb44`.
- `0x89fc3c` `POST /checklist/done` (pola sama).
- `0x86d114` init objek endpoint: `#23=/checklist/save`, `#27=/checklist/done` (offset `15+4k`), `#43=/checklist/detail`.
- `0x4b2f38` deserializer 4 key evaluasi + `ppka` dari **satu sub-map**; dipanggil `0x4b2cfc`; sub-map = set field `checklist_header`.
- `0x4b02d8` `STUR W1,[X0,#19]` — model menyimpan raw sub-map `checklist_header` (round-trip).
- `0x4b2f38` dst: `result`, `change_component`, `identification_problem`, `plan_problem`, `ppka` masing-masing **1 referensi** di `.text` (tidak ada builder map literal).
- Literal: `Baik`, `Tidak Baik`, `tidak baik` ada; **`baik` lowercase 0 ref `.text`**.
- Tidak ada string `kegiatan` (kecuali `image_kegiatan`/`tipe_kegiatan`) dan `evaluasi` 0 hit → wrapper `"kegiatan"` mustahil dikirim mobile.
- Validasi form mobile tidak mewajibkan 4 field evaluasi (tidak ada pesan "harus diisi").
- `[event,#27] = 2` (submit) vs `= 1` (submit lain) — diduga pembeda tipe kegiatan/form; belum terbukti.

Batas analisa statis: builder body `/checklist/save` & `/done` tidak ditemukan; 12.611 dari 22.286 entri string pool tak ter-resolve (`PP[8130]`, `PP[8122]`, `PP[8127]`, `PP[3722]`). Butuh capture dinamis.

## 4. Hasil uji E2E 2026-12-01 (POST nyata, izin user)

Semua `POST /checklist/save`, diverifikasi via `GET /checklist/detail/{hid}`.

| # | Payload | HTTP | `result` |
| :-- | :--- | :-- | :-- |
| 1 | GUI-style, header eval, `items: []` | 200 | null |
| 2 | header + eval + `tipe_form` + `funcloc` | 200 | null |
| 3 | header + eval + 48 item dari `/checklist/content` | 200 | null |
| 4 | header + eval + `ppka` marker | 200 | null (& ppka lama tetap) |
| 5 | root eval | 200 | null |
| 6 | root + `kegiatan` wrapper | 200 | null |
| 7 | header + root | 200 | null |
| 8 | root `evaluasi{}` | 200 | null |
| 9 | `checklist_header` minim (`id` saja) | **422** | wajib `id/start/longitude/latitude` |
| 10 | `result: "GARBAGE"` | 200 | null (tidak divalidasi) |

Uji fresh `960191` (PERAWATAN POINT LOCK-PERINTANG-PELALAU 2 MINGGUAN, tanggal program 2026-12-01): save tanpa `submit_date` → KAI set `submit_date = start` (`2026-12-01 06:00:00`), status pindah ke 4, `result` tetap null. **Efek samping tercatat, tidak bisa dibatalkan lewat `save`.**

## 5. Kontrak API yang terbukti

- Header minimal valid: `checklist_header.{id, start, longitude, latitude}`; `tipe_kegiatan` opsional di header, wajib/umum di root.
- Field yang **benar-benar** ditulis: `submit_date` (dari `start`), `order_confirmation`, `pnc`, `ppka` (root), `image_kegiatan`, `checklist` item.
- Field yang **diabaikan**: 4 key evaluasi (header maupun root), `ppka` di dalam header.
- Nilai `result` `"baik"` muncul di data KAI (bukan `"Baik"`), jadi casing bukan penyebab.

## 6. Langkah berikut (pilih satu, butuh izin user)

- **Opsi A** — uji `POST /checklist/done` 1x pada 1 WO uji dengan evaluasi. Kalau `result` terisi → perbaikan = finalisasi web memakai `done`. Endpoint ini selama ini terlarang (AGENTS.md §7).
- **Opsi B** — capture traffic APK: Frida hook `0x8a111c` (`/checklist/save`) atau mitmproxy + CA sistem di BlueStacks, sambil 1 WO diisi manual di mobile. Paling pasti.
- **Opsi C** — stop; evaluasi diisi via mobile, web hanya menampilkan peringatan.

## 7. Artefak & lokasi

- APK scratch (sesi sebelumnya): `C:\Users\dikarm\.gemini\antigravity\brain\91f1005e-...\scratch\` (`fast_lib.py`, `clusters.txt`, `bloc_disasm.txt`, `req_disasm.txt`, `save_submit.txt`, `api_disasm.txt`, `post_calls.txt`).
- Probe sesi ini: `%TEMP%\opencode\keg\` (`probe_eval.py`, `probe_eval2.py`, `probe_eval3.py`, `probe_eval4.py`, `probe_matrix.py`, `probe_fresh.py`, `probe_ppka.py`, `probe_shape.py`, `probe_content2.py`, `scan.py`, `detail_959413.json`, `scan_process.json`). Semua di luar repo.
- Log perubahan kode + alasan: `vault/Changelog_dan_Bugfix.md` entri 2026-12-01 (dua entri teratas).

## 8. Larangan yang tetap berlaku

- Jangan `POST /checklist/done` tanpa izin eksplisit user.
- Jangan menulis `accounts.json` / `session.json` manual (login lewat GUI/`/api/accounts/switch`).
- Jangan uji tulis pada WO yang sudah ter-submit; pakai WO status 1 dan catat HID-nya.
- Jangan hapus `localStorage` / cache user sebagai "solusi".
