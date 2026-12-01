# Handover Analisa Sementara — Bug Evaluasi / Kegiatan Kosong (`null`) di Server KAI

Tanggal: 2026-12-01  
Status: **Investigasi Tahap A masih berlangsung (belum selesai). Belum ada file kode produksi (`p3ste_client.py`, `app_gui.html`, `web_server.py`), `PLAN.md`, `PROGRESS.md`, maupun `vault/` yang diubah.**

---

## 1. Tujuan Investigasi

Mengetahui penyebab field **Evaluasi / Kegiatan** (`result`, `change_component`, `identification_problem`, `plan_problem`) yang dikirim aplikasi web tersimpan sebagai `null` di server KAI (khususnya pada WO dengan `tipe_form: 2`, lihat entri `2026-11-19` di `vault/Changelog_dan_Bugfix.md:402-414`), dengan membedah APK mobile resmi:
`C:\Users\dikarm\Downloads\p3ste (3).apk`

---

## 2. Kondisi Aplikasi Web Saat Ini (Baseline Repo)

- **`p3ste_client.py:539-632` (`save_checklist`)**:
  - `header_data` mengisi `id`, `start`, `longitude`, `latitude`, `tipe_kegiatan: 2`, dan jika `evaluation` berupa `dict`: `result` (di-lowercase `"baik"`), `change_component`, `identification_problem`, `plan_problem`, ditambah `ppka` dan `submit_date`.
  - `payload` berisi `"checklist_header": header_data`, `"checklist": checklist_items`, `"tipe_kegiatan": 2`, serta salinan di top-level (`result`, `change_component`, `identification_problem`, `plan_problem`, `order_confirmation`, `ppka`, `officer`, `pnc`, `submit_date`, `longitude`, `latitude`, `image_kegiatan`) dan objek `"kegiatan": {...}`.
  - Dikirim sebagai JSON via `POST {BASE_URL}/checklist/save` (`p3ste_client.py:631`).
- **`app_gui.html:424-434, 441-454, 1524-1552, 3042-3126`**:
  - Radio `kegiatan-res-radio` bernilai `"baik"`, `"tidak baik"`, `"-"`.
  - Jika `activeDetail.result` & `activeDetail.change_component` kosong dari server, UI membaca fallback `localStorage` (`p3ste_kegiatan_<hid>`) dan mencatat log peringatan cache lokal (`app_gui.html:1525-1536`).
  - Saat simpan (`app_gui.html:3109-3126`), frontend mengirim JSON ke `/api/save-checklist` berisi `evaluation`, `order_confirmation`, `submit_date` (`null` jika DRAFT), dll.

---

## 3. Artefak Bedah APK yang Sudah Dihasilkan (Folder Scratch)

