# PLAN.md — Foto per aset tidak terganti saat menerapkan folder

Status: Selesai. Tahap B dikerjakan subagent `ds/deepseek-v4.1-flash` (thinking `low`); hasil verifikasi di `PROGRESS.md`.

## Goal

- `Terapkan Folder` mengganti foto slot 0/50/100 dengan berkas terbaru, baik path sama maupun berbeda. Kisi foto, penampil foto, dan data siap unggah memakai foto baru.
- `Sama dgn Aset 1` dan `Samakan Folder ke Semua` memakai path yang sedang terlihat di input Aset 1. Folder parsial hanya mengganti slot yang ditemukan; slot lain dipertahankan.

## Akar Masalah & Bukti

Kasus gambar: WO HID `971512`, `AXL11574` (AXLE COUNTER ZP 13 MSG), tiga slot lokal **Siap Unggah**, nol foto cloud. Path target:

```text
D:\02. Sintelis\UPT Resor Sintelis 1.21 Bogor\Server\IMO\2026\10. OKTOBER\New folder\04_edited_photos\ZP 13 MSG
```

1. **Path sama: preview bisa tertahan cache.** `app_gui.html:2750–2772` sudah menimpa state slot, termasuk `b64`, setelah scan sukses. Kisi (`:2544–2545`) dan viewer (`:2819–2828`) membaca `url`, sedangkan payload (`:3163–3171`) membaca `b64`. `web_server.py:379–388,430–436` memberi URL yang hanya bergantung pada path dan mengizinkan cache publik selama 3.600 detik. Uji GET lokal pada salinan: timpa `0.jpg`, scan ulang; `b64` berubah, URL tetap sama. GET ke folder target mengembalikan HTTP 200 dan tiga file `0.jpg`, `50.jpg`, `100.jpg`; foto mengembalikan `Cache-Control: public, max-age=3600`. Varian `*.clean.jpg` tidak dipilih ketika trio nama standar tersedia (`cli.py:28–42`).
2. **Path berbeda pada tombol salin/samakan: input baru kalah dari state lama.** `app_gui.html:2782–2810` mendahulukan `assetFolderPaths[firstFl]` dan menulis ulang input sebelum scan. Eksekusi fungsi aktual dengan stub DOM: input `folder-baru`, state `folder-lama`; kedua tombol memindai `folder-lama`. Sebaliknya, GET langsung ke folder berbeda yang lengkap menghasilkan URL dan `b64` baru; gagal ganti lewat `Terapkan Folder` pada folder lengkap berbeda belum terulang di uji ini.
3. **Folder parsial: nama standar bisa diabaikan.** `cli.py:28–55,67–86` baru mengembalikan hasil langsung jika ketiga nama standar tersedia. Kalau tidak lengkap, hasil langsung tidak dipakai di fallback. Uji GET folder berbeda yang hanya berisi `0.jpg`: tidak ada slot terdeteksi untuk `AXL11574`; UI mempertahankan seluruh foto lama (`app_gui.html:2754–2758`).

## Task berurutan — Tahap B oleh subagent

1. **Perbaiki penerapan folder dan preview** — `app_gui.html:2284–2285,2735–2811`. Scan ulang tanpa cache dan beri URL preview versi baru pada setiap penerapan berhasil, atau gunakan isi foto langsung dari respons jika tipe gambar fallback tetap benar. Kisi dan viewer memakai URL dari state yang sama. Pakai input aktif Aset 1 lebih dahulu pada kedua tombol; input kosong menampilkan pesan, bukan memakai path lama. Abaikan respons scan lama jika scan lebih baru untuk aset sama sudah dimulai atau state foto WO sudah diinisialisasi ulang. Verifikasi dengan `node --check` pada blok `<script>` dan satu cek regresi runnable untuk path sama, path berbeda, salin/samakan, dan respons lama.
2. **Kenali foto standar dari folder parsial** — `cli.py:18–86`. Pertahankan pencocokan `.jpg`, `.jpeg`, `.png` dan fallback nama berlabel aset untuk slot yang belum ditemukan. Nama standar yang ada harus tetap menang untuk slotnya. Verifikasi `python -m py_compile cli.py`, lalu uji trio lengkap, hanya `0.jpg`, campuran nama standar/berlabel, dan folder kosong dengan fixture sementara.
3. **Verifikasi alur lokal** — `app_gui.html:2520–2545,2735–2828,3163–3171`; `web_server.py:342–406`. Jalankan ulang cek regresi, `node --check`, `python -m py_compile cli.py`, `git diff --check`. Ulangi scan path target `AXL11574` dan scan path sama/berbeda pada salinan sementara dengan kode terbaru; bila server aktif masih menjalankan kode lama, pakai server uji terisolasi tanpa login KAI. Pastikan foto ditemukan mengganti slot yang benar, foto tak ditemukan tetap ada, dan `b64` terbaru masuk ke payload tanpa mengirimnya. Catat hasil di `PROGRESS.md`.

## Mitigasi Risiko

- Pertahankan slot yang tidak masuk hasil scan, termasuk foto lokal/cloud yang sudah ada. Folder kosong/tidak valid tetap memberi pesan. Cek foto dengan salinan sementara; folder sumber tidak diubah.
- Verifikasi hanya lokal; jangan simpan/finalisasi ke KAI, ubah kredensial, atau deploy. `daily_schedule.json` sudah berubah sebelum pekerjaan dan harus dipertahankan.
- Tahap C: planner lengkapi entri `vault/Changelog_dan_Bugfix.md` dan `vault/Dashboard.md` setelah semua task lulus. Teruskan `temuan.md` ke user dan planner jika subagent membuatnya.
