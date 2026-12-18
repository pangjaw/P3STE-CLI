# P3-STE API Specification & Reverse Engineering Reference

Dokumentasi spesifikasi lengkap REST API backend PT Kereta Api Indonesia (Persero) untuk modul P3-STE (Pemeliharaan dan Pemeriksaan Sarana & Prasarana Sinyal Telekomunikasi dan Listrik).

---

## 1. Konfigurasi Dasar

- **Base URL API**: `https://api.kai.id/p3ste`
- **Default Headers**:
  ```http
  Accept: application/json
  Content-Type: application/json
  User-Agent: okhttp/4.9.2
  ```
- **Authentication**: JWT Bearer Token pada header `Authorization: Bearer <token>`.

---

## 2. Autentikasi (`/auth/login`)

- **Method**: `POST`
- **Endpoint**: `https://api.kai.id/p3ste/auth/login`
- **Request Body**:
  ```json
  {
    "username": "72347",
    "password": "your_password"
  }
  ```
- **Response Success (200 OK)**:
  ```json
  {
    "status": 200,
    "message": "Login berhasil",
    "data": {
      "token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...",
      "user": {
        "id": 1234,
        "nipp": "72347",
        "name": "DIKA ARMANSYAH",
        "position": "Pelaksana Teknis Sintelis",
        "unit": "Resor Sintelis 1.1 BOO"
      }
    }
  }
  ```

---

## 3. Daftar Lembar Kerja / Work Order (`/checklist`)

Mengambil daftar seluruh WO pemeliharaan dan pemeriksaan.

- **Method**: `GET`
- **Endpoint**: `https://api.kai.id/p3ste/checklist`
- **Query Parameters**:
  - `page`: nomor halaman (contoh: `1`)
  - `limit`: jumlah data per halaman (contoh: `10`)
  - `status`: filter status (`all`, `process`, `done`, `new`)
  - `tipe_kegiatan`: `2` (Perawatan / Pemeliharaan) atau `1` (Pemeriksaan)
  - `date`: tanggal spesifik (`YYYY-MM-DD`)
- **Struktur Response**:
  ```json
  {
    "status": 200,
    "content": [
      {
        "id": 930958,
        "no": "3666/KP.401/XI/D.1/OSV/2026",
        "title": "PERAWATAN PERAGA SINYAL ELEKTRIK 1 BULANAN",
        "date": "2026-11-07",
        "status": "process",
        "tipe_kegiatan": 2
      }
    ],
    "paging": {
      "total_page": 3,
      "current_page": 1,
      "total_item": 28
    }
  }
  ```

---

## 4. Butir Isian Form Checklist (`/checklist/content`)

Mengambil butir form checklist standar teknis yang harus diisi untuk suatu WO.

- **Method**: `GET`
- **Endpoint**: `https://api.kai.id/p3ste/checklist/content?id={checklist_header_id}`
- **Struktur Butir**:
  - `item_id`: ID butir teknis
  - `funcloc`: Functional Location kode aset (contoh: `SIN11698`)
  - `asset_desc`: Nama deskripsi aset
  - `item_name`: Komponen/parameter yang diperiksa
  - `standard`: Batas toleransi / acuan
  - `result_type`: Tipe input:
    - `ryt`: Radio `Ya` / `Tidak`
    - `rbt`: Radio `Baik` / `Tidak Baik`
    - `t`: Text / Pengukuran angka bebas (Voltase, Arus, Tekanan)
  - `reference`: Nilai referensi standar

---

## 5. Detail & Riwayat Checklist (`/checklist/detail/{id}`)

Mengambil status tersimpan, foto cloud yang sudah diunggah, personil, jam kerja, dan PPKA.

- **Method**: `GET`
- **Endpoint**: `https://api.kai.id/p3ste/checklist/detail/{checklist_header_id}`
- **Payload Response**:
  - `content.funcloc`: Array objek Functional Location terdaftar
  - `content.image_kegiatan`: Array foto dokumentasi cloud:
    ```json
    [
      {
        "funcloc": "SIN11698",
        "progress": 50,
        "image": "https://api.kai.id/p3ste/image/930958-kegiatan-0.jpeg"
      }
    ]
    ```
  - `content.pnc`: Daftar teknisi yang tersimpan
  - `content.ppka` / `content.officer`: Data pengesahan PPKA
  - `content.order_confirmation`: Jadwal jam pengerjaan aset
  - Catatan `image_kegiatan`: Perawatan memakai `progress` `0/50/100`; Pemeriksaan (`tipe_kegiatan=1`, `tipe_form=2`) memakai `0/1/2` per aset, satu entri per slot. Contoh resmi: `957779` (`TRA50143`) berisi tiga entri `funcloc: TRA50143` dengan `progress` `0`, `1`, `2`. `image_pemeriksaan` juga `null` pada WO Pemeriksaan yang dikirim aplikasi resmi, jadi field tujuan tetap `image_kegiatan`.