Semua file analisis biner tersimpan di direktori scratch percakapan (di luar repo):
`C:\Users\dikarm\.gemini\antigravity\brain\91f1005e-f2fd-4ff4-a3f4-9ac954777681\scratch\`

- `libapp.so`: ekstraksi `lib/arm64-v8a/libapp.so` dari APK (Flutter AOT ELF: `.rodata` `0x340..0x240bb0`, `.text` `0x250000..0x8c5d30`).
- **`fast_lib.py`** *(gunakan ini)*: modul helper cepat yang memuat `DATA`, tabel `strings`, parser exact `PP` (`34.454` entri), dan disassembler `disasm_range()`.
  > **Catatan penting:** Abaikan output lama `areas_disasm.txt` / `trace2..7.txt` sebelum `disasm_exact.py` karena memakai parser `PP` yang salah menangani tag `0x02`/`0x41`. Gunakan `fast_lib.py` / `disasm_exact.py`.
- Output disasm & peta terbaru di `scratch\`:
  - `clusters.txt` — daftar fungsi dengan string pool di `0x524000..0x546000` (Checklist Form BLoC/UI), `0x61e000..0x625000`, `0x4ae000..0x4ba000` (Checklist model/JSON).
  - `bloc_disasm.txt` — disasm `0x538d64..0x539950`, `0x53a420..0x53ad00`, `0x544798..0x544c00`.
  - `req_disasm.txt` — disasm `0x86d800..0x86dc00`, `0x539730..0x539bd0`, `0x4b2f30..0x4b3800`.
  - `save_submit.txt` — disasm `0x867300..0x867b00` (`Save Checklist PNC `), `0x526340..0x527100` (`Submit Checklist PNC ` #1), `0x53b9b0..0x53c200` (`Submit Checklist PNC ` #2), `0x4b82f0..0x4b84a0`, `0x3ab460..0x3ab660`, `0x536b40..0x536c40`.
  - `api_disasm.txt`, `save_done_exact.txt`, `post_calls.txt` — disasm layer HTTP/endpoints di `0x869600..0x86e080`, `0x882650..0x8832a0`, `0x89f450..0x8a1300`, `0x595200..0x595650`, `0x44cb40..0x44cc00`.

---

## 4. Temuan Teknis Sementara dari `libapp.so`

### 4.1. Aturan Indeks `ObjectPool` (`PP`) & Anomali Parser
- Di snapshot ARM64 Dart AOT:
  - VM Isolate strings: `909` entri mulai byte `2146` → `strings[100..1008]` (mis. `strings[382] == ' in type cast'`, `strings[814] == 'result'`).
  - Isolate strings: `25.250` entri mulai byte `161616` → `strings[1187..26436]`.
  - `ObjectPool` mulai byte `1355233` (`34.454` entri) dan berakhir tepat di byte `1472550` sebelum cluster berikutnya. Tag `0x80, 0x61, 0x02, 0x41` tanpa operand.
- **Pergeseran header `+2` pada instruksi `LDR X?, [PP, #offset]`:**
  - `0x2bbcf8-0x2bbcfc` menset `PP` ke `tagged - 1`. Dua qword pertama (`[PP, #0]` = GC word, `[PP, #8]` = length) adalah header, sehingga `PP[0]` berada di `[PP, #16]`. Rumus indeks sebenarnya adalah **`(offset >> 3) - 2`**.
  - Terbukti konsisten dari indeks awal hingga `~11.109` (contoh: `PP[8112..8116]` di kode sebenarnya merujuk entri parser `8110..8114`: `'Accept'`, `'application/json'`, `'Content-Type'`, `'Authorization'`, `'Bearer '`; `PP[8131]` → `'POST'`; `PP[8320]` → `'GET'`; `PP[11109]` di `0x86a780` → `'checklist_header'` yang di parser ada di `11107`).
  - **Belum beres:** Pada rentang `11231..11556` (`'result'`, `'change_component'`, `'/checklist/save'`, `'/checklist/done'`), offset asm justru cocok pada `+0` (mis. `0x86dc8c` memakai `PP[11546]` = `'/checklist/save'`), artinya ada selisih +2 entri antara index `~8320..11230` dalam cara tag jarang (`0x10`/`0x80`/`0x61`/`0x02 0x41`) dihitung. Perlu dicek jika menganalisa fungsi di sekitar indeks `11110..11230`.

### 4.2. Fakta yang Sudah Terkonfirmasi di Binary
1. **String Evaluasi & Payload:**
   - Di seluruh `strings[100..26436]`, **tidak ada** key `'kegiatan'` lowercase maupun `'evaluasi'` (hanya `'Kegiatan'` label UI `STR[20946]`, `'image_kegiatan'` `STR[6797]`, dan `'tipe_kegiatan'` `STR[24617]`).
   - Key JSON terkait yang ada di binary masing-masing muncul sebagai string tunggal:
     - `'result'` (`PP[11231]`), `'change_component'` (`PP[11234]`), `'identification_problem'` (`PP[11237]`), `'plan_problem'` (`PP[11240]`)
     - `'checklist_header'` (`PP[11107]`), `'checklist'` (`PP[11158]`), `'ppka'` (`PP[11243]`), `'tipe_kegiatan'` (`PP[11265]`), `'tipe_form'` (`PP[11268]`), `'funcloc'` (`PP[11271]`), `'waktu_pekerjaan'` (`PP[11290]`), `'order_confirmation'` (`PP[10242]`), `'submit_date'` (`PP[10250]`).
   - Pilihan nilai evaluasi yang ditemukan di UI/BLoC: `PP[28869] = 'Baik'`, `PP[28873] = 'Tidak Baik'`, `PP[28890] = 'baik'`, `PP[28894] = 'tidak baik'` (`0x544820`, `0x544944`, `0x623a44`, `0x623ab0`).
   - **HTTP Client:** Memakai `package:http` (`'POST'`, `'GET'`, `'headers'`, `'body'`, `'url'`, `'application/json'`, `'Authorization'`, `'Bearer '`). Tidak ada string `'MultipartRequest'`, `'MultipartFile'`, atau `'FormData'`.
2. **Inisialisasi Endpoint (`0x86d114..0x86e014`, dipanggil dari `0x4b6a84`):**
   - Mengisi objek `X3`:
     - `#15`: `'/pkptb'`, `#19`: `'/checklist/content'`, **`#23`: `'/checklist/save'` (`0x86dc8c`)**, **`#27`: `'/checklist/done'` (`0x86dce4`)**, `#31`: `'/checklist/reject'`, `#35`: `'/checklist/approve'`, `#39`: `'/checklist/resend'`, `#43`: `'/checklist/detail'`, `#47`: `'/checklist/list-approval'`, `#51`: `'/otp/send'`, `#55`: `'/otp/verify'`, `#59`: `'/material'`.
3. **Alur UI → Event Submit/Save yang Teridentifikasi:**
   - Ada 3 pemanggil constructor event `BL 0x876e64` yang diteruskan ke `bloc.add` (`BL 0x2bf5a0`):
     - `0x526458..0x52685c` (`'Submit Checklist PNC '`): menset `[event, #27] = 2` (`0x5267cc`).
     - `0x53bb1c..0x53bfa8` (`'Submit Checklist PNC '`, validasi PPKA + foto pemeriksaan/perawatan): menset `[event, #27] = 1` (`0x53bf48`). *(Kontras `2` vs `1` pada field `#27` kuat mengarah ke pembeda `tipe_form` / `tipe_kegiatan`!)*
     - `0x535a50..0x535c00` (`0x535b40` + `0x535bd4`).
   - Alur Save: `0x86767c..0x8677a4` (`'Save Checklist PNC '`, `BL 0x867768`, `BL 0x2bbd10`, `BL 0x83ea94`) dipanggil oleh `0x475f30` (`PP[22080]='hid'`), `0x4e9860`, `0x4e9ef4`, `0x4eb7c0`, `0x60ecd0`.
   - Listener BLoC di UI: `0x53a420..0x53af50` menangani `ChecklistFormSaved`, `ChecklistFormSaveFailed`, `Validation fails`, `ChecklistFormSubmitted`, `ChecklistFormSubmitFailed`.
   - Deserializer model teridentifikasi: `0x4b0128` (`checklist_header`), `0x4b2f38..0x4b3a14` (`ChecklistModel.fromJson`: `result`, `change_component`, `identification_problem`, `plan_problem`, `ppka`, `image_*`, `tipe_kegiatan`, `tipe_form`, `funcloc`), `0x595280` (`order_confirmation`, `submit_date`), `0x4b3f58` (`waktu_pekerjaan`).

---

## 5. Gap / Pertanyaan yang Belum Terjawab

1. **Builder JSON request untuk `/checklist/save` dan `/checklist/done` belum ditemukan.**
   - Di `0x869600..0x86e080`, endpoint `/checklist/detail` (`#43`, `0x86a748`), `/checklist/approve` (`#35`, `0x86c0a8`), `/checklist/reject` (`#31`, `0x86c4f4`), `/checklist/resend` (`#39`, `0x86ad0c`) jelas memakai `BL 0x44cb44` (`http.post` dengan `Authorization: Bearer`).
   - Namun pada `0x86c93c` (`[X0, #27]`) dan `0x86ce44` (`[X0, #23]`), keduanya justru memanggil `BL 0x448188` (wrapper `GET`) dengan query `?checklist_header_id=` (`0x86c970`) dan `?page=1&limit=1&search=...` (`0x86ce78-0x86cea0`). Sedangkan pemanggil `0x44cb44` (`POST`) yang memuat `#23`/`#27` di `0x8a111c` / `0x89fc3c` memakai objek endpoint lain (`'password'` / `'app_version'`).
   - Artinya masih perlu dipastikan **fungsi DataSource mana** yang benar-benar melakukan `POST` `/checklist/save` dan `/checklist/done` serta **di mana `toJson()`** membangun payload JSON-nya.
2. **Referensi string `change_component` / `identification_problem` / `plan_problem`:**
   - Pada `.text`, `PP[11234]` (`'change_component'`) dll. baru terlihat direferensikan langsung di `0x4b2f38` (`fromJson`). Jika `toJson()` ada di APK, kemungkinan key string-nya disusun lewat **`ImmutableMap` / `Const` object `OBJ(...)`** di snapshot atau fungsi di sekitar `0x4b0300..0x4b2f30` / `0x4b3a20..0x4b594c` yang belum dibongkar.

---

## 6. Saran Langkah Lanjutan untuk Agent Penerus

1. **Lacak dari BLoC Event Handler (jalur paling cepat dari UI ke API):**
   - Telusuri class/method yang menerima event `0x876e64` (`Submit`) dan `0x867768` (`Save`, termasuk `0x4e97c0..0x4ea000`, `0x475ec0..0x476050`, `0x60ecd0`), terutama fungsi yang membaca field `[event, #27]` (`1` vs `2`).
   - Periksa juga apakah `0x87d8f0..0x87dc00` (sudah terlihat memuat `[X1, #23]` & `[X1, #27]` di `0x87d944/78/ac`) atau `0x8c1d6c`/`0x8c1de4` adalah builder/adapter untuk `/checklist/save` & `/checklist/done`.
2. **Lacak dari `POST` wrapper & Snapshot Objects:**
   - Telusuri seluruh pemanggil `BL 0x44cb44` yang tersisa (atau pemanggil langsung `BL 0x8622ac` / `POST` di `0x44cb3c..0x44d000` / `0x8847a4`) yang belum dibedah di `0x863000..0x865000` & `0x880000..0x884500`.
   - Parse cluster non-string (`Array` / `Map` / `Instance` / `Object`) di snapshot ISO (`libapp.so`) untuk mencari `OBJ(...)` mana yang mereferensikan string ID `17865` (`'change_component'`), `12011` (`'identification_problem'`), dan `24063` (`'/checklist/save'`), lalu cari referensinya di `.text`.
3. **Alternatif cepat (Dynamic Instrumentation / Capture):**
   - Jika analisis statis AOT memakan waktu terlalu lama, gunakan **Frida / proxy HTTPS** terhadap `p3ste (3).apk` (atau hook fungsi `0x44cb44` / `0x8622ac` di `libapp.so`) pada device/emulator untuk langsung membaca raw JSON body yang dikirim aplikasi mobile ke `/checklist/save` dan `/checklist/done` (terutama pada WO `tipe_form: 2`).
4. **Kepatuhan `AGENTS.md`:**
   - Tetap berada di **Tahap A** sampai akar masalah terbukti: timpa `PLAN.md`, `PROGRESS.md`, dan catat analisa di paling atas `vault/Changelog_dan_Bugfix.md`, lalu **berhenti meminta konfirmasi user** sebelum mengubah kode produksi.
   - Jangan ubah `accounts.json` / `session.json` dan jangan kirim `/checklist/save` atau `/checklist/done` ke API KAI saat pengujian tanpa izin eksplisit user.
