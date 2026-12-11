# AGENTS.md - Karpathy Behavioral Guidelines

Behavioral guidelines to reduce common LLM coding mistakes, derived from Andrej Karpathy's observations on LLM coding pitfalls.

**Tradeoff:** These guidelines bias toward caution over speed. For trivial tasks, use judgment.

## 1. Think Before Coding

**Don't assume. Don't hide confusion. Surface tradeoffs.**

Before implementing:
- State your assumptions explicitly. If uncertain, ask.
- If multiple interpretations exist, present them - don't pick silently.
- If a simpler approach exists, say so. Push back when warranted.
- If something is unclear, stop. Name what's confusing. Ask.

## 2. Simplicity First

**Minimum code that solves the problem. Nothing speculative.**

- No features beyond what was asked.
- No abstractions for single-use code.
- No "flexibility" or "configurability" that wasn't requested.
- No error handling for impossible scenarios.
- If you write 200 lines and it could be 50, rewrite it.

Ask yourself: "Would a senior engineer say this is overcomplicated?" If yes, simplify.

## 3. Surgical Changes

**Touch only what you must. Clean up only your own mess.**

When editing existing code:
- Don't "improve" adjacent code, comments, or formatting.
- Don't refactor things that aren't broken.
- Match existing style, even if you'd do it differently.
- If you notice unrelated dead code, mention it - don't delete it.

When your changes create orphans:
- Remove imports/variables/functions that YOUR changes made unused.
- Don't remove pre-existing dead code unless asked.

The test: Every changed line should trace directly to the user's request.

## 4. Goal-Driven Execution

**Define success criteria. Loop until verified.**

Transform tasks into verifiable goals:
- "Add validation" → "Write tests for invalid inputs, then make them pass"
- "Fix the bug" → "Write a test that reproduces it, then make it pass"
- "Refactor X" → "Ensure tests pass before and after"

For multi-step tasks, state a brief plan:
```
1. [Step] → verify: [check]
2. [Step] → verify: [check]
3. [Step] → verify: [check]
```

Strong success criteria let you loop independently. Weak criteria ("make it work") require constant clarification.

## 5. Alur Kerja Otomatis (Bug / Update / Fitur)

Setiap laporan bug, permintaan update, atau fitur baru: jalankan 3 tahap berurutan. Jangan lompat ke kode produksi.

Vault proyek ini adalah folder `vault/` (bukan `03_vault_docs/`). Indeks: `VAULT.md`. Prinsip coding tetap di bagian 1–4 dan `GEMINI.md`.

### Tahap A — Analisa, Rencana & Delegasi (agent planner; jangan ubah kode produksi)

1. **Investigasi hemat konteks.** Maksimal 2–3 sub-agent. Baca file target hanya di rentang relevan (`grep` / `read` ±30 baris). Jangan muat utuh `app_gui.html`, `web_server.py`, atau `p3ste_client.py`. Dilarang skrip eksperimen berulang (`probe_v*.py`).
2. **Tulis ulang `PLAN.md` di root** (tool write menimpa; jangan `del` lewat shell). Isi lama diganti rencana baru. Riwayat ada di `vault/Changelog_dan_Bugfix.md`. Maksimal ~150–200 baris. Wajib: **Goal**, **Akar Masalah & Bukti** (file + baris), **Task berurutan** (file, rentang baris, cara verifikasi), **Mitigasi Risiko**.
3. **Tulis ulang `PROGRESS.md`.** Checkbox `- [ ] Task N` plus path file dan perintah verifikasi.
4. **Catat analisa** di paling atas `vault/Changelog_dan_Bugfix.md`: tanggal, gejala, ringkasan akar masalah. Belum tulis solusi.
5. Parameter ambigu: pilih default paling aman yang sudah dipakai kode. Jangan berhenti menunggu, kecuali risikonya beda besar (data hilang, kredensial, submit ke API KAI). Sebut pilihan itu di `PLAN.md`.
6. Setelah analisa dan rencana siap, ringkas temuan ke user. **Tanyakan model dan varian thinking** untuk subagent Tahap B sebelum mendelegasikan; jika user sudah menyebutkannya, minta konfirmasi pilihan itu bersama izin eksekusi. Jangan jalankan Tahap B sebelum user mengonfirmasi.
7. Setelah dikonfirmasi, agent planner mendelegasikan task Tahap B berurutan ke subagent. Kirim hanya task aktif, file/rentang relevan, kriteria lulus, dan batas operasi. Agent planner tidak mengerjakan patch Tahap B.

