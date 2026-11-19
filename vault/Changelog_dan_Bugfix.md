# Changelog dan Bugfix

Log agen. Entri terbaru di atas. Tahap A = gejala + akar masalah. Tahap C = solusi + verifikasi pada entri yang sama.

## 2026-11-19 — evaluasi web app tidak muncul di P3STE mobile (PENDING)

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
