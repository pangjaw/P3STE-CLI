# PLAN.md — Bug Evaluasi/Kegiatan `null` di Server KAI

Tanggal: 2026-12-01 · Tahap A (analisa) · **Belum ada kode produksi diubah**

## Goal

WO yang disimpan dari aplikasi web kita (`app_gui.html` → `web_server.py` → `p3ste_client.py`)
harus menyimpan `result` / `change_component` / `identification_problem` / `plan_problem`
di server KAI, sehingga terbaca juga di aplikasi P3STE mobile.

## Akar Masalah & Bukti

### Bantahan hipotesis lama (handover `tipe_form: 2`)
Handover menyimpulkan `tipe_form: 2` yang menyebabkan `null`. **Salah.** Bukti live:

| HID | tipe_form | status | is_rejected | result |
| --- | --- | --- | --- | --- |
| 941543 | 2 | process | True | **`baik`** |
| 941551 | 1 | done | False | `baik` |

`941543` (tipe_form 2, kasus yang dilaporkan) **sekarang berisi `baik`**, `change_component: '-'`,
`identification_problem: '-'`, `plan_problem: '-'`. Jadi server tidak menolak `tipe_form: 2`.

### Pola sebenarnya: `null` berkorelasi dengan status `process` (belum finalisasi)
Sampel 124 WO berstatus bukan `new` (login 72347, read-only):

```
status x result_null : {('process', True): 8, ('process', False): 3,
                        ('wait kaur', False): 19, ('wait qc', False): 10,
                        ('done', False): 84}
```

Semua `done` / `wait kaur` / `wait qc` = evaluasi **ada**. Seluruh `null` ada di `process`.
Dari 11 WO `process`, 8 `null` dan 3 berisi `baik` (948748/948746/948744) — ketiganya
buatan APK mobile (`created_by: 69810`/`75276`), bukan app web.

