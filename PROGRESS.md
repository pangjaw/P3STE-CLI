# PROGRESS.md

Sumber: `PLAN.md`. Evaluasi tidak tersimpan di server KAI.

- [x] **Task 3** `app_gui.html:1541` — log peringatan bila evaluasi hanya ada di cache lokal (server sudah diutamakan sejak awal)
  - Verifikasi: `node --check` → exit 0
- [ ] **Task 1** uji varian payload save di HID 941543 — GAGAL semua
  - A `tipe_form: 2` → `result=None`
  - B `result: "Baik"` → `result=None`
  - C objek `evaluation`/`evaluasi` → `result=None`
  - D `tipe_kegiatan: 1` → `result=None` (server tetap simpan tk=2)
  - Semua save balas `200 Success`; PPKA, PNC (3), foto (12) tetap utuh.
- [ ] **Task 2** `p3ste_client.py:478-533` — diblokir; belum ada varian yang lolos

## Butuh

Payload asli app mobile saat simpan evaluasi (tangkap via proxy HTTP, mis. HTTP Toolkit/mitmproxy di HP).