---

## 6. Penyimpanan Checklist Draft & Final (`/checklist/save` & `/checklist/done`)

Menyimpan seluruh data isian checklist, foto 0%, 50%, 100%, evaluasi, personil PNC, jam pengerjaan, dan PPKA.

- **Method**: `POST`
- **Endpoint**:
  - Draft: `https://api.kai.id/p3ste/checklist/save`
  - Final Submit: `https://api.kai.id/p3ste/checklist/done`
- **Struktur Payload Lengkap**:
  ```json
  {
    "checklist_header": {
      "id": 930958,
      "start": "2026-11-07 07:00:00",
      "longitude": "106.790510",
      "latitude": "-6.597140",
      "tipe_kegiatan": 2,
      "result": "baik",
      "change_component": "-",
      "identification_problem": "-",
      "plan_problem": "-",
      "ppka": {
        "type": "organic",
        "nipp": "64465",
        "name": "BUDI SANTOSO",
        "position": "PPKA Stasiun Bogor"
      },
      "submit_date": "2026-11-07 07:15:00"
    },
    "checklist": [
      {
        "id": 105432,
        "funcloc": "SIN11698",
        "result": "Baik"
      }
    ],
    "image_kegiatan": [
      {
        "funcloc": "SIN11698",
        "progress": 0,
        "image": "<BASE64_JPEG_STRING>"
      },
      {
        "funcloc": "SIN11698",
        "progress": 50,
        "image": "<BASE64_JPEG_STRING>"
      },
      {
        "funcloc": "SIN11698",
        "progress": 100,
        "image": "<BASE64_JPEG_STRING>"
      }
    ],
    "order_confirmation": [
      {
        "funcloc": "SIN11698",
        "actual_start_date": "2026-11-07 07:00:00",
        "actual_end_date": "2026-11-07 07:15:00",
        "waktu_pekerjaan": 15
      }
    ],
    "pnc": ["72347", "75276"],
    "officer": {
      "type": "organic",
      "nipp": "64465",
      "name": "BUDI SANTOSO",
      "position": "PPKA Stasiun Bogor"
    },
    "tipe_kegiatan": 2,
    "latitude": "-6.597140",
    "longitude": "106.790510"
  }
  ```

### Validasi Kritis Payload:
1. **`officer.type`**: Hanya menerima string literal `"organic"` atau `"non organic"` (dengan spasi). Tipe lain menghasilkan HTTP 422 Unprocessable Entity.
2. **`image_kegiatan`**:
   - `progress` mengikuti jenis kegiatan: Perawatan `0`, `50`, `100`; Pemeriksaan (`tipe_kegiatan=1`, `tipe_form=2`) `0`, `1`, `2`. Slot Pemeriksaan boleh parsial (aplikasi resmi minimal 1 foto).
   - String Base64 murni tanpa header `data:image/jpeg;base64,`.
   - Resolusi optimal: 1280x1280px (JPEG q82), ukuran berkas 100KB–250KB.
3. **`pnc`**: Array of strings berisi NIPP teknisi pelaksana.

---

## 7. Pencarian Pegawai / PPKA (`/pkptb/users/all`)

Mencari data pegawai stasiun / PPKA aktif berdasarkan NIPP.

- **Method**: `GET`
- **Endpoint**: `https://api.kai.id/p3ste/pkptb/users/all?search={nipp}`
- **Response**:
  ```json
  {
    "status": 200,
    "content": [
      {
        "nipp": "64465",
        "name": "BUDI SANTOSO",
        "position": "PPKA BOO"
      }
    ]
  }
  ```

---

## 8. Verifikasi PPKA Organik (`/otp/verify`)

- **API lokal**: `POST /api/ppka/confirm` dengan body JSON `{"hid":"976965","nipp":"64789"}`.
- **API KAI**: `POST https://api.kai.id/p3ste/otp/verify` dengan sesi teknisi dan body JSON:
  ```json
  {
    "checklist_header": {"id": 976965},
    "officer": {"type": "organic", "nipp": "64789"}
  }
  ```
- **Sukses**: HTTP 200 dan JSON `status: 200`, dengan `content.nipp` cocok serta `content.nama` dan `content.jabatan` terisi. `content.email` opsional. API lokal mengembalikan `ok: true`, `result: "success"`, dan profil dalam `data`.
- **Gagal**: API lokal mengembalikan pesan dan status 400 (input), 401 (sesi), 422 (ditolak KAI), 502 (format respons), atau 503 (koneksi/gangguan KAI).
- Jalur dan field berasal dari analisa APK; payload web diuji dengan stub, belum diuji live untuk pasangan HID/NIPP ini.