Kesimpulan: `/checklist/save` (draft) boleh jadi tidak menulis evaluasi sampai WO difinalisasi.
Arsip repo memang sudah pernah mencatat ini di `vault/Architecture.md`/`Troubleshooting_Guide.md`
("server KAI hanya menyimpan `result`/`change_component` sebagai null ... sampai WO dikirimkan
final"), tetapi tidak pernah ditindaklanjuti sebagai bug.

**Koreksi lebih lanjut (penting):** klaim "draft tidak menyimpan evaluasi" juga tidak tepat.
WO `process` buatan mobile `948748`/`948746`/`948744` berisi `result: 'baik'` — jadi status
`process` **bisa** menyimpan evaluasi.

### Mekanisme final: nilai `null` = hasil save parsial yang menimpa save sebelumnya
Bukti silang pada WO buatan app web kita (ada di `daily_schedule.json`):

| HID | status | ppka | result | artinya |
| --- | --- | --- | --- | --- |
| 958520 / 958521 | wait kaur | ada | `baik` | save terakhir = save lengkap ber-evaluasi |
| 959413 | process | ada | `null` | save terakhir = save parsial (probe PPKA) |
| 948741 / 948743 | process | ada | `null` | idem |

Jadi urutannya: user isi evaluasi → simpan (evaluasi masuk) → **konfirmasi/unggah foto yang
memanggil `save_checklist` tanpa `evaluation`** → `checklist_header` tanpa 4 key itu dikirim →
server menyimpannya sebagai kosong. WO dianggap final (punya save lengkap terakhir) tetap aman;
WO yang save terakhirnya parsial tampil `null`.

Lima `null` lain (`959579/959574/959571/959631/959629`) milik `created_by: 69810`, tidak ada di
`daily_schedule.json`, tanpa `ppka` dan tanpa tanggal `order_confirmation` → draft mobile yang
belum pernah difinalisasi, **bukan** dari aplikasi kita.

### Payload klien kita SUDAH BENAR (dibuktikan dry-run)
`p3ste_client.py:539-645` (`save_checklist`), dengan `request_with_retry` dimock (tidak menembak KAI),
menghasilkan `POST https://api.kai.id/p3ste/checklist/save`:

```json
"checklist_header": { "result": "baik", "change_component": "-",
  "identification_problem": "-", "plan_problem": "-", "ppka": {...}, "submit_date": "..." }
```
plus salinan top-level dan objek `kegiatan`. Jadi **tidak ada yang perlu diperbaiki di bentuk payload**.

### Penyebab nyata: ada jalur simpan yang menghapus evaluasi
Tiga call-site memanggil `save_checklist` **tanpa** argumen `evaluation`. Karena `save_checklist`
hanya menyisipkan ke-4 key itu bila `evaluation` berupa `dict`, payload parsial terkirim dan
evaluasi yang sudah tersimpan ikut terhapus/null:

1. **`p3ste_client.py:513-535` — `find_employee` (probe PPKA).**
   `save_res = self.save_checklist(checklist_header_id=hid, checklist_items=[], ppka=test_ppka)`.
   Setiap kali user menekan "Konfirmasi" NIPP PPKA untuk NIPP yang belum ada di
   `known_ppka_cache.json`, aplikasi **menyimpan ulang WO tanpa evaluasi**.
   Ini persis gejala "evaluasi tampil di web app, kosong di mobile": user mengisi evaluasi,
   lalu mengonfirmasi PPKA, lalu menyimpan.
2. **`cli.py:666-671`** — unggah foto dokumentasi:
   `client.save_checklist(checklist_header_id=hid, checklist_items=[], image_kegiatan=images_payload, pnc=[user_nipp])`
   → tanpa `evaluation`, tanpa `order_confirmation`.
3. **`cli.py:1078`** — auto-fill butir:
   `res_save = client.save_checklist(hid, to_save)` → tanpa `evaluation`.

### Catatan: klien tidak pernah memakai `/checklist/done`
`grep` di `p3ste_client.py`, `web_server.py`, `app_gui.html`, `cli.py` → **0 hasil** untuk
`checklist/done`. Finalisasi dilakukan dengan mengirim `submit_date` ke `/checklist/save`
(`app_gui.html:3119`). Ini **terbukti bekerja**: 958520/958521 (disimpan app web, ada di
`daily_schedule.json`) berstatus `wait kaur` dengan `result: 'baik'`. Jadi `/checklist/done`
tidak wajib ditambahkan.

## Task Berurutan

- [ ] **Task 1 — `p3ste_client.py:513-535` (probe `find_employee` jangan menghapus data).**
  Sebelum probe, ambil `get_checklist_detail(hid)` dan sertakan kembali data yang sudah ada pada
  `save_checklist`: `evaluation={result, change_component, identification_problem, plan_problem}`,
  `order_confirmation`, `pnc`, dan `start_time` (dari `order_confirmation[0].actual_start_date`).
  Bila detail tidak punya evaluasi, lewati probe dan kembalikan `None` (jangan kirim save parsial).
  Verifikasi: `python -m py_compile p3ste_client.py` + dry-run mock (tangkap payload,
  pastikan 4 key evaluasi + `order_confirmation` + `pnc` ada).

- [ ] **Task 2 — `cli.py:666-671` dan `cli.py:1078` (simpan parsial).**
  Ambil detail WO (`client.get_checklist_detail(hid)`) dan teruskan `evaluation=`,
  `order_confirmation=`, `pnc=` yang sudah ada sehingga unggah foto / auto-fill tidak menghapus
  jam kerja, personil, dan evaluasi. Verifikasi: `python -m py_compile cli.py`.

- [ ] **Task 3 — verifikasi end-to-end pada 1 WO `process` milik user (butuh izin eksplisit).**
  Simpan draft dengan evaluasi → `GET /checklist/detail` → finalisasi (`submit_date`) →
  cek `status_checklist == 'wait kaur'` dan `result` tidak `null`.

## Mitigasi Risiko

- Tidak menyentuh `accounts.json` / `session.json`.
- Tidak mengirim `/checklist/save` atau `/checklist/done` ke KAI selama pengujian tanpa izin user
  dan tanpa HID yang disetujui.
- Probe `find_employee` tidak dihapus (dipakai memvalidasi NIPP PPKA di luar direktori KAI),
  hanya dibuat *non-destruktif*.
- Evaluasi tetap diisi manusia; tidak ada auto-fill `result` palsu.
- Tanpa dependency baru, tanpa endpoint baru (`/checklist/done` tidak ditambahkan — YAGNI).
