# GEMINI.md - Karpathy Behavioral Guidelines & Project Rules

Behavioral guidelines to reduce common LLM coding mistakes, derived from Andrej Karpathy's observations on LLM coding pitfalls. Merge with P3STE-CLI specific workflows.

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

## 5. Workflow: Investigasi, Rencana, & Pelacakan (PLAN.md & PROGRESS.md)

Setiap kali pengguna melaporkan **bug, isu, atau permintaan pembaruan (update)**, agen **DILARANG LANGSUNG MEMODIFIKASI KODE**. Ikuti alur kerja terstruktur berikut:

1. **Investigasi Mendalam Terlebih Dahulu (Investigation First):**
   - Periksa fakta dan telusuri bukti nyata di kode/database/API (bukan asumsi).
   - Pastikan nomor baris dan fungsi spesifik yang bermasalah teridentifikasi dengan jelas.

2. **Ajukan Analisa & Dapatkan Persetujuan User:**
   - Jelaskan akar masalah, temuan bukti, dan usulan rencana perbaikan kepada pengguna.
   - Jangan menyentuh file produksi sebelum pengguna menyetujui arah rencana.

3. **Dokumentasikan ke `PLAN.md` (Cetak Biru Teknis):**
   - Tuliskan akar masalah & bukti nyata (file dan nomor baris).
   - Tuliskan spesifikasi solusi teknis (rumus, logika pengganti, atau format payload).
   - Tuliskan mitigasi risiko dan cara verifikasi/testing.
   - Pecah solusi menjadi beberapa task kerja yang modular dan terukur.

4. **Inisialisasi & Pantau via `PROGRESS.md` (Papan Kontrol Kerja):**
   - Buat daftar tugas berbasis checklist markdown (`- [ ] Task 1...`, `- [ ] Task 2...`).
   - Perbarui checklist menjadi `[x]` secara bertahap saat setiap task selesai diverifikasi.
   - Jaga agar `PROGRESS.md` tetap ringkas agar mudah dilacak dan hemat token konteks.

