# Changelog dan Bugfix

Log agen. Entri terbaru di atas. Tahap A = gejala + akar masalah. Tahap C = solusi + verifikasi pada entri yang sama.

## 2026-12-16 — NIPP PPKA 64789 gagal terdeteksi (PATCH WEB, UJI OFFLINE LULUS)

Gejala/akar masalah:
- User mengonfirmasi `64789` adalah petugas PPKA, bukan petugas perawatan. Pada WO `976965` (`NEW`), Konfirmasi PPKA Organik menampilkan “belum terdaftar otomatis di server KAI”. Cache lokal tidak memuat NIPP tersebut.
- GET direktori dengan sesi teknisi `72347`: `/pkptb/users/all`, `/users/all`, `/pkptb/users`, dan `/users` memberi HTTP 200, `content.total=0`, `content.data=[]` untuk `64789`. NIPP pembanding `64465` cocok di dua endpoint `/all`. Hasil ini membuktikan pencarian kosong pada direktori yang dapat diakses sesi tersebut; status NIPP di master KAI belum diketahui.
- GET detail WO menunjukkan empat field evaluasi `null`. `p3ste_client.py:514–530` melewati fallback simpan saat evaluasi kosong. `web_server.py:474–489` lalu menghasilkan 404 lokal, dan `app_gui.html:3165–3189` memakai pesan yang tidak membedakan hasil kosong dari error. Pada WO yang sudah punya evaluasi, tombol Konfirmasi bisa memicu POST simpan (`p3ste_client.py:535–542,665–666`).
- User melaporkan `64789` terdeteksi di mobile. Analisa statis `p3ste.apk` (`com.kai.itcsms`, versi `1.5.0`/82, `https://api.kai.id/p3ste`) mengaitkan tombol Konfirmasi dengan `POST /otp/verify`, `checklist_header.id`, dan `officer` (termasuk NIPP untuk organik). Mobile membaca `status` dan profil petugas dari `content`, sedangkan web mencari hasil dalam `content.data[]` direktori. Hasil kosong dari direktori web tidak membuktikan NIPP tidak terdaftar.
- Foto mobile menunjukkan `64789` pada panel PPKA / Petugas Stasiun, dengan nama, jabatan, dan indikator “OTP Valid”. Tombol Konfirmasi terpisah dari Simpan dan Selanjutnya. Foto tidak menampilkan ID WO atau respons HTTP.
- User meluruskan bahwa petugas perawatan dipilih sebelum Lembar Perawatan dan data PNC tidak dikirim saat Konfirmasi PPKA. Key `pnc` di serializer APK tidak menjadi bukti payload aktual tanpa capture. Cakupan dibatasi ke bug Konfirmasi PPKA Organik; web dapat menampilkan tanda centang dari draft lokal tanpa verifikasi OTP.
- APK masih memakai rute HTTP WO `/checklist`, `/checklist/content`, `/checklist/detail/{hid}`, `/checklist/save`, dan `/checklist/done`. Daftar mobile menambahkan filter `tipe`; dua jalur `daftar-*` adalah navigasi layar. Alamat AOT dan kontrak query tercatat di `PLAN.md`. GET lanjutan mendapat HTTP 401; belum ada bukti live untuk respons atau efek samping `/otp/verify`. Tidak ada login otomatis atau POST pada investigasi ini.

Solusi (2026-12-17):
- `app_gui.html`, `web_server.py`, `p3ste_client.py`: tombol **Konfirmasi** mengirim HID dan NIPP melalui `POST /api/ppka/confirm` ke `POST /otp/verify`, tanpa PNC atau fallback simpan WO.
- Panel mengisi nama dan jabatan dari profil yang cocok dan hanya menampilkan **OTP Valid** selama hasil masih sesuai konteks. Data draft atau detail WO hanya mengisi field. Penolakan, sesi kedaluwarsa, dan gangguan API mendapat pesan terpisah.
- Kontrak endpoint dan alur dicatat di [[API_Specification]] dan [[Architecture]]. Pasangan HID `976965` / NIPP `64789` diuji dengan stub; kontrak dan hasil live KAI belum dikonfirmasi.
- Verifikasi lulus: `python -m py_compile p3ste_client.py web_server.py`, `node --check` untuk blok `<script>`, `node test_ppka_confirm.js`, `node test_photo_folder.js`, `node test_photo_contract.js`, `python test_flatten_funcloc.py`, dan `git diff --check`. Stub backend mencakup penolakan, sesi kedaluwarsa, profil tidak valid, serta payload tanpa PNC. Uji panel mencakup pergantian NIPP/WO/tipe, draft, dan respons tertunda.

## 2026-12-11 — foto WO Pemeriksaan terlihat di web, kosong di Approval QC (PATCH WEB, UJI OFFLINE LULUS)

Gejala/akar masalah:
- WO `958536` rejected: web menunjukkan dua foto cloud, masing-masing di progres 50 untuk `SIN11735` dan `SIN11736`; Approval QC menunjukkan kedua baris aset kosong. GET detail teknisi mengonfirmasi dua entri `image_kegiatan` dengan `funcloc` benar; kedua JPEG terbaca. `image_pemeriksaan` bernilai `null`.
- `app_gui.html:2452–2456,3191–3199`, `web_server.py:676–680`, dan `p3ste_client.py:662–666` memakai progres grid `0/50/100` tanpa pemetaan Pemeriksaan. Pembanding Pemeriksaan `957799` (`tipe_form=2`) menyimpan progres `1` di `image_kegiatan` dengan `image_pemeriksaan: null`. Perbedaan progres merupakan dugaan utama; kontrak slot dan respons QC belum diverifikasi.
- GET `958535` menunjukkan dua foto per aset progres 50. GET `958537` menunjukkan `funcloc: null`, yang perlu dibedakan dari kasus `958536`. Belum ada bukti status rejected menghapus foto.

Bukti Task 1 (GET read-only, 2026-12-11):
- Pemeriksaan resmi `957779`/`957781` (`tipe_form=2`, `tipe_kegiatan=1`, `created_by=46254`, submit 2026-11-29) menyimpan tiga entri `image_kegiatan` untuk satu aset: `(TRA50143,0)`, `(TRA50143,1)`, `(TRA50143,2)` dan `(TRA50422,0/1/2)`; `image_pemeriksaan: null`.
- Pemeriksaan resmi lain `936817`, `935522`, `957797`–`957799`, `958539`/`958540`/`958542` hanya berisi slot `progress=1` per aset. Aplikasi resmi mengizinkan parsial, minimal 1 foto.
- Sebelum patch, grid/unggah web dan CLI memakai slot `0/50/100`. APK `p3ste_2.apk` memuat `foto-pemeriksaan-0/1/2` dan validasi minimal 1 foto.
- Kontrak Pemeriksaan tipe form 2: field `image_kegiatan`, `funcloc` = kode aset untuk foto per aset, dan `progress` `0/1/2`. WO `958536` memakai `50`, berbeda dari format pembanding. Tampilan Approval QC belum diverifikasi langsung.

Solusi:
- `app_gui.html`: untuk Pemeriksaan tipe form 2, tampilkan foto `0/1/2` pada slot web `0/50/100` dan kirim balik sebagai `0/1/2`. Simpan kode aset asli dan tampilkan foto cloud lama pada kedua mode; `funcloc: null` historis dipertahankan. Jika dua foto menempati slot sama setelah pemetaan, pengguna harus memilih sebelum menyimpan. Perawatan dan Pemeriksaan tipe form 1 tetap memakai perilaku slot sebelumnya.
- `web_server.py`: jika unduh foto cloud gagal, kembalikan HTTP 502 sebelum meneruskan simpan checklist ke KAI.

Verifikasi:
- `node --check` untuk blok `<script>`, `node test_photo_contract.js`, `node test_photo_folder.js`, `python -m py_compile web_server.py`, dan `git diff --check` lulus.
- Fixture offline memverifikasi draft/final, data rejected `958536` dengan dua foto cloud, mode global/per aset, konflik slot, dan kompatibilitas Perawatan/form 1. Stub server memverifikasi unduh cloud gagal menghentikan simpan. Foto WO KAI belum dikirim ulang; tampilan Approval QC masih perlu konfirmasi.

## 2026-12-10 — foto folder tidak terganti pada slot per aset (SELESAI)

Gejala/akar masalah:
- WO HID `971512`, aset `AXL11574` (ZP 13 MSG): tiga foto lokal **Siap Unggah** tampak tidak berubah setelah folder diterapkan kembali. Scan lokal pada folder target menemukan `0.jpg`, `50.jpg`, `100.jpg`.
- Path sama: `app_gui.html:2759–2772` memperbarui `b64`, tetapi kisi dan viewer memakai URL yang sama. `web_server.py:385,435` mengizinkan cache foto 3.600 detik. Uji lokal pada salinan membuktikan `b64` berubah saat URL tetap sama.
- Path berbeda: tombol salin/samakan mendahulukan `assetFolderPaths` lama (`app_gui.html:2786,2801`), terulang dengan stub input. Folder berbeda yang lengkap sendiri menghasilkan URL dan `b64` baru. Folder berbeda yang parsial, berisi hanya `0.jpg`, tidak terdeteksi karena `cli.py:28–55` mensyaratkan trio nama standar sebelum mengembalikan hasil langsung.