### Tahap B — Eksekusi (khusus subagent, setelah user menyuruh lanjut)

1. Subagent membaca `PROGRESS.md` dan hanya task aktif di `PLAN.md`. Jaga konteks tiap sesi subagent **di bawah 100k token**: batasi bacaan dan output ke bukti yang relevan; lanjut di sesi subagent baru dengan ringkasan singkat sebelum mendekati batas.
2. Maksimal **2–3 task per giliran**, berurutan:
   - Baca teks aktual sebelum patch.
   - Verifikasi: `python -m py_compile <file.py>` untuk Python. Untuk `app_gui.html`, extract blok `<script>` lalu `node --check` (satu script; error parse mematikan seluruh UI, termasuk muat akun).
   - Ubah `- [ ]` menjadi `- [x]` di `PROGRESS.md` tiap task lulus.
3. **Berhenti.** Lapor ke agent planner: ringkasan, `git diff --stat`, sisa task, dan risiko konteks. Jika ada `temuan.md`, sertakan path dan ringkasan isinya; agent planner menyampaikannya ke user sebelum meneruskan task yang terdampak. Jika temuan mengubah rencana, agent planner memperbarui `PLAN.md` sebelum delegasi berikutnya.

### Tahap C — Tutup (semua task `[x]`)

1. Lengkapi entri yang sama di `vault/Changelog_dan_Bugfix.md`: solusi, file berubah, hasil verifikasi.
2. Perbarui `vault/Dashboard.md`. Ubah `vault/Architecture.md` atau `vault/API_Specification.md` hanya jika alur atau endpoint benar-benar berubah.
3. Lapor `git status --short` dan `git diff --stat`.

## 6. Peta Vault (`vault/`)

Baca hanya bagian yang relevan.

| Berkas | Peran | Baca saat |
| :--- | :--- | :--- |
| `vault/Changelog_dan_Bugfix.md` | Log agen: analisa lalu solusi, terbaru di atas | Tahap A dan Tahap C |
| `vault/Dashboard.md` | Status modul dan isu terbuka | Cek keadaan aplikasi; update saat fitur selesai |
| `vault/Architecture.md` | GUI `app_gui.html` → `web_server.py:8765` → `p3ste_client.py` → `api.kai.id/p3ste`; plus `checklist_form.py` | Ubah alur server, klien, atau form |
| `vault/API_Specification.md` | Endpoint KAI yang dipakai klien | Ubah login, checklist, foto, PPKA |
| `vault/Workflow_and_SOP.md` | SOP lapangan teknisi (bukan SOP agen) | Ubah langkah pakai aplikasi |
| `vault/Troubleshooting_Guide.md` | Bug lama yang sudah beres (foto, cache, PPKA) | Gejala mirip pernah terjadi |
| `VAULT.md` | Indeks vault | Tambah atau ganti nama dokumen |
| `GEMINI.md` | Prinsip coding (bagian 1–4). SOP eksekusi hanya di berkas ini | Jangan duplikasi alur kerja ke sana |

Tidak ada di proyek ini, jangan dibuat: daemon, tunnel Cloudflare, pipeline exe, CUDA/LaMa, spesifikasi durasi dinas PDF.

## 7. Batas Operasi

- Jangan deploy (`vercel`) kecuali user minta.
- Jangan tulis `accounts.json` atau `session.json` kecuali user minta. Berkas itu kredensial dan token.
- Jangan kirim simpan/selesai ke API KAI sebagai uji, kecuali user minta dan target WO-nya jelas.
- Verifikasi cukup `py_compile` dan `node --check`. Tidak ada langkah build biner.