Solusi:
- `app_gui.html`: scan melewati cache, URL preview diberi versi baru, dan tombol salin/samakan memakai input aktif Aset 1. Respons scan atau batch usang diabaikan saat ada penerapan baru atau WO berganti.
- `cli.py`: folder parsial mengisi slot yang ditemukan. Pencocokan memprioritaskan nama standar, kemudian label, lalu posisi tanpa memakai berkas yang sama dua kali.

Verifikasi:
- `node --check` pada blok `<script>`, `node test_photo_folder.js`, `python -m py_compile cli.py`, fixture matcher, dan `git diff --check` lulus.
- GET `/api/scan-photos` lokal pada salinan folder ZP 13 MSG mengembalikan tiga slot `AXL11574`. Uji path sama, path berbeda, folder parsial dan kosong lulus; payload lokal berisi foto terbaru. Tidak ada simpan/finalisasi ke KAI.

## 2026-12-04 — foto per-aset terkirim global & status REJECTED tidak terlihat (SELESAI)

Gejala/akar masalah:
- WO 3526 (HID 910695) 3 foto slot per-aset tersimpan `funcloc: null`; kaur memfilter per funcloc → kosong.
- `detectDefaultPhotoMode` memaksa `'global'` bila ada foto server `funcloc: null` atau jumlah foto <= 3
  (self-reinforcing), dan `'SERAT OPTIK'` ada di `globalKeywords`.
- `initAssetPhotos` menimpa `photoUploadMode` setiap reload (draft/final/refresh), pilihan user tidak dipersist.
- Payload men-null-kan funcloc semua foto saat mode ter-flip ke global.
- Badge daftar WO tidak membaca `is_rejected`; tidak ada filter/pill REJECTED.

Solusi:
- `app_gui.html`: `funcloc` payload hanya null untuk slot `GLOBAL`/kosong — foto per-aset tetap ter-tag.
- `app_gui.html`: mode foto disimpan per WO di `localStorage['p3ste_photo_mode_<hid>']`; pilihan user menang
  atas heuristik, heuristik hanya untuk WO yang belum pernah dipilih.
- `app_gui.html`: hapus `hasNullFl` dan `serverImgs.length <= 3` dari `detectDefaultPhotoMode`.
- `app_gui.html`: badge + banner merah/amber `REJECTED` di daftar dan panel aktif; form tetap editable.
- `app_gui.html` + `web_server.py`: pill filter REJECTED. KAI tidak punya kode status khusus (status 6/7 kosong);
  WO rejected = `status=4` + `is_rejected: true`, jadi `/api/wos?rejected=1` memakai `status=4` lalu menyaring.

Verifikasi:
- Extract `<script>` → `node --check` OK.
- `python -m py_compile web_server.py` OK.
- Uji logika payload: per-aset → `TRA11353`, slot global → `null`.
- Live GET (read-only): status 4 = 9 WO, 7 di antaranya `is_rejected: true`.
- Task 4 (kirim ulang 3 foto 910695) TIDAK dijalankan — butuh izin eksplisit user.

---

## 2026-12-04 — WO wait kaur/done masih bisa diedit; status REJECTED tidak terlihat (TAHAP A, keputusan masuk)

Gejala/pertanyaan:
- Mobile P3STE mengunci WO setelah submit; apakah web app kita masih bisa edit WO `wait kaur`/`done`?

Akar masalah (bukti):
- `app_gui.html:1247-1273` — `rawStatus` hanya untuk warna badge; `selectWO` `:1479-1483` tidak mengunci apa pun.
- `app_gui.html:494,497` — tombol simpan draft/final aktif untuk semua status; `executeSavePayload` tanpa cek status.
- `web_server.py:572-664` — `/api/save-checklist` tanpa cek status; `p3ste_client.save_checklist` juga.
- Bukti E2E 2026-12-01: POST pada 959413 (sudah submitted) diterima `200`; POST pada 960191 mengubah status. KAI tidak menolak tulisan pada WO submitted — kunci mobile murni client-side.
- `is_rejected` tidak pernah dibaca GUI (`app_gui.html:1247-1253`), badge hanya mengenal process/done/wait; pill filter hanya SEMUA/PROCESS/SELESAI/BARU (`:84-87`).

Keputusan user (2026-12-04):
- WO wait kaur/kares **sengaja tetap bisa diedit** (banyak foto salah perlu diperbaiki) — gerbang kunci DIBATALKAN.
- WO **rejected** harus bisa diedit ulang, tampil badge "REJECTED", dan ada filter "Rejected".

Rencana: bagian "Item 2" di `PLAN.md` (task 6-8: badge/banner rejected, pill filter REJECTED, dokumentasi). Kode status KAI untuk rejected belum diketahui — dicek live (GET) saat eksekusi. Belum ada kode diubah.

## 2026-12-04 — foto per-aset terkirim sebagai baris global, kaur lihat kosong (TAHAP A)

Gejala:
- WO 3526 (HID 910695, PERAWATAN SERAT OPTIK 1 BULANAN, aset tunggal TRA11353, wait kaur): user upload 3 foto ke slot per aset, tetapi di KAI semua `image_kegiatan` tersimpan `funcloc: null` → tampilan kaur (filter per funcloc) kosong.

Akar masalah (bukti, 2 sub-agent):
- `app_gui.html:2278` — `'SERAT OPTIK'` ada di `globalKeywords` → `detectDefaultPhotoMode` selalu memaksa mode `global` untuk judul WO ini.
- `app_gui.html:2336` — `initAssetPhotos` menimpa `photoUploadMode` tiap detail dimuat ulang (setelah simpan draft/final, refresh, ganti WO); pilihan user tidak pernah dipersist.
- `app_gui.html:3133-3137` — payload `funcloc: (isGlobalPhoto || p.funcloc === 'GLOBAL' || !p.funcloc) ? null : ...` → saat mode ter-flip ke global, semua funcloc di-null walau foto diunggah ke slot per aset.
- `app_gui.html:2273-2274` — `hasNullFl`/`serverImgs.length <= 3` memaksa global; sekali ada foto null, mode terkunci global (self-reinforcing).
- Pembanding sehat: HID 960191 (3 foto satu aset WSL11089) semua funcloc terisi → tampilan kaur tidak rusak; payload kita yang salah.
- Rinci live: `%TEMP%\opencode\foto\detail_910695.json`.

Rencana: `PLAN.md` (5 task; task 4 opsional re-tag 3 foto lama di 910695, butuh izin eksplisit). Belum ada kode diubah.

## 2026-12-04 — tombol submit WO Perawatan (3978) keliru bertuliskan "KIRIM FINAL KE QC" (TAHAP A)

Gejala:
- Saat memilih WO Perawatan `3978/KP.401/XI/D.1/OSV/2026` (`hid=959579`, `PERAWATAN SERAT OPTIK 1 BULANAN`), tombol kanan bawah tampil sebagai **`🏆 KIRIM FINAL KE QC`**, bukan `KIRIM FINAL KE KAUR`.

Akar Masalah:
- Di [app_gui.html:1438-1456](file:///d:/02.%20Sintelis/UPT%20Resor%20Sintelis%201.21%20Bogor/Server/P3STE-CLI/app_gui.html#L1438-L1456), `selectWO()` langsung memanggil `updateSubmitButtonLabel()` sebelum `activeDetail` di-reset (`activeDetail = {}`) dan sebelum `await loadActiveWODetail(hid)`. Karena `getSubmitTargetLabel()` mendahulukan `activeDetail?.tipe_kegiatan` di atas `activeTypeId`, sisa `activeDetail` dari WO Pemeriksaan yang dibuka sebelumnya (`tipe_kegiatan: 1`) membuat label berubah ke `QC`; lalu setelah `activeDetail` WO `3978` (`tipe_kegiatan: 2`) dimuat (`1653`, `1664`), `applyActiveWODetailToUI()` tidak memanggil ulang `updateSubmitButtonLabel()`.
- Ditemukan juga efek samping edit sebelumnya di `openPhotoViewer()` ([app_gui.html:2818-2824](file:///d:/02.%20Sintelis/UPT%20Resor%20Sintelis%201.21%20Bogor/Server/P3STE-CLI/app_gui.html#L2818-L2824)) serta `m_checklist_id` yang belum ikut tersimpan di `compactWOItem()` (`1189-1199`).

Rencana: `PLAN.md` (2 task di `app_gui.html`).

Solusi (Tahap B):
- `app_gui.html`:
  - Menambah `m_checklist_id` di `compactWOItem(w)`.
  - Mereset `activeDetail = {}` di awal `selectWO()`, membatasi pembacaan `activeDetail.tipe_kegiatan` hanya bila `String(activeDetail.id || '') === String(activeHid || '')` (di `getSubmitTargetLabel()` & `executeSavePayload()`), dan memanggil `updateSubmitButtonLabel()` di akhir `applyActiveWODetailToUI()`.
  - Menghapus sisipan pembaruan `#cfm-modal-*` yang tidak semestinya di `openPhotoViewer()`.

File berubah: `app_gui.html`, `PLAN.md`, `PROGRESS.md`, `vault/Changelog_dan_Bugfix.md`.

Hasil verifikasi:
- Ekstraksi `<script>` `app_gui.html` + `node --check` → exit `0`.
- `rg -n "cfm-modal-title" app_gui.html` → hanya di HTML (`582`) dan `showFinalConfirmationModal()` (`2222`).


## 2026-12-04 — evaluasi/kegiatan (`activity`) & tombol Submit (`/checklist/done`: Perawatan→Kaur, Pemeriksaan→QC) (TAHAP A, bukti APK & WO 3978)

Gejala:
- Setelah simpan WO dari web app (`POST /checklist/save`), 4 field evaluasi (`result`, `change_component`, `identification_problem`, `plan_problem`) kembali `null` di `GET /checklist/detail/{hid}`.
- Menekan tombol final di [app_gui.html:497](file:///d:/02.%20Sintelis/UPT%20Resor%20Sintelis%201.21%20Bogor/Server/P3STE-CLI/app_gui.html#L497) mengisi `submit_date` (mis. `2026-11-30 23:09:52` pada WO `3978`), tetapi status WO tetap tertahan di **`process`** (`4`). Label UI hardcoded "Kares", padahal Perawatan (PNC) mengirim ke **Kaur** (`wait kaur` → `wait kares` → `done`) dan Pemeriksaan (Kares) mengirim ke **QC** (`wait qc` → `done`).
- Pada WO **Pemeriksaan** (`type_id=1`), `tipe_kegiatan` selalu dikirim `2` dan foto server berprogres `1` (`373950`, `863978`, `957799`) tersembunyi di grid `[0, 50, 100]`.

Akar Masalah:
- **Evaluasi (`activity`)**: `p3ste_client.py:582-589` menulis 4 field evaluasi ke `checklist_header`. Dekode Dart `PP` di `libapp.so` membuktikan `SubmitReq.toJson()` (`0x535c10`) menempatkan `Activity` (`0x52e284`) di key top-level **`"activity"`** (`0x535c40`), sedangkan `HeaderReq.toJson()` (`0x527188`) tidak memuat 4 field itu.
- **Tombol Submit (`/checklist/done`) & Rute Role**: `executeSavePayload` ([app_gui.html:3109-3126](file:///d:/02.%20Sintelis/UPT%20Resor%20Sintelis%201.21%20Bogor/Server/P3STE-CLI/app_gui.html#L3109-L3126)) selalu memanggil `/api/save-checklist` tanpa `is_final`, dan `web_server.py:648` selalu memanggil `POST /checklist/save`. Di `libapp.so`, baik Perawatan maupun Pemeriksaan memakai endpoint **`POST /checklist/done`** (`ApiEndpoints[35]` di `0x86dd94`, dari `0x5267cc` → `0x86be08` → `0x86c070`); transisi status di server & tabel status APK (`0x4462f4..0x446320`, `0x61f814..0x61f82c`): Perawatan → `'wait kaur'` (`2`) lalu `'wait kares'` (`3`), sedangkan Pemeriksaan → `'wait qc'`.
- **Khusus Pemeriksaan (`type_id=1`)**: `p3ste_client.py:579,618` mem-hardcode `"tipe_kegiatan": 2` (seharusnya `1`), dan `app_gui.html:2381,2449` hanya me-loop `[0, 50, 100]` padahal foto Pemeriksaan di server KAI memakai `progress: 1`.
- **Bukti WO `3978` (`hid=959579`)**: Uji `POST /checklist/save` dengan `"activity": {"result": "Baik", ...}` langsung menyimpan ke-4 field evaluasi (6 foto utuh), menyamai struktur WO `3977` (`959574`, `'wait kaur'`).

Rencana: `PLAN.md` (3 task di `p3ste_client.py`, `web_server.py`, `app_gui.html`).

Solusi (Tahap B):
- `p3ste_client.py`: memindahkan 4 key evaluasi ke `payload["activity"]` (fallback `"-"`), menambah parameter `end_time`, `m_checklist_id`, `tipe_kegiatan`, dan `is_final` (`POST /checklist/done` saat `is_final=True`, `POST /checklist/save` saat `False`), mengisi `header_data["end"]` otomatis dari `order_confirmation[-1]`, menormalisasi `pnc` ke integer, serta memperbarui komentar status (`2 = WAIT KAUR`).
- `web_server.py`: meneruskan `is_final`, `m_checklist_id`, dan `tipe_kegiatan` pada `/api/save-checklist`.
- `app_gui.html`: menyimpan `activeMChecklistId` & `activeTypeId` saat `selectWO()`, mengirim `is_final`, `m_checklist_id`, `tipe_kegiatan` ke `/api/save-checklist`, meluruskan label tombol/modal/alert dinamis (`Kaur` untuk Perawatan, `QC` untuk Pemeriksaan), menambah warna badge `wait kaur`/`wait_kaur`/`wait qc`/`wait_qc`, dan merender progres foto ekstra (seperti `progress: 1` pada Pemeriksaan dari server KAI).

File berubah: `p3ste_client.py`, `web_server.py`, `app_gui.html`, `PLAN.md`, `PROGRESS.md`, `vault/Changelog_dan_Bugfix.md`, `vault/Dashboard.md`.

Hasil verifikasi:
- `python -m py_compile p3ste_client.py` → OK.
- `python -m py_compile web_server.py` → OK.
- Dry-run `P3SteClient.save_checklist()` (`save` & `done`, `tipe_kegiatan` `2` & `1`) → `DRY-RUN OK`.
- Ekstraksi `<script>` `app_gui.html` + `node --check` → exit `0`.


## 2026-12-01 — uji E2E evaluasi: `/checklist/save` mengabaikan 4 key evaluasi (TAHAP B berhenti)

Yang dieksekusi:
- `p3ste_client.py:582-587` casing `Baik`/`Tidak Baik`; `p3ste_client.py` hapus salinan root + objek `kegiatan` di payload. `app_gui.html:1536` log jujur.
- Verifikasi statis: `py_compile` OK, dry-run payload OK (`header result == "Baik"`, tanpa `kegiatan`).
- Uji tulis nyata (akun 72347): 10 varian payload pada HID 959413 + 1 save pada HID 960191.

Hasil (semua `POST /checklist/save`, dibaca ulang via `/checklist/detail`):
- Header dengan `result:"Baik"`, `tipe_form`, `funcloc` → 200, `result` tetap `null`.
- Header + 48 item nyata dari `/checklist/content` → `null`.
- Header + `ppka` bermarker → `ppka` lama tidak berubah (isi header diabaikan).
- Root `result`, root + `kegiatan`, header + root, root `evaluasi{}` → semua `null`.
- `checklist_header` tanpa `start/longitude/latitude` → **422** (validator menuntut key itu), jadi struktur benar.
- `result:"GARBAGE"` → 200, tidak divalidasi, tidak tersimpan.
- HID 960191 (fresh, `submit_date` null): save tanpa `submit_date` → KAI mengisi `submit_date = header.start` dan WO pindah status 4. **Efek samping tercatat.**

Kesimpulan: `/checklist/save` **tidak menulis** 4 key evaluasi; hanya menstempel `submit_date` dari `start`. Hipotesis "casing + duplikasi key" terbantah. Arah berikut: evaluasi kemungkinan ditulis `/checklist/done` (belum diuji, butuh izin) atau perlu capture traffic APK.

Rencana + 3 opsi: lihat `PLAN.md`. Task 3 dibatalkan.

## 2026-12-01 — evaluasi/kegiatan tetap `null` setelah simpan web (TAHAP A, bukti APK)

Gejala:
- WO 959413 disimpan dari web app jam 11:33 (respons 200), detail KAI tetap `result: null`.
- APK mobile menampilkan bagian Kegiatan kosong.

Bukti:
- Server lokal sudah memakai kode terbaru (proses start 11:30:48, commit fix 11:24). `web_server.py:584,651` meneruskan `evaluation`.
- Detail 959413: `ppka` true, `image_kegiatan` 3, `submit_date` terisi, 4 key evaluasi `null`.
- Bedah `libapp.so` (Flutter AOT, APK `p3ste (3).apk`):
  - Literal `Baik` / `Tidak Baik` / `tidak baik` ada dan direferensikan; `baik` lowercase **tanpa referensi `.text`**.
  - Key `kegiatan` **tidak ada** di binary; `evaluasi` 0 hit. Field evaluasi dibaca dari satu sub-map yang set field-nya = `checklist_header`.
  - Mobile mem-parse `checklist_header` sebagai raw sub-map (`0x4b02d8`) → payload dikirim balik utuh (termasuk `id`, `start`, `tipe_form`, `funcloc`, `waktu_pekerjaan`).
  - Endpoint tetap `POST /checklist/save`; builder body statis tidak ditemukan (12.611 entri string tak ter-resolve).
- Jadi pembeda: (1) casing `"baik"` vs `"Baik"`, (2) duplikasi key di root + wrapper `kegiatan` yang tidak dimiliki mobile, (3) header tidak di-round-trip.

Rencana: `PLAN.md` (6 task). Task 1-2 = casing + hapus duplikasi; task 3 kondisional (round-trip header); task 5 = 1 POST uji bila user izinkan. Belum ada kode diubah.

---

## 2026-12-01 — evaluasi/kegiatan `null` di server KAI (SELESAI kode; uji E2E pending)

Gejala/akar masalah:
- Evaluasi tampil di web app, kosong di mobile. Bukan `tipe_form: 2` (941543 sekarang `baik`).
- `null` berkorelasi dengan save terakhir bersifat parsial (tanpa `evaluation`), yang menimpa
  evaluasi yang sudah tersimpan.
- Tiga call-site `save_checklist` tanpa `evaluation`: probe PPKA `find_employee`,
  unggah foto CLI, auto-fill CLI.

Solusi:
- `p3ste_client.py` `find_employee`: sebelum probe, ambil `get_checklist_detail(hid)` dan
  sertakan `evaluation`, `order_confirmation`, `pnc`. Bila detail tanpa evaluasi → lewati probe
  (kembalikan `None`) agar tidak mengirim save parsial.
- `cli.py` unggah foto & auto-fill: ambil detail WO dan teruskan `evaluation=`,
  `order_confirmation=`, `pnc=` yang sudah ada.

Verifikasi:
- `python -m py_compile p3ste_client.py cli.py` OK.
- Dry-run mock probe PPKA: payload memuat 4 key evaluasi + `order_confirmation` + `pnc`.
- Task 3 (uji E2E ke KAI) tidak dijalankan — butuh izin user + HID target. Tidak ada POST uji.

Catatan: klien tidak memakai `/checklist/done`; finalisasi via `submit_date` di `/checklist/save`
terbukti bekerja (958520/958521 status `wait kaur`, `result: 'baik'`). Endpoint baru tidak ditambahkan.

---

## 2026-12-01 - evaluasi/kegiatan `null` di server KAI: hipotesis `tipe_form` DIBANTAH, sebab = save parsial (TAHAP A)

Gejala:
- WO yang disimpan lewat app web (`app_gui.html` -> `web_server.py` -> `p3ste_client.py`)
  `result`/`change_component`/`identification_problem`/`plan_problem` = `null` di KAI,
  sehingga kosong di P3STE mobile. Kasus awal HID 941543 (`tipe_form: 2`).

Akar masalah (hasil verifikasi live, read-only, login 72347):
- **Hipotesis `tipe_form: 2` salah.** HID 941543 (tf 2, status `process`, `is_rejected: true`)
  sekarang berisi `result: 'baik'`, `change_component: '-'`, `identification_problem: '-'`,
  `plan_problem: '-'`. HID 941551 (tf 1) juga `baik`. Server tidak menolak `tipe_form: 2`.
- Pola nyata: `null` hanya ada pada WO berstatus `process` (belum finalisasi). Sampel 124 WO:
  `process` 8 null / 3 terisi; `wait kaur` 19, `wait qc` 10, `done` 84 -> semua terisi.
  Tiga WO `process` yang terisi (948748/948746/948744) dibuat APK mobile, bukan app web.
- **Payload klien kita sudah benar.** Dry-run `save_checklist` dengan `request_with_retry` dimock
  menghasilkan `checklist_header` berisi ke-4 key evaluasi + salinan top-level + objek `kegiatan`.
- **Sebab nyata: tiga call-site memanggil `save_checklist` tanpa `evaluation`.**
  Karena `save_checklist` (`p3ste_client.py:561-566`) hanya menyisipkan key evaluasi bila
  `evaluation` berupa `dict`, simpan ulang parsial menghapus evaluasi yang sudah tersimpan:
  1. `p3ste_client.py:513-535` `find_employee` -> probe PPKA `save_checklist(..., ppka=test_ppka)`,
     dipicu tombol "Konfirmasi" NIPP PPKA saat NIPP belum ada di `known_ppka_cache.json`.
     Ini cocok dengan gejala "tampil di web app, kosong di mobile".
  2. `cli.py:666-671` unggah foto dokumentasi (tanpa `evaluation`, tanpa `order_confirmation`).
  3. `cli.py:1078` auto-fill butir (tanpa `evaluation`).
- Klien tidak pernah memakai `/checklist/done` (0 hasil grep). Finalisasi via `submit_date` ke
  `/checklist/save` (`app_gui.html:3119`) dan **terbukti bekerja**: 958520/958521 buatan app web
  (ada di `daily_schedule.json`) berstatus `wait kaur` dengan `result: 'baik'`.
- **Mekanisme final: `null` = save parsial yang menimpa save sebelumnya.** Klaim "draft tidak
  menyimpan evaluasi" juga salah: WO `process` buatan mobile 948748/948746/948744 berisi `baik`.
  Bukti silang WO buatan app web kita: 958520/958521 (`wait kaur`, ppka ada) = `baik`;
  959413, 948741, 948743 (`process`, ppka ada) = `null`. Artinya user mengisi evaluasi, lalu
  konfirmasi PPKA / unggah foto memanggil `save_checklist` tanpa `evaluation` sehingga nilai
  lama terhapus. Lima `null` lain (959579/959574/959571/959631/959629) milik `created_by: 69810`,
  tidak ada di `daily_schedule.json`, tanpa ppka dan tanpa tanggal `order_confirmation` ->
  draft mobile yang belum finalisasi, bukan dari app web kita.

Rencana: lihat `PLAN.md` (3 task) dan `PROGRESS.md`. Belum ada kode produksi diubah.

---

## 2026-12-01 - error BlobToImage upload foto & pulihkan initAssetPhotos (SELESAI)

Gejala/akar masalah:
- Refactor `applyActiveWODetailToUI` kehilangan pemanggilan `initAssetPhotos()` → `assetPhotosState`
  tidak di-reset saat pindah WO / setelah simpan.
- Mutasi `p.source = 'server'` tanpa `rawUrl` + fallback `p.url` relatif (`/api/photo-file?...`,
  `/api/proxy-image?...`) terkirim sebagai base64 image ke KAI → Imagick
  `no decode delegate for this image format '' @ error/blob.c/BlobToImage/481`.
- Tidak ada validasi image di `/api/save-checklist` (`web_server.py`).

Solusi:
- `app_gui.html`: kembalikan `initAssetPhotos();` di akhir `applyActiveWODetailToUI(hid)`.
- `app_gui.html`: `imagesPayload` prioritaskan `p.b64`, filter URL relatif, hitung `localCount`
  dari `p.source === 'local'`, hapus mutasi `source='server'` tanpa `rawUrl`.
- `web_server.py`: `/api/save-checklist` tolak URL relatif/data kosong dengan HTTP 400;
  decode base64 valid + `PIL.Image.open`, normalisasi non-JPEG ke JPEG sebelum kirim ke KAI.

Verifikasi:
- `python -m py_compile web_server.py` OK.
- Extract `<script>` → `node --check` OK; `initAssetPhotos()` dipanggil di `applyActiveWODetailToUI`.
- Uji validasi: JPEG valid diterima, base64 invalid/URL relatif ditolak.
- Perlu restart web server agar kode Python aktif.

---

## 2026-12-01 — gagal simpan foto (`BlobToImage` format kosong) + `initAssetPhotos` hilang (TAHAP A)

Gejala:
- Saat simpan DRAFT dengan 6 foto: `Gagal simpan: no decode delegate for this image format '' @ error/blob.c/BlobToImage/481` dari server KAI.

Akar masalah:
- Di `app_gui.html:1625-1626`, pemanggilan `initAssetPhotos();` hilang dari `applyActiveWODetailToUI(hid)` saat refactor cache WO, sehingga `assetPhotosState` tidak pernah di-reset/disinkronkan saat pindah WO maupun setelah simpan (`3141, 3144`).
- `saveChecklist` (`3129-3131`) mengubah `p.source = 'server'` tanpa mengisi `p.rawUrl`. Pada simpan ulang/pindah WO, `3097` (`p.rawUrl || p.url`) mengirim path relatif `/api/photo-file?path=...` (atau `/api/proxy-image?...`).
- `web_server.py:604-621` hanya menangani URL `http://`/`https://` dan data URL (`,`), lalu meloloskan string `/api/...` apa adanya sebagai base64 `image` ke API KAI (dan tidak memvalidasi image bytes), sehingga ImageMagick di KAI gagal mendecode blob.

Rencana: lihat `PLAN.md` (3 task) dan `PROGRESS.md`. Belum ada kode diubah.

---

## 2026-12-01 — jam reset 06:00, HTTP 500 filter tanpa tanggal, tombol Refresh WO (SELESAI)

Gejala/akar masalah:
- Cache hit `woDetailCache` hanya render tabel + summary + foto, melewati sinkronisasi DOM form
  (PPKA, Evaluasi, PNC, Jam/Tanggal) → kembali ke WO lama jam tertimpa `06:00` dari WO kosong.
- Query KAI tanpa tanggal 9–26s vs 2.5s dengan tanggal → `timeout=30` mudah ReadTimeout → HTTP 500.
- Parallel fetch halaman lanjutan tidak cek batas `total_from_kai`; 1 worker gagal menjatuhkan seluruh request.
- Error HTTP disembunyikan (`Server API HTTP 500` tanpa pesan asli).
- Kartu Daftar WO tidak punya tombol Refresh khusus.

Solusi:
- `app_gui.html`: ekstrak sinkronisasi form ke `applyActiveWODetailToUI(hid)`, dipanggil di cabang cache hit & miss;
  error HTTP menyertakan `data.message`.
- `p3ste_client.py`: `timeout=60` pada `/checklist` & worker paralel; `max_workers=2`;
  tiap future dibungkus try/except (gagal per-halaman tidak menjatuhkan seluruh request).
- `web_server.py`: `candidate_pages` dibatasi sesuai `total_from_kai` & halaman tersedia.
- `app_gui.html`: tombol `🔄 Refresh` di kartu Daftar WO → `refreshWOList()` (clear cache + `loadWOs(true)`,
  spin/disable, tanpa `init()`/reset form aktif).

Verifikasi:
- `python -m py_compile p3ste_client.py web_server.py` OK.
- Extract `<script>` → `node --check` OK.
- Perlu restart web server agar kode Python aktif.

---

## 2026-12-01 — jam reset ke 06:00 saat kembali ke WO + HTTP 500 filter tanggal kosong + refresh list WO (TAHAP A)

Gejala:
- Setelah Simpan WO A → buka WO B → kembali ke WO A, jam pekerjaan kembali ke `06:00` (bukan jam tersimpan).
- Klik Filter saat kolom tanggal kosong memunculkan `Gagal memuat WO: Server API HTTP 500`.
- Permintaan fitur: tombol Refresh khusus di kartu Daftar Lembar Perawatan (WO).

Akar masalah:
- `loadActiveWODetail` (`app_gui.html:1477-1484`) pada cabang cache hit `woDetailCache` hanya memanggil `renderTable()`, `updateWorkTimeSummary()`, dan `initAssetPhotos()` lalu `return`, sehingga blok sinkronisasi PPKA/Evaluasi/PNC/Jam (`1494-1640`) terlewati dan DOM tetap memakai jam WO sebelumnya (`06:00`).
- Endpoint `/checklist` KAI tanpa `tanggal_program` jauh lebih lambat (terukur 2.52s dengan tanggal vs 9.8–26.1s tanpa tanggal), sangat dekat dengan `timeout=30` (`p3ste_client.py:192, 438`). Selain itu `web_server.py:226-233` memanggil 4 halaman paralel tanpa cek `total_from_kai` dan `p3ste_client.py:202` tidak tahan error/timeout parsial, serta `app_gui.html:1312` menyembunyikan `data.message`.
- Kartu Daftar WO (`app_gui.html:74-79`) belum memiliki tombol refresh tersendiri (baru ada tombol refresh global `refreshData()` di header).

Rencana: lihat `PLAN.md` (4 task) dan `PROGRESS.md`. Belum ada kode diubah.

---

## 2026-12-01 — percepat load daftar & detail WO (SELESAI)

Gejala/akar masalah:
- `/api/wo-detail` memanggil `get_checklist_detail` + `get_content_checklist` berurutan.
- GUI selalu fetch ulang detail WO tiap klik (`loadActiveWODetail` tanpa cache).
- `/api/wos` dengan filter tipe mengambil hingga 5 halaman KAI secara sekuensial.
- Prefetch background 15 halaman membebani antrean request KAI (abort browser tidak menghentikan request Python).

Solusi:
- `p3ste_client.py`: helper `get_wo_detail_parallel()` (ThreadPoolExecutor 2 worker, session per-worker,
  401 → fallback `request_with_retry`), dipakai `/api/wo-detail`.
- `p3ste_client.py`: helper `get_daftar_perawatan_pages_parallel()` (ThreadPoolExecutor 4 worker);
  `web_server.py` `/api/wos` mengambil halaman pertama lebih dulu, lalu sisa `page+1..page+4` paralel
  bila filter aktif dan belum cukup `limit`, digabung berurutan.
- `app_gui.html`: `WO_PREFETCH_MAX_PAGES = 1`, prefetch hanya `startPage + 1`.
- `app_gui.html`: `woDetailCache` Map in-memory TTL 3 menit di `loadActiveWODetail(hid, forceRefresh)`;
  di-clear saat ganti akun; force-refresh setelah save dan tombol Refresh.

Verifikasi:
- `python -m py_compile p3ste_client.py web_server.py` OK.
- Extract blok `<script>` → `node --check` OK.
- Catatan: latensi `api.kai.id` tidak dapat dipercepat dari lokal; perubahan hanya paralleling & cache.
- Perlu restart web server agar kode Python baru aktif.

---

## 2026-12-01 — optimasi kecepatan load daftar & detail WO P3STE (TAHAP A)

Gejala:
- Load daftar WO dan pembukaan detail WO dari server P3STE terasa lambat.

Akar masalah:
- `/api/wo-detail` (`web_server.py:254-255`) memanggil `get_checklist_detail(hid)` dan `get_content_checklist(hid)` secara sekuensial (2× waktu tunggu KAI).
- `loadActiveWODetail(hid)` (`app_gui.html:1470-1478`) tidak punya cache, sehingga klik bolak-balik antar WO selalu fetch ulang ke KAI.
- `/api/wos` (`web_server.py:193-232`) melakukan loop sekuensial hingga 5 halaman saat filter tipe aktif.
- `prefetchRemainingWOPages` (`app_gui.html:1128, 1335-1369`) mem-prefetch hingga 15 halaman di belakang layar yang memicu antrean request ke `api.kai.id`.

Rencana: lihat `PLAN.md` (4 task) dan `PROGRESS.md`. Belum ada kode diubah.

---

## 2026-12-01 — error 500 `/api/export-excel` (`UnboundLocalError` `io`) (SELESAI)

Gejala:
- `GET /api/export-excel?hid=958517` balas HTTP 500:
  `cannot access local variable 'io' where it is not associated with a value`.

Akar masalah:
- Commit `4d171f8` menambah `import io` di level modul (`web_server.py:3`) untuk export in-memory.
- Cabang `/api/scan-photos` di dalam `do_GET` (`web_server.py:325`) masih punya `import io` lokal.
- Di Python, `import` lokal menjadikan `io` variabel lokal untuk seluruh scope `do_GET`,
  sehingga cabang `/api/export-excel` (`289`) mengakses `io` sebelum terinisialisasi → UnboundLocalError.

Solusi (`web_server.py` saja):
- Hapus `import io` lokal di baris 325; `/api/export-excel` (289) dan `/api/scan-photos` (330)
  memakai `io` dari level modul (baris 3).

Verifikasi:
- `python -m py_compile web_server.py` OK.
- `rg "\bio\b" web_server.py` → hanya baris 3 (`import io`), 289 (`io.BytesIO()`), 330 (`io.BytesIO()`).
- Proses server lama tidak auto-reload: perlu restart `python web_server.py` agar patch aktif di port 8765.

---

## 2026-12-01 — gagal export checklist (`UnboundLocalError` `io`) (TAHAP A)

Gejala:
- Request `GET /api/export-excel?hid=958517&title=...` (Aset PTLS Perawatan maupun WO lain) gagal dengan HTTP 500: `cannot access local variable 'io' where it is not associated with a value`.

Akar masalah:
- Di `web_server.py`, `import io` ditambahkan di level modul (baris `3`) dan dipakai di `/api/export-excel` (baris `289`) dalam `do_GET`, namun di dalam fungsi `do_GET` yang sama masih ada `import io` lokal pada cabang `/api/scan-photos` (baris `325`). Python menganggap `io` variabel lokal di seluruh `do_GET`, sehingga baris `289` melempar `UnboundLocalError`.

Rencana: lihat `PLAN.md` (2 task) dan `PROGRESS.md`. Belum ada kode diubah.

---

## 2026-12-01 — duplikasi file export checklist di folder repo (SELESAI)

Gejala:
- Setiap unduh checklist dari GUI (`GET /api/export-excel`) meninggalkan file
  `WO_<hid>_form_checklist.xlsx` permanen di root repo (36 file menumpuk).

Akar masalah:
- `web_server.py:288-296` menulis export ke `Path("WO_<hid>_form_checklist.xlsx").resolve()`
  lalu `self.wfile.write(out_path.read_bytes())` tanpa menghapus file.

Solusi (`web_server.py` saja; `checklist_form.py` dan `cli.py` tidak diubah):
- Tambah `import io`; handler `/api/export-excel` memakai `buf = io.BytesIO()` sebagai
  target `checklist_form.export_to_excel(hid, title, flat, buf)` dan mengirim
  `buf.getvalue()` langsung sebagai attachment. Header Content-Type/Content-Disposition
  tetap identik. CLI (`cli.py:495-504`) tetap bisa menyimpan file lokal.

Verifikasi:
- `python -m py_compile web_server.py` OK.
- Uji in-memory `checklist_form.export_to_excel(..., io.BytesIO())`: 5525 bytes,
  magic `PK` (ZIP/XLSX valid), tanpa file baru di repo.
- Pembersihan 36 file lama tidak otomatis (menunggu keputusan user).
- Catatan luar cakupan: `/api/import-excel` masih menulis `_temp_<filename>` ke repo
  sebelum `os.remove` (tidak diubah).

---

## 2026-12-01 — export checklist menduplikat file ke folder repo (TAHAP A)

Gejala:
- Setiap export/download form checklist Excel dari GUI membuat salinan file `WO_<hid>_form_checklist.xlsx` di root folder repo (saat ini menumpuk 36 file).

Akar masalah:
- Handler `GET /api/export-excel` di `web_server.py:279-298` membuat path `out_path = Path(f"WO_{hid}_form_checklist.xlsx").resolve()` (baris `288`) di CWD repo, menyimpannya ke disk via `checklist_form.export_to_excel(...)` (`checklist_form.py:267`), lalu mengirim `out_path.read_bytes()` (baris `296`) ke browser tanpa pernah menghapus `out_path`.

Rencana: lihat `PLAN.md` (2 task) dan `PROGRESS.md`. Belum ada kode diubah.

---

## 2026-11-21 — jam berubah saat Simpan + auto-lanjut jam (SELESAI)

Gejala:
- Jam mulai/estimasi selesai berubah sendiri setelah klik Simpan (draft/final).
- WO yang belum diisi tidak auto-lanjut jam dari WO sebelumnya.

Akar masalah:
- Writeback setelah re-fetch di `app_gui.html:1577-1595`: OC pertama non-kronologis, OC objek, ISO format, `parseInt(...) || 7` (jam 00 falsy), substring membuang detik.
- Default jam 07:00; fallback submit_date 07:15:00.

Solusi (file `app_gui.html` saja):
- Helper `normalizeWorkDateTime()` mendukung `YYYY-MM-DD HH:MM:SS` dan ISO (`T`/`Z`).
- `order_confirmation` objek -> array; pilih OC paling awal.
- `parseInt` diganti `Number.isNaN` + default 6; default input/fallback 06:00; submit_date fallback 06:15:00.
- Save final menulis `localStorage['p3ste_last_end_<nipp>'] = lastEndTime`; draft tidak menulis.
- Auto-lanjut +1 menit hanya untuk WO `status_checklist === 'new'` tanpa OC; tanpa riwayat -> 06:00.
- `activeDetail.status_checklist` dipakai sebagai penanda WO kosong.

Verifikasi:
- `node --check` blok `<script>` exit 0.
- Logika: WO A final 06:00-06:45 -> WO B (new) jam mulai 06:46; WO A dibuka ulang tetap 06:00.
- `00:30` tidak dinormalisasi ke 07:00.

Catatan: CLI default tetap 07:00 (tidak diubah) agar diff kecil.

---

## 2026-11-21 — jam berubah setelah klik Simpan + rencana auto-lanjut jam (TAHAP A)

Gejala:
- Jam mulai / estimasi selesai berubah setelah klik Simpan (draft maupun final).
- Permintaan fitur: WO yang belum diisi otomatis mulai = jam selesai WO terakhir disimpan + 1 detik.

Akar masalah (bukti, 3 sub-agent):
- Server tidak mengubah jam: `web_server.py:615-628` dan `p3ste_client.py:538-549` meneruskan `order_confirmation`/`submit_date` verbatim. Satu-satunya fallback `datetime.now()` (`p3ste_client.py:474-479`) saat OC kosong.
- Perubahan terjadi di GUI setelah re-fetch: `app_gui.html:3091-3095` → `1470-1477` → `1577-1595` menimpa `#work-start-time` dengan `firstOc.actual_start_date`.
  - `find(oc => oc.actual_start_date)` ambil baris pertama non-null, bukan yang paling awal.
  - `1591-1593` juga menimpa `#work-duration-min` dengan `firstOc.waktu_pekerjaan` → estimasi selesai `2101` ikut bergeser.
- Bug tambahan: `2043` `parseInt(hour) || 7` (jam `00:xx` → `07:00`); `2053`/`2060` detik dipaksa `:00`; `1582-1586` gagal parse format ISO (`T`/`Z`); `1578` blok dilewati bila `order_confirmation` berbentuk objek (bukan array).
- Fitur auto-lanjut: `selectWO` (`1431-1440`) tidak reset `#work-start-time`; prefill hanya untuk WO yang punya OC. Belum ada penyimpanan "jam selesai terakhir" (`localStorage` dipakai untuk WO pages/PPKA/kegiatan/PNC/akun saja). Penanda kosong yang andal: `status_checklist === 'new'` — draft sudah punya OC dan sudah menulis `daily_schedule.json`.

Keputusan user (2026-11-21): jeda auto-lanjut **+1 menit**, acuan **WO final terakhir disimpan**, default jam mulai WO kosong **06:00**.

Rencana: lihat `PLAN.md` (6 task) dan `PROGRESS.md`. Belum ada kode diubah.

---

## 2026-11-20 — login "Failed to fetch" (server lokal + KAI lambat) (SELESAI)

Gejala:
- Klik akun (NIPP 72347) di GUI -> log "Beralih ke akun..." lalu "[!] Error: Failed to fetch".
- Server lokal hidup (`GET /api/status` -> 200); bukan server mati.

Akar masalah (bukti langsung, 2026-11-20 malam):
- KAI sangat lambat: `GET https://api.kai.id/p3ste/get-banner` connect 0,07s, total 25,7s.
- `client.login()` memakai `timeout=15` (`p3ste_client.py:194`) -> `requests` Timeout/ConnectionError.
- Tidak ada penangan exception di `/api/accounts/switch` (`web_server.py:490`), `/api/login`, `/api/accounts/save`; `do_POST` tidak punya try/except global.
- Exception -> `BaseHTTPRequestHandler` menutup koneksi tanpa respons -> browser "Failed to fetch".
  Tereproduksi: `curl -X POST /api/accounts/switch` -> exit 52 "Empty reply from server".

Solusi:
- Task 1: `p3ste_client.py` `login()` dibungkus try/except -> `(False, "KAI tidak merespons (timeout/koneksi): ...")`; timeout 15->30s.
- Task 2: `web_server.py` `do_POST` dibungkus try/except global -> JSON 500 terbaca GUI.
- Task 3: reproduksi ulang setelah restart server harus balas JSON 500 pesan jelas (bukan empty reply).
- Task 4: Tahap C + commit.

Verifikasi:
- `python -m py_compile p3ste_client.py` OK.
- `python -m py_compile web_server.py` OK.
- Server harus direstart oleh user agar kode baru aktif; login sukses baru terjadi saat KAI pulih.

Catatan: perubahan plan foto (app_gui.html, web_server.py) tetap uncommitted sebelumnya; ikut commit terpisah.

---

## 2026-11-20 — login web app "Failed to fetch" (TAHAP A)

Gejala:
- Klik akun (NIPP 72347) → log "Beralih ke akun NIPP: 72347 ..." lalu
  "[!] Error: Failed to fetch". Server lokal tetap hidup (`/api/status` 200).

Akar masalah (bukti langsung):
- KAI sangat lambat: `GET /p3ste/get-banner` connect 0,07s tapi total 25,7s.
- `client.login()` (`p3ste_client.py:194`, timeout=15, tanpa try/except) melempar
  exception saat KAI >15s / koneksi reset / error transport.
- `/api/accounts/switch` (`web_server.py:490`), `/api/login` (`:478`),
  `/api/accounts/save` (`:525`) memanggil `client.login` tanpa try/except;
  `do_POST` juga tanpa guard global → koneksi ditutup tanpa respons.
- Tereproduksi: `curl -X POST /api/accounts/switch` → exit 52 "Empty reply from
  server" — mekanisme persis "Failed to fetch" di browser.
- Bukan penyebab: hasil plan foto (diff hanya `web_server.py:596-598` jalur
  save-checklist, tidak menyentuh login).

Rencana: 4 task di `PLAN.md` — try/except di `login()` (+timeout 30s), guard
global `do_POST`, reproduksi ulang, Tahap C (commit plan foto terpisah).
Menunggu konfirmasi user.


## 2026-11-20 — foto terunggah di web app tidak tersimpan ke server (SELESAI)

Gejala:
- WO 3813/KP.401/XI/D.1/OSV/2026 (HID 947196): 3 foto diunggah di web app, tidak muncul
  di app mobile. GUI menampilkan "3 Foto Lokal / Tersimpan di Server: 0 Foto".

Akar masalah (3 subagent + bukti `GET /api/wo-detail`):
- `image_kegiatan` server = 0, tapi `order_confirmation` (18:00-18:15, INB10529) dan
  status `process` tersimpan → request simpan sukses, payload foto-nya kosong.
- Filter mode-mismatch `app_gui.html:3046`: foto lokal tanpa `slotFuncloc`
  (picker ~2565, folder ~2639); mode `global` saat simpan membuang foto ber-funcloc
  riil → `imagesPayload` = 0. GUI hanya menandai foto "tersimpan" bila
  `imagesPayload.length > 0` (3074-3089) → cocok dengan gejala.
- KAI tidak bersalah: 3 foto `funcloc: null` WO 947188 (3811, seri sama)
  tersimpan → KAI menerima null-funcloc.
- Kebocoran sekunder: `web_server.py:596-604` re-fetch non-200 meloloskan URL sebagai
  `image` (KAI butuh base64) — foto pasti dibuang.

Solusi (`app_gui.html` + `web_server.py`; `p3ste_client.py`/`cli.py` tidak disentuh):
- Task 1: `imagesPayload` dibangun tanpa filter pembuang; funcloc diremap:
  mode `global` ATAU funcloc `'GLOBAL'`/kosong → `null`; selain itu funcloc riil
  (`p.funcloc || p.slotFuncloc`). Ditambah log jumlah foto terkirim.
- Task 2: re-fetch URL foto non-200 → `continue` (skip), tidak meloloskan URL sebagai `image`.
- Task 3: laporan jujur pasca-simpan — alert peringatan bila 0 foto dikirim padahal
  ada foto lokal; status sukses tidak lagi menutupi kegagalan.
- Task 4: uji non-invasif — 3 foto dummy → 3 entri payload, semua funcloc null (global mode).

Verifikasi:
- Extract blok `<script>` tunggal → `node --check` exit 0.
- `python -m py_compile web_server.py` exit 0.
- Simulasi node: 3 foto dummy → 3 entri, funcloc benar (null) → lulus.
- Kirim nyata ke KAI hanya atas izin user dengan WO target jelas (belum dilakukan).

Catatan: `slotFuncloc` masih tidak diset di picker/folder; remap menangani via `p.funcloc`.
Foto yang ditambah di kartu per-aset dengan funcloc riil tetap terkirim dengan funcloc riil
pada mode `per_asset`.

---

## 2026-11-20 — waktu pekerjaan diminta ikut jumlah FUNCLOC, bukan jumlah foto (SELESAI)

Permintaan:
- Sistem waktu pekerjaan tidak boleh mengikuti jumlah foto, melainkan jumlah FUNCLOC.

Gejala (dikonfirmasi user):
- WO selain SERAT OPTIK, AXC, SINYAL, WESEL (contoh: PDSE) hanya mendapat 1 slot waktu
  padahal detail WO punya banyak funcloc (PDSE BOO = 7 funcloc).

Akar masalah (3 subagent + verifikasi kode):
- `app_gui.html:1993-2007` `getUniqueFunclocs()` hanya membaca `currentItems[].funcloc`.
  Item WO global (PDSE dll.) `funcloc: null` → fallback `'ASET-1'` → `calculateWorkSchedule()`
  menghasilkan 1 slot. Daftar funcloc lengkap sudah ada di `activeDetail.funcloc`
  (dari `/api/wo-detail`, `web_server.py:247-260`) dan dipakai `getActiveAssetList()`
  untuk foto (baris 2214-2234), tapi tidak oleh jadwal waktu.
- CLI sudah benar: `cli.py:160-171` prioritaskan `raw_funclocs` dari `get_checklist_detail`.
- Foto tidak memengaruhi waktu di jalur mana pun (tidak ada `foto_count`).

Rencana: tambah fallback `activeDetail.funcloc` di `getUniqueFunclocs()` (1 file,
`app_gui.html`), cek manual GUI oleh user, lalu Tahap C.

Eksekusi (update):
- Task 1 (fallback `getUniqueFunclocs()`) dieksekusi agent lain, benar. Uji WO 3811:
  `GET /api/wo-detail?hid=3811` → `detail.funcloc` = 5 funcloc, `items` = [].
- Sisa bug tampilan ditemukan: `updateWorkTimeSummary()` baris 2076 memaksa
  `assetCount = 0` saat `currentItems` kosong, baris 2098/2106 menampilkan
  fallback `|| 1` → "15 Menit (1 Aset)". Payload simpan sudah benar (5 slot dari
  `calculateWorkSchedule`); murni tampilan.
- Task 1B (revisi): perbaiki 2076/2098/2106. Menunggu agent eksekutor.

Update kedua (WO uji dikoreksi user):
- WO yang benar = 3811/KP.401/XI/D.1/OSV/2026 (PDSE BOGOR), **Header ID 947188**
  (bukan hid 3811). Task 1 & 1B dieksekusi agent lain dan terverifikasi benar,
  TAPI belum memadai untuk WO PDSE.
- Bukti `GET /api/wo-detail?hid=947188`: `detail.funcloc` = 4 funcloc
  (INB10512/10513/10546/10547), `order_confirmation` server KAI = 4 baris,
  `items` = 39 butir SEMUA berlabel funcloc pertama (INB10512).
- Akar masalah final: `checklist_form.py:30-39` mewariskan `funcloc_list[0]` ke semua
  item tanpa funcloc (konten KAI PDSE diorganisir per kategori, bukan per aset) →
  `getUniqueFunclocs()` dari item menghasilkan 1 aset; fallback Task 1 tidak jalan
  karena daftar item tidak kosong.
- Task 1C (revisi 3): balik prioritas `getUniqueFunclocs()` — `activeDetail.funcloc`
  jadi sumber utama, item jadi fallback. DIEKSEKUSI & DIVERIFIKASI (WO 947188).

Solusi (file `app_gui.html` saja; `p3ste_client.py`, `cli.py`, `web_server.py`, `checklist_form.py` tidak diubah):
- Task 1: `getUniqueFunclocs()` fallback ke `activeDetail.funcloc` saat daftar item kosong.
- Task 1B: `updateWorkTimeSummary()` — `assetCount = funclocs.length`; `totalMinutes = assetCount * durVal`;
  tampilan `${totalMinutes} Menit (${assetCount} Aset)` (hapus `|| 1`).
- Task 1C: prioritas dibalik — `activeDetail.funcloc` (daftar resmi server KAI) jadi sumber UTAMA;
  `currentItems[].funcloc` hanya fallback; `'ASET-1'` fallback terakhir. Alasan: item WO PDSE
  semuanya berlabel funcloc pertama karena `checklist_form.py:30-39` mewariskan
  `funcloc_list[0]` ke item tanpa funcloc (konten KAI PDSE per kategori, bukan per aset).

Verifikasi:
- Extract blok `<script>` tunggal dari `app_gui.html` → `node --check` exit 0.
- WO 947188 (PDSE BOGOR, hid 947188): detail.funcloc = 4 funcloc (INB10512/10513/10546/10547),
  order_confirmation server KAI = 4 baris → GUI (setelah F5) menampilkan badge "4 Aset",
  "60 Menit (4 Aset)", range 07:00-08:03. Payload simpan tetap 4 slot dari `calculateWorkSchedule()`.
- Regresi: WO Wesel/AXC (928664, 941543, 936790) tampil per aset, tidak berubah.
- CLI tidak disentuh: `cli.py:160-171` memakai `raw_funclocs` dari detail WO → 947188 = 4 slot.

Catatan potensi isu terpisah (tidak ditangani): label `funcloc` pada `checklist_items`
payload simpan mengikuti warisan `funcloc_list[0]` di `checklist_form.py:30-39`; di luar lingkup
permintaan ini (waktu pekerjaan sudah benar via `activeDetail.funcloc`).

## 2026-11-19 - evaluasi web app tidak muncul di P3STE mobile (PENDING)

> **Dikoreksi 2026-12-01:** hipotesis `tipe_form: 2` di bawah **terbantah**. HID 941543 sekarang
> berisi `result: 'baik'`. Sebab sebenarnya: `save_checklist` dipanggil tanpa `evaluation` di
> `find_employee` (probe PPKA) dan `cli.py`, sehingga simpan parsial menghapus evaluasi.
> Lihat entri terbaru di atas.

Status: ditunda user. Uji 4 varian payload di HID 941543 (`tipe_form`, `"Baik"`, objek `evaluation`, `tipe_kegiatan: 1`): semua `200 Success`, `result` tetap `null`. Data lain utuh. Lanjut bila payload asli app mobile tersedia. Sementara: isi evaluasi via mobile. `app_gui.html:1541` log peringatan bila evaluasi hanya dari cache lokal.

Gejala:
- HID 941543 (Perawatan Wesel Elektrik, diisi web app): evaluasi tampil di web app, kosong di mobile.
- HID 941551 (Perawatan Catu Daya, diisi mobile): evaluasi tampil normal.

Akar masalah:
- Server KAI menyimpan `result/change_component/identification_problem/plan_problem = null` untuk 941543. PPKA, PNC, foto dari payload yang sama tersimpan.
- Web app menampilkan evaluasi dari `localStorage`, bukan dari server.
- Beda: 941543 `tipe_form: 2`, 941551 `tipe_form: 1`. Klien tidak mengirim `tipe_form`. Dugaan, belum terbukti.

## 2026-11-19 — daftar WO kosong di akun tertentu (selesai)

Gejala:
- Filter BARU + PERAWATAN aktif, daftar menampilkan "Tidak ada Perawatan dengan criteria ini.", penghitung 0 WO, status cache "Cache siap".
- Hanya pada akun tertentu dan tidak konsisten.

Akar masalah:
- `/api/wos` membalas `HTTP 200 {"status": 401, "message": "Unauthenticated response."}`. `.env` tidak ada, sehingga `request_with_retry` tidak punya kredensial fallback; `ensure_active_account_login` hanya cek ada-tidaknya token.
- Frontend menganggap `res.ok` cukup, lalu `data.content?.data || []` menghasilkan daftar kosong. Hasil kosong ditulis ke cache 3 menit dengan status "Cache siap".
- Filter tipe diterapkan setelah paginasi 25 baris; halaman 25 PEMERIKSAAN + 0 PERAWATAN tampil kosong.
- `switchAccount` tidak bersihkan cache. `init()` menembak `loadWOs()` sebelum `loadAccountsList()` selesai.

Solusi:
- 8 task di `PLAN.md`, semuanya eksekusi:
  1. `session_chosen` flag + `/api/status` report jujur + set saat login.
  2. `/api/wos` balas HTTP 401 jika KAI balik 401 atau tanpa `content`.
  3. Edit akun: password kosong pakai tersimpan.
  4. Boot: `loggedInUserNipp = null`, header "Belum login", render gerbang login.
  5. Klik akun: hapus early-return NIPP sama, `clearWOCacheForAccount()`, reset filter, `loadWOs()`.
  6. `fetchWOPageFromServer`: tangkap 401, set `sessionChosen = false`, buka dropdown, lempar error.
  7. Label header + menu kelola akun + guard `refreshData`.
  8. `/api/wos` loop halaman KAI (maks 5) sampai terkumpul `limit` item lolos filter tipe.

Verifikasi:
- `python -m py_compile` web_server.py + p3ste_client.py → OK.
- `node --check` blok `<script>` → OK.
- Semua task `[x]`.

Hasil:
- Sesi kosong saat boot; user pilih akun dulu (dropdown, lengkap tambah/edit/hapus).
- 401 ditangani jujur (dropdown muncul, pesan "Sesi berakhir").
- Cache tidak menelan 401 palsu.
- Filter tipe akurat (loop KAI, bukan potong setelah paginasi).
- Ganti akun bersihkan state.

File diubah: `web_server.py`, `app_gui.html`.

## 2026-11-19 — akun dan WO tidak termuat (selesai)

Gejala:
- Filter BARU + PERAWATAN aktif, daftar menampilkan "Tidak ada Perawatan dengan criteria ini.", penghitung 0 WO, status cache justru "Cache siap".
- Hanya pada akun tertentu dan tidak konsisten.

Akar masalah:
- `/api/wos` membalas `HTTP 200 {"status": 401, "message": "Unauthenticated response."}`. `.env` tidak ada, sehingga `request_with_retry` tidak punya kredensial fallback (`p3ste_client.py:127-134`); `ensure_active_account_login` juga hanya cek ada/tidaknya token dan kecocokan NIPP, bukan validitas token (`web_server.py:63-65`).
- Frontend menganggap `res.ok` cukup, lalu `data.content?.data || []` menghasilkan daftar kosong (`app_gui.html:1254-1258`). Hasil kosong ditulis ke cache dengan timestamp baru (`:1280-1281`) dan dihidangkan selama TTL 3 menit (`:1090`), berstatus "Cache siap" (`:1288`, `:1319`).
- Filter tipe diterapkan setelah paginasi 25 baris (`web_server.py:182-192`, lalu disaring ulang di `app_gui.html:1260-1268`); halaman berisi 25 PEMERIKSAAN + 0 PERAWATAN tampil kosong walau total besar. Isi halaman 1 berbeda tiap akun, jadi kosongnya menempel di akun tertentu.
- `switchAccount` tidak memanggil `clearWOCacheForAccount()` dan tidak mereset filter/halaman (`app_gui.html:844-851`).
- `init()` menembak `loadWOs()` paralel sebelum `loadAccountsList()` selesai (`app_gui.html:733-736`), sehingga kunci cache NIPP bisa berasal dari localStorage yang basi.

Bukan penyebab: `/api/accounts` (200, 3 akun, `active_nipp` 72347) dan `accounts.json` utuh.

Rencana: boot tanpa akun, gerbang login berisi akun tersimpan (tambah/edit/hapus), klik akun = login ulang; sesi mati tampil sebagai pesan, bukan daftar kosong; filter tipe dipindah sebelum paginasi. 8 task di `PLAN.md`. Dieksekusi.

Solusi: belum.

## 2026-11-19 — akun dan WO tidak termuat (selesai)

Gejala:
- `localhost:8765` tetap menampilkan "Memuat Akun...", "Memuat data teknisi...", "Memuat data Work Order...".
- Log bawah hanya teks HTML statis, tanpa baris ber-timestamp dari `log()`.

Akar masalah:
- `app_gui.html` baris 2422–2425 sisa duplikat di luar fungsi, setelah ringkasan foto yang sudah ditutup di baris 2416–2421.
- `node --check` pada blok `<script>`: `SyntaxError: Invalid or unexpected token`. Satu script; parse gagal, `init()` tidak jalan, `/api/accounts` tidak pernah dipanggil.
- Bukan penyebab: `/api/accounts` (`web_server.py` ~154–169) dan `accounts.json` (ada, `active_nipp` terisi).

Rencana: hapus baris 2422–2425, lalu `node --check` ulang.

Solusi:
- `app_gui.html` 2422–2425 dihapus. Fungsi ringkasan foto kini ditutup tepat setelah `}` `}` di 2420–2421, lalu langsung ke blok DRAG AND DROP.
- Tidak ada perubahan lain. Tidak ada perubahan Python.

Verifikasi:
- `node --check` pada blok `<script>`: exit 0.
- `Tersimpan di Server` tinggal 1 kemunculan.
- Server hidup (`/api/status` → `logged_in: true`, user DIKA ARMANSYAH). `/api/accounts` → status 200, 3 akun, `active_nipp` 72347.
- Cek visual di browser belum dijalankan; butuh reload `http://localhost:8765` (Ctrl+F5 bila cache).

File diubah: `app_gui.html`.

---

## 2026-11-17 — foto global vs per-aset (selesai)

Permintaan:
- WO yang di server hanya punya 3 foto `funcloc: null` (Catu Daya, Telekomunikasi) tidak boleh dipaksa menjadi N×3 slot. WO wesel/sinyal tetap per aset.

Bukti:
- Multi-aset: `#928664` wesel, `#936790` axle — N funcloc, N×3 foto, `funcloc` terisi.
- Global: `#939945` catu daya, `#939949` telekomunikasi — banyak funcloc, hanya 3 foto, `funcloc: null`.
- Pemeriksaan: `#936817`, `#935522` — `progress` 0/1/2, bukan 0/50/100.
- Kode lama `renderAssetPhotoGrid()` selalu 1 kartu per funcloc; `funcloc === null` dijatuhkan ke aset pertama. `cli.py` selalu loop `unique_fl`.

Solusi:
- `app_gui.html` ~2125–2140: `photoUploadMode` + `detectDefaultPhotoMode()`. Keyword global: CATU DAYA, TELEKOMUNIKASI, SERAT OPTIK, RUANG RELAY, CATUDAYA. Foto server `funcloc` kosong atau ≤3 → `global`; selain itu aset >1 → `per_asset`.
- `app_gui.html` ~2154, ~2252: render 1 kartu `GLOBAL` atau N kartu; statistik global 3 slot, bukan N×3.
- `app_gui.html` ~2198, ~2985: muat key `GLOBAL_*`; simpan `funcloc: null` (JSON null, bukan string `"null"`).
- `cli.py` ~587–614: menu `[3] Upload 1 Baris Foto Global`, payload `funcloc: None`.

Verifikasi: regresi unit test saat itu lulus. Cek manual `#939945` = 3 slot, `#928664` = per aset. Port `8765`.

File diubah: `app_gui.html`, `cli.py`.
