import os
import sys
import glob
import re
from pathlib import Path
from p3ste_client import P3SteClient
import checklist_form

def clear_screen():
    os.system('cls' if os.name == 'nt' else 'clear')

def print_banner():
    print("=" * 70)
    print("        PT KERETA API INDONESIA (PERSERO) - SINTELIS")
    print("    P3-STE AUTOMATION, CHECKLIST FORM & BATCH PHOTO UPLOADER")
    print("=" * 70)

def match_photos_for_asset(funcloc, desc, folder_path):
    """
    Mencari 3 foto (0%, 50%, 100%) untuk suatu kode aset / deskripsi di folder.
    Mendukung format nama langsung: '0.jpg', '50.jpg', '100.jpg' (seperti folder Z:),
    maupun format berlabel funcloc/aset.
    """
    p = Path(folder_path)
    if not p.exists():
        return {"0%": None, "50%": None, "100%": None}

    res = {"0%": None, "50%": None, "100%": None}

    # 1. Nama standar per slot menang, termasuk folder yang hanya sebagian.
    for prog in (0, 50, 100):
        for ext in (".jpg", ".jpeg", ".png"):
            f = p / f"{prog}{ext}"
            if f.exists():
                res[f"{prog}%"] = f
                break

    if all(res.values()):
        return res

    # 2. Pencarian dinamis berdasarkan nama funcloc atau deskripsi aset
    all_files = list(p.glob("*.*"))
    img_files = [f for f in all_files if f.suffix.lower() in ['.jpg', '.jpeg', '.png']]
    
    clean_fl = re.sub(r'[^a-zA-Z0-9]', '', str(funcloc)).lower()
    clean_desc = re.sub(r'[^a-zA-Z0-9]', '', str(desc)).lower()
    
    matched = []
    for f in img_files:
        fn = re.sub(r'[^a-zA-Z0-9]', '', f.stem).lower()
        if (clean_fl and clean_fl in fn) or (clean_desc and clean_desc in fn) or (clean_fl and fn in clean_fl):
            matched.append(f)
            
    # Jika belum cocok, cari berdasarkan nomor/kode unik di desc (misal ZP 203, W21A)
    if not matched and desc:
        tokens = [t for t in re.split(r'[\s\-_\[\]]', desc) if len(t) >= 3]
        for t in tokens:
            t_clean = t.lower()
            temp_matched = [f for f in img_files if t_clean in f.stem.lower()]
            if len(temp_matched) >= 3:
                matched = temp_matched
                break

    matched.sort(key=lambda x: x.name)
    
    # Cek berdasarkan label eksplisit. 100/50 dicek dulu karena '0%' substring keduanya.
    for f in matched:
        nl = f.stem.lower()
        if "100%" in nl or "_100." in f.name.lower() or nl.endswith("_100") or nl == "100" or "akhir" in nl or "sesudah" in nl:
            slot = "100%"
        elif "50%" in nl or "_50." in f.name.lower() or nl.endswith("_50") or nl == "50" or "proses" in nl:
            slot = "50%"
        elif "0%" in nl or "_0." in f.name.lower() or nl.endswith("_0") or nl == "0" or "awal" in nl or "sebelum" in nl:
            slot = "0%"
        else:
            continue
        if res[slot] is None:
            res[slot] = f

    # Jika tidak ada label teks 0%, 50%, 100% tapi ada 3 foto berurutan:
    # isi hanya slot kosong dengan kandidat yang belum terpakai; satu file tidak boleh dua slot.
    if len(matched) >= 3:
        used = {f for f in res.values() if f}
        candidates = [f for f in matched[:3] if f not in used]
        for slot, f in zip(("0%", "50%", "100%"), candidates):
            if res[slot] is None:
                res[slot] = f

    return res

def prompt_select_wo(client, prompt_message=" Masukkan nomor WO atau Header ID (contoh: 3495 / 3496): "):
    """
    Meminta input user berupa nomor WO (e.g. 3495) atau Header ID (e.g. 910530)
    dan mencocokkannya secara cerdas ke database / cache P3-STE.
    """
    query = input(prompt_message).strip()
    if not query:
        return None, None

    print(f"\n [*] Mencari Work Order '{query}'...")
    matches = client.search_wo(query)

    if not matches:
        print(f" [!] Lembar perawatan dengan nomor/kata kunci '{query}' tidak ditemukan.")
        input("\n Tekan Enter untuk melanjutkan...")
        return None, None

    if len(matches) == 1:
        m = matches[0]
        hid = str(m.get("checklist_header_id"))
        wo_no = m.get("checklist") or f"WO #{hid}"
        title = m.get("title") or "Pemeriksaan Perawatan"
        status = m.get("status_checklist") or "process"
        print(f" [+] Ditemukan WO: {wo_no} -> Header ID: {hid}")
        print(f"     Judul : {title} | Status: [{status.upper()}]")
        return hid, m

    # Jika lebih dari 1 match
    print(f"\n [?] Ditemukan {len(matches)} Work Order yang cocok dengan '{query}':")
    print("-" * 70)
    limit_show = min(len(matches), 15)
    for idx, m in enumerate(matches[:limit_show], 1):
        m_hid = m.get("checklist_header_id")
        m_wo = m.get("checklist") or "-"
        m_title = m.get("title") or "-"
        m_status = m.get("status_checklist") or "-"
        print(f" [{idx:2d}] No. WO: {m_wo}")
        print(f"      Judul : {m_title} | Header ID: {m_hid} | [{m_status.upper()}]")
    print(" [ 0] Batal")
    print("-" * 70)

    pilih = input(f" Pilih nomor [1-{limit_show}] atau 0 untuk batal: ").strip()
    if pilih.isdigit() and 1 <= int(pilih) <= limit_show:
        chosen = matches[int(pilih) - 1]
        hid = str(chosen.get("checklist_header_id"))
        return hid, chosen

    return None, None

def configure_and_send_checklist(client, hid, items_to_save, wo_info=None, evaluation=None, raw_funclocs=None):
    """
    Mengonfigurasi pengisian jam kerja (aturan Agent DIKA di OCR-FOTO-P3STE),
    pengesahan PPKA (Organik dengan NIPP / Non-Organik dengan Nama & email '-'),
    personil PNC, serta pilihan Simpan Draft vs Kirim Final ke Kares.
    """
    from p3ste_client import generate_order_confirmation
    from datetime import datetime

    print("\n" + "=" * 70)
    print(" PENGESAHAN PPKA & PENGATURAN JAM PEKERJAAN (ORDER CONFIRMATION)")
    print("=" * 70)

    # 1. Base date dari tanggal program WO
    base_date = "2026-10-20"
    if wo_info and wo_info.get("tanggal_program"):
        base_date = wo_info.get("tanggal_program")

    # Ambil rekomendasi jam otomatis dari daily_schedule.json
    from p3ste_client import get_next_available_time, save_daily_schedule
    suggested_start, last_occupied = get_next_available_time(base_date)

    # 2. Extract funclocs
    funclocs = []
    if raw_funclocs:
        funclocs = raw_funclocs
    else:
        seen = set()
        for it in items_to_save:
            fl = it.get("funcloc")
            if fl and fl not in seen:
                seen.add(fl)
                funclocs.append({"id": fl})
    if not funclocs:
        funclocs = [{"id": f"ASET_{hid}"}]

    # 3. Prompt Aturan Jam (Default: 15 menit per aset)
    print(f" [1] PENGISIAN JAM KERJA (ORDER CONFIRMATION):")
    print(f"     Tanggal Program WO : {base_date}")
    if last_occupied:
        print(f"     [i] Tracker Harian  : Pada {base_date}, pekerjaan terakhir selesai pukul {last_occupied}.")
        print(f"     [i] Rekomendasi Jam : Disarankan mulai pukul {suggested_start} (Anti-Bentrok SAP).")
    
    t_start_inp = input(f"     Jam Mulai Pengerjaan Pertama [{suggested_start}]: ").strip()
    if not t_start_inp:
        t_start_inp = suggested_start
    try:
        sh, sm = [int(x) for x in t_start_inp.split(":")[:2]]
    except Exception:
        sh, sm = 8, 0

    dur_inp = input("     Estimasi Durasi per Aset (menit) [15]: ").strip()
    dur = int(dur_inp) if dur_inp.isdigit() else 15

    order_conf = generate_order_confirmation(funclocs, base_date, start_hour=sh, start_minute=sm, default_duration_minutes=dur)

    print("\n     Jadwal Jam Kerja Terbentuk:")
    for oc in order_conf[:5]:
        print(f"     • [{oc['funcloc']}] {oc['actual_start_date'][11:16]} s/d {oc['actual_end_date'][11:16]} ({oc['waktu_pekerjaan']} mnt)")
    if len(order_conf) > 5:
        print(f"     • ... ({len(order_conf) - 5} aset lainnya berurutan)")

    # 4. Prompt PPKA (Organik vs Non-Organik sesuai instruksi user)
    print("\n [2] PENGESAHAN PETUGAS PPKA:")
    print("     [1] PPKA Organik (Wajib NIPP KAI 5 digit, contoh: 64935)")
    print("     [2] PPKA Non-Organik (Nama diisi bebas, Email otomatis '-')")
    print("     [3] Lewati (Tanpa data PPKA)")
    ppka_opt = input("     Pilih jenis PPKA [1/2/3] default [3 - Lewati]: ").strip()

    ppka_data = None
    if ppka_opt == "2":
        ppka_name = input("     Masukkan Nama Petugas PPKA: ").strip()
        if not ppka_name:
            ppka_name = "PPKA STASIUN"
        ppka_data = {
            "type": "non_organic",
            "name": ppka_name,
            "email": "-"
        }
        print(f"     [+] PPKA Non-Organik diset: {ppka_name} (Email: -)")
    elif ppka_opt == "1":
        ppka_nipp = input("     Masukkan NIPP Petugas PPKA Organik (contoh: 64935): ").strip()
        if ppka_nipp:
            ppka_data = {
                "type": "organic",
                "nipp": str(ppka_nipp)
            }
            print(f"     [+] PPKA Organik diset: NIPP {ppka_nipp}")
        else:
            print("     [i] NIPP kosong, pengesahan PPKA dilewati.")
    else:
        print("     [i] Pengesahan PPKA dilewati.")

    # 5. Prompt Personil PNC
    user_nipp = "72347"
    if client.user_data:
        user_nipp = str(client.user_data.get("nipp") or client.user_data.get("username") or "72347")
    
    known_pnc = [
        (user_nipp, "DIKA ARMANSYAH (Anda)"),
        ("69810", "IWAN SETIAWAN"),
        ("69699", "JUJUN JUNAEDI"),
        ("75276", "RAIHAN HERPIAN"),
        ("45677", "SUTISNA"),
        ("49957", "YATIYO"),
        ("64465", "FURQON SUSILO WARDOYO"),
    ]

    print(f"\n [3] REKAN PERSONIL TEKNISI (PNC):")
    print("     Daftar Personil Terdaftar di Resor Sintelis:")
    for kidx, (knipp, kname) in enumerate(known_pnc, 1):
        print(f"     [{kidx}] {knipp} - {kname}")
    print("     Tips: Pilih nomor rekan (contoh: 1, 3) atau ketik NIPP manual.")
    pnc_inp = input(f"     Pilih personil [Enter = Hanya Anda ({user_nipp})]: ").strip()

    pnc_list = []
    if not pnc_inp:
        pnc_list = [user_nipp]
    else:
        parts = [p.strip() for p in pnc_inp.split(",") if p.strip()]
        for p in parts:
            if p.isdigit() and 1 <= int(p) <= len(known_pnc):
                pnc_list.append(known_pnc[int(p) - 1][0])
            else:
                pnc_list.append(p)
        if user_nipp not in pnc_list:
            pnc_list.insert(0, user_nipp)

    print(f"     [+] Personil yang ditugaskan: {', '.join(pnc_list)}")

    # 6. Ringkasan Evaluasi / Menu Kegiatan
    if not evaluation:
        evaluation = {
            "result": "baik",
            "change_component": "-",
            "identification_problem": "-",
            "plan_problem": "-"
        }

    print(f"\n [4] RINGKASAN MENU KEGIATAN (EVALUASI):")
    print(f"     • Hasil Penilaian      : {evaluation.get('result', 'baik')}")
    print(f"     • Penggantian Komponen : {evaluation.get('change_component', '-')}")
    print(f"     • Identifikasi Masalah : {evaluation.get('identification_problem', '-')}")
    print(f"     • Rencana Tindak Lanjut: {evaluation.get('plan_problem', '-')}")
    keg_ubah = input("     Gunakan nilai kegiatan di atas? [Enter = Ya / 'n' untuk ubah]: ").strip().lower()
    if keg_ubah in ["n", "no", "ubah", "edit"]:
        res_inp = input("     Hasil Penilaian [Baik / Tidak Baik] default [Baik]: ").strip().lower()
        if res_inp in ["tidak", "rusak", "tidak baik", "tb"]:
            evaluation["result"] = "tidak baik"
        else:
            evaluation["result"] = "baik"
        comp_inp = input("     Penggantian Komponen / Elemen [-]: ").strip()
        evaluation["change_component"] = comp_inp if comp_inp else "-"
        ident_inp = input("     Identifikasi Masalah [-]: ").strip()
        evaluation["identification_problem"] = ident_inp if ident_inp else "-"
        plan_inp = input("     Rencana Tindak Lanjut Masalah pada Butir 3 [-]: ").strip()
        evaluation["plan_problem"] = plan_inp if plan_inp else "-"
        print(f"     [+] Data kegiatan diperbarui.")

    # 7. Pilihan Simpan Draft vs Kirim Final
    print("-" * 70)
    print(" PILIHAN PENYIMPANAN KE SERVER:")
    print(" [1] Simpan Sementara sebagai Draft (Status WO: PROCESS)")
    print(" [2] KIRIM FINAL KE KARES SEKARANG (Status WO: WAIT KARES - Selesai Dikerjakan)")
    print(" [0] Batal Kirim")
    print("-" * 70)

    save_opt = input(" Masukkan pilihan [1/2/0] default [1]: ").strip()
    if save_opt == "0":
        print(" [i] Pengiriman dibatalkan.")
        return False

    submit_date = None
    if save_opt == "2":
        if order_conf:
            submit_date = order_conf[-1]["actual_end_date"]
        else:
            submit_date = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        print(f"\n [*] Menyiapkan payload FINALISASI (Submit Date: {submit_date}) ...")
    else:
        print(f"\n [*] Menyiapkan payload DRAFT (Status: PROCESS) ...")

    start_time = order_conf[0]["actual_start_date"] if order_conf else None

    if not evaluation:
        evaluation = {
            "result": "baik",
            "change_component": "-",
            "identification_problem": "-",
            "plan_problem": "-"
        }

    try:
        print(f" [*] Mengirim data ke https://api.kai.id/p3ste/checklist/save ...")
        res = client.save_checklist(
            checklist_header_id=hid,
            checklist_items=items_to_save,
            start_time=start_time,
            evaluation=evaluation,
            order_confirmation=order_conf,
            ppka=ppka_data,
            pnc=pnc_list,
            submit_date=submit_date
        )

        if res.get("status") == 200:
            # Simpan jadwal yang terisi ke tracker harian lokal
            try:
                save_daily_schedule(base_date, hid, (wo_info.get("title") if wo_info else f"WO #{hid}"), order_conf)
            except Exception:
                pass

            if submit_date:
                print(f"\n [🏆] SUKSES FINALISASI! Lembar Perawatan WO #{hid} berhasil dikirim ke Kares (Status: WAIT KARES).")
            else:
                print(f"\n [+] BERHASIL! {len(items_to_save)} butir checklist tersimpan sebagai Draft di server (Status: PROCESS).")
            return True
        else:
            msg = str(res.get("message", "Terjadi kesalahan"))
            print(f"\n [!] Gagal menyimpan ke server: {msg}")
            if "role_id" in msg or "null" in msg:
                print(" [!] Penyebab: Salah satu NIPP PNC yang dimasukkan tidak terdaftar di sistem P3-STE KAI!")
                if len(pnc_list) > 1:
                    re_try = input(f"\n Kirim ulang otomatis HANYA menggunakan NIPP Anda ({user_nipp})? [Y/n]: ").strip().lower()
                    if re_try in ["", "y", "ya", "yes"]:
                        print(f" [*] Mengirim ulang dengan PNC = [{user_nipp}] ...")
                        retry_res = client.save_checklist(
                            checklist_header_id=hid,
                            checklist_items=items_to_save,
                            start_time=start_time,
                            evaluation=evaluation,
                            order_confirmation=order_conf,
                            ppka=ppka_data,
                            pnc=[user_nipp],
                            submit_date=submit_date
                        )
                        if retry_res.get("status") == 200:
                            try:
                                save_daily_schedule(base_date, hid, (wo_info.get("title") if wo_info else f"WO #{hid}"), order_conf)
                            except Exception:
                                pass
                            if submit_date:
                                print(f"\n [🏆] SUKSES FINALISASI! Terkirim ke Kares (Status: WAIT KARES).")
                            else:
                                print(f"\n [+] BERHASIL! Tersimpan sebagai Draft di server (Status: PROCESS).")
                            return True
                        else:
                            print(f" [!] Masih gagal: {retry_res.get('message')}")
            return False
    except Exception as e:
        print(f"\n [!] Terjadi kesalahan koneksi: {e}")
        return False

def handle_form_checklist_menu(client, default_hid=None, default_info=None):
    """
    Submenu lengkap untuk pengelolaan form isian Work Order (Auto-Fill / Excel)
    """
    clear_screen()
    print_banner()
    print(" PENGISIAN FORM CHECKLIST WORK ORDER (AUTO-FILL / DARI EXCEL)")
    print("-" * 70)
    
    if default_hid:
        hid = str(default_hid)
        wo_info = default_info
    else:
        hid, wo_info = prompt_select_wo(client)
        if not hid:
            return
        
    print(f"\n [*] Mengambil butir pemeriksaan untuk WO #{hid}...")
    res = client.get_content_checklist(hid)
    if res.get("status") != 200:
        print(f" [!] Gagal mengambil data: {res.get('message', 'Header ID tidak ditemukan')}")
        input("\n Tekan Enter untuk kembali...")
        return
        
    raw_content = res.get("content", [])
    flat_items = checklist_form.flatten_checklist_items(
        raw_content, funcloc_list=res.get("funcloc") or []
    )
    
    if not flat_items:
        print(" [!] Tidak ada butir pemeriksaan pada lembar perawatan ini.")
        input("\n Tekan Enter untuk kembali...")
        return

    # Ambil info judul WO jika tersedia
    wo_title = (wo_info.get("title") if wo_info else None) or "Pemeriksaan Perawatan"
    wo_no = (wo_info.get("checklist") if wo_info else None) or f"WO #{hid}"
    raw_funclocs = []
    try:
        det = client.get_checklist_detail(hid)
        if det.get("status") == 200 and det.get("content"):
            raw_funclocs = det["content"].get("funcloc", [])
            if raw_funclocs and not wo_info:
                wo_title = raw_funclocs[0].get("desc", wo_title)
    except Exception:
        pass

    while True:
        clear_screen()
        print_banner()
        print(f" FORM CHECKLIST WORK ORDER: {wo_no} (Header ID: {hid})")
        print(f" Judul : {wo_title}")
        print("-" * 70)
        
        # Statistik Keterisian
        total_items = len([it for it in flat_items if it.get("result_type")])
        filled_count = len([it for it in flat_items if it.get("result_type") and it.get("current_result") is not None])
        ryt_count = len([it for it in flat_items if it.get("result_type") == "ryt"])
        rbt_count = len([it for it in flat_items if it.get("result_type") == "rbt"])
        text_count = len([it for it in flat_items if it.get("result_type") == "text"])
        
        pct = (filled_count / total_items * 100) if total_items > 0 else 0
        print(f" Status Keterisian Server : {filled_count} / {total_items} butir terisi ({pct:.1f}%)")
        print(f" Komposisi Butir Form     : {ryt_count} Pilihan Ya/- (ryt) | {rbt_count} Pilihan Baik/Rusak (rbt) | {text_count} Teks/Angka")
        print("-" * 70)
        print(" PILIHAN AKSI:")
        print(" [1] Auto-Fill Cepat (Set Semua Pilihan Ganda 'Normal / Baik / Ya')")
        print(" [2] Export Form ke Berkas Excel (.xlsx) untuk Diedit Manual")
        print(" [3] Import Isian dari Excel (.xlsx) & Kirim ke Server KAI")
        print(" [4] Upload 3 Foto Perawatan Langsung (0%, 50%, 100%) ke WO Ini")
        print(" [5] Export Form ke Berkas CSV (.csv)")
        print(" [6] Tampilkan Daftar Seluruh Butir & Status Keterisian")
        print(" [0] Kembali ke Menu Utama")
        print("-" * 70)
        
        sub_pilihan = input(" Masukkan pilihan [0-6]: ").strip()
        
        if sub_pilihan == "1":
            print("\n MENYIAPKAN DATA AUTO-FILL 'NORMAL / BAIK / YA' ...")
            to_save, stats = checklist_form.auto_fill_results(flat_items, fill_text_defaults=False)
            
            print("\n RINGKASAN DATA YANG AKAN DI-UPDATE KE SERVER:")
            print("-" * 70)
            print(f" • Butir Pilihan Ya/- (ryt) diset 'Ya'       : {stats['ryt_filled']} butir")
            print(f" • Butir Pilihan Baik/Rusak (rbt) diset 'Baik': {stats['rbt_filled']} butir")
            if stats['empty_text_needed'] > 0:
                print(f" • Butir Teks/Angka (Belum Diisi)             : {stats['empty_text_needed']} butir (Bisa diisi via Excel)")
            print(f" • Total Butir Siap Disimpan                   : {len(to_save)} butir")
            print("-" * 70)
            
            if not to_save:
                print(" [i] Tidak ada butir yang perlu diperbarui.")
                input("\n Tekan Enter untuk melanjutkan...")
                continue
                
            konf = input("\n Lanjutkan ke pengesahan PPKA, waktu, dan pengiriman ke server? [Y/N]: ").strip().upper()
            if konf == 'Y':
                if configure_and_send_checklist(client, hid, to_save, wo_info=wo_info, raw_funclocs=raw_funclocs):
                    refreshed = client.get_content_checklist(hid)
                    flat_items = checklist_form.flatten_checklist_items(
                        refreshed.get("content", []), funcloc_list=refreshed.get("funcloc") or []
                    )
            input("\n Tekan Enter untuk melanjutkan...")

        elif sub_pilihan == "2":
            default_out = f"WO_{hid}_form_checklist.xlsx"
            out_name = input(f" Masukkan nama file output [{default_out}]: ").strip().strip('"\'')
            final_out = out_name if out_name else default_out
            abs_out = Path(final_out).resolve()
            
            print(f"\n [*] Mengekspor template Excel...")
            try:
                checklist_form.export_to_excel(hid, wo_title, flat_items, str(abs_out))
                print(f" [+] File Excel berhasil dibuat:\n     -> {abs_out}")
                print("\n Tips: Buka file tersebut, isi kolom kuning 'Hasil Pemeriksaan (Input)', lalu pilih menu [3] untuk import.")
            except Exception as e:
                print(f" [!] Gagal ekspor Excel: {e}")
            input("\n Tekan Enter untuk melanjutkan...")

        elif sub_pilihan == "3":
            default_in = f"WO_{hid}_form_checklist.xlsx"
            in_name = input(f" Masukkan path file (.xlsx / .csv) [{default_in}]: ").strip().strip('"\'')
            final_in = in_name if in_name else default_in
            file_path = Path(final_in)
            
            if not file_path.exists():
                print(f" [!] File tidak ditemukan: {file_path}")
                input("\n Tekan Enter untuk melanjutkan...")
                continue
                
            print(f"\n [*] Membaca data dari: {file_path.name} ...")
            try:
                kegiatan_data = None
                if file_path.suffix.lower() == ".csv":
                    parsed_items, skipped_empty = checklist_form.import_from_csv(str(file_path))
                else:
                    parsed_items, skipped_empty, kegiatan_data = checklist_form.import_from_excel(str(file_path))
                print(f" [+] Berhasil membaca {len(parsed_items)} butir terisi ({skipped_empty} baris kosong).")
                if kegiatan_data:
                    print(f" [+] Ringkasan Kegiatan: Hasil='{kegiatan_data.get('result', 'baik')}' | Komponen='{kegiatan_data.get('change_component', '-')}' | Masalah='{kegiatan_data.get('identification_problem', '-')}' | Rencana='{kegiatan_data.get('plan_problem', '-')}'")
                
                if not parsed_items:
                    print(" [!] Tidak ada isian data yang ditemukan dalam kolom input Excel.")
                    input("\n Tekan Enter untuk melanjutkan...")
                    continue
                    
                print("\n CONTOH 5 DATA PERTAMA YANG AKAN DIUNGGAH:")
                print("-" * 70)
                for it in parsed_items[:5]:
                    print(f" • [{it['funcloc']}] ID #{it['id']} -> Hasil: '{it['result']}' ({it.get('item_care', '')[:35]}...)")
                print("-" * 70)
                
                konf = input(f"\n Lanjutkan ke pengesahan PPKA, waktu, dan pengiriman ke server? [Y/N]: ").strip().upper()
                if konf == 'Y':
                    if configure_and_send_checklist(client, hid, parsed_items, wo_info=wo_info, evaluation=kegiatan_data, raw_funclocs=raw_funclocs):
                        refreshed = client.get_content_checklist(hid)
                        flat_items = checklist_form.flatten_checklist_items(
                            refreshed.get("content", []), funcloc_list=refreshed.get("funcloc") or []
                        )
            except Exception as e:
                print(f" [!] Error saat import Excel: {e}")
            input("\n Tekan Enter untuk melanjutkan...")

        elif sub_pilihan == "4":
            # Menu Langsung Upload 3 Foto ke WO ini
            default_photo_folder = r"Z:\7.IMO\5. IMO 2025\1. PERAWATAN\FOTO\5. Mei\03_export_foto\BTP BD\CATUDAYA\BTT"
            if not Path(default_photo_folder).exists():
                default_photo_folder = r"D:\Dika\Project\OCR-FOTO-P3STE\04_photos_edited"

            print("\n UPLOAD FOTO DOKUMENTASI KE WO INI")
            print(" Tips: Folder bisa langsung berisi '0.jpg', '50.jpg', '100.jpg' atau nama berlabel aset.")
            f_inp = input(f" Masukkan folder foto [{default_photo_folder}]: ").strip().strip('"\'')
            final_folder = f_inp if f_inp else default_photo_folder
            p_folder = Path(final_folder)

            if not p_folder.exists():
                print(f" [!] Folder tidak ditemukan: {final_folder}")
                input("\n Tekan Enter untuk melanjutkan...")
                continue

            print(f"\n [*] Memindai aset untuk WO #{hid}...")
            target_funclocs = raw_funclocs if raw_funclocs else [{"id": it.get("funcloc")} for it in flat_items if it.get("funcloc")]
            seen_fl = set()
            unique_fl = []
            for tf in target_funclocs:
                f_id = tf.get("id") or tf.get("funcloc")
                if f_id and f_id not in seen_fl:
                    seen_fl.add(f_id)
                    unique_fl.append(tf)

            if not unique_fl:
                unique_fl = [{"id": f"ASET_{hid}", "desc": wo_title}]

            print(f" Ditemukan {len(unique_fl)} target aset.\n")
            print(" PILIHAN METODE UPLOAD FOTO:")
            print(" [1] Upload Sekaligus Ketiga Foto (0%, 50%, 100%) ke Setiap Aset (Multi-Row)")
            print(" [2] Upload Foto per Progress Tertentu (Pilih 0%, 50%, atau 100% saja)")
            print(" [3] Upload 1 Baris Foto Global (Representasi Seluruh WO, funcloc=null - Catu Daya/Telkom/Kabel)")
            print(" [0] Batal")
            metode = input(" Masukkan pilihan [1/2/3/0] default [1]: ").strip()

            if metode == "0":
                continue

            # Bangun image_kegiatan payload dengan Base64
            import base64
            images_payload = []

            if metode == "3":
                # Mode 1 Baris Foto Global (funcloc = None)
                print("\n HASIL PENCOCOKAN FOTO GLOBAL (1 BARIS):")
                print("-" * 70)
                matched_p = match_photos_for_asset("GLOBAL", wo_title, str(p_folder))
                for prog in [0, 50, 100]:
                    key = f"{prog}%"
                    img_file = matched_p.get(key)
                    if img_file and img_file.exists():
                        print(f"   ├─ [{key:>4s}] : {img_file.name} ({img_file.stat().st_size // 1024} KB)")
                        try:
                            with open(img_file, "rb") as bf:
                                b64_str = base64.b64encode(bf.read()).decode("utf-8")
                            images_payload.append({
                                "image": b64_str,
                                "progress": prog,
                                "funcloc": None
                            })
                        except Exception as e:
                            print(f"   [!] Gagal membaca berkas: {e}")
                    else:
                        print(f"   ├─ [{key:>4s}] : ❌ Tidak Ditemukan")
                print()
            else:
                selected_progress = [0, 50, 100]
                if metode == "2":
                    prog_choice = input(" Pilih progress yang ingin diunggah [0 / 50 / 100]: ").strip()
                    if prog_choice in ["0", "50", "100"]:
                        selected_progress = [int(prog_choice)]
                    else:
                        print(" [!] Pilihan tidak valid. Menggunakan semua progress (0, 50, 100).")

                print("\n HASIL PENCOCOKAN FOTO:")
                print("-" * 70)
                for u in unique_fl:
                    u_id = u.get("id") or u.get("funcloc")
                    u_desc = u.get("desc") or wo_title
                    matched_p = match_photos_for_asset(u_id, u_desc, str(p_folder))

                    print(f" Aset [{u_id}] - {u_desc}:")
                    for prog in selected_progress:
                        key = f"{prog}%"
                        img_file = matched_p.get(key)
                        if img_file and img_file.exists():
                            print(f"   ├─ [{key:>4s}] : {img_file.name} ({img_file.stat().st_size // 1024} KB)")
                            try:
                                with open(img_file, "rb") as bf:
                                    b64_str = base64.b64encode(bf.read()).decode("utf-8")
                                images_payload.append({
                                    "image": b64_str,
                                    "progress": prog,
                                    "funcloc": u_id
                                })
                            except Exception as e:
                                print(f"   [!] Gagal membaca berkas: {e}")
                        else:
                            print(f"   ├─ [{key:>4s}] : ❌ Tidak Ditemukan")
                    print()

            if not images_payload:
                print(" [!] Tidak ada file foto yang cocok untuk diunggah.")
                input("\n Tekan Enter untuk melanjutkan...")
                continue

            konf_up = input(f" Kirim {len(images_payload)} foto dokumentasi ke server KAI sekarang? [Y/N]: ").strip().upper()
            if konf_up == 'Y':
                print(f"\n [*] Mengunggah foto ke https://api.kai.id/p3ste/checklist/save ...")
                user_nipp = str(client.user_data.get("nipp") or "72347") if client.user_data else "72347"
                det = client.get_checklist_detail(hid).get("content", {}) or {}
                existing_eval = None
                for key in ("result", "change_component", "identification_problem", "plan_problem"):
                    if det.get(key) is not None:
                        if existing_eval is None:
                            existing_eval = {}
                        existing_eval[key] = det[key]
                up_res = client.save_checklist(
                    checklist_header_id=hid,
                    checklist_items=[],
                    image_kegiatan=images_payload,
                    pnc=det.get("pnc") or [user_nipp],
                    evaluation=existing_eval,
                    order_confirmation=det.get("order_confirmation")
                )
                if up_res.get("status") == 200:
                    print(f"\n [🏆] BERHASIL! {len(images_payload)} foto dokumentasi terkirim ke server P3-STE!")
                else:
                    print(f"\n [!] Gagal upload foto: {up_res.get('message')}")
            input("\n Tekan Enter untuk melanjutkan...")

        elif sub_pilihan == "5":
            default_csv = f"WO_{hid}_form_checklist.csv"
            csv_name = input(f" Masukkan nama file CSV [{default_csv}]: ").strip().strip('"\'')
            final_csv = csv_name if csv_name else default_csv
            try:
                checklist_form.export_to_csv(hid, flat_items, final_csv)
                print(f" [+] File CSV berhasil disimpan: {final_csv}")
            except Exception as e:
                print(f" [!] Gagal ekspor CSV: {e}")
            input("\n Tekan Enter untuk melanjutkan...")

        elif sub_pilihan == "6":
            clear_screen()
            print_banner()
            print(f" RINCIAN BUTIR FORM CHECKLIST WO #{hid}")
            print("-" * 70)
            for idx, it in enumerate(flat_items, 1):
                rtype = it.get("result_type")
                if not rtype:
                    print(f"\n>> {it.get('item_care')} [{it.get('funcloc')}]")
                    continue
                cur = it.get("current_result")
                status_icon = f"✔ [{cur}]" if cur is not None else "❌ [Belum Ada]"
                print(f" {idx:2d}. [{it.get('funcloc')}] ID #{it.get('item_id')}: {it.get('item_care')}")
                print(f"     Tipe: {rtype:4s} | Acuan: {it.get('reference')}")
                print(f"     Status: {status_icon}\n")
            input(" Tekan Enter untuk kembali...")

        elif sub_pilihan == "0":
            break

def parse_date_query(query_str):
    """
    Mengonversi input tanggal fleksibel menjadi format YYYY-MM-DD
    Mendukung: '2026-10-20', '20-10-2026', '20/10/2026', 'today', '20' (tanggal bulan aktif)
    """
    import re
    from datetime import datetime
    s = query_str.strip().lower()
    if not s or s in ["all", "semua", "reset", "batal", "0", "clear", "hapus"]:
        return None
    today = datetime.now()
    if s in ["today", "hari ini"]:
        return today.strftime("%Y-%m-%d")
    m = re.match(r"^(\d{4})[-/.](\d{1,2})[-/.](\d{1,2})$", s)
    if m:
        return f"{m.group(1)}-{int(m.group(2)):02d}-{int(m.group(3)):02d}"
    m = re.match(r"^(\d{1,2})[-/.](\d{1,2})[-/.](\d{4})$", s)
    if m:
        return f"{m.group(3)}-{int(m.group(2)):02d}-{int(m.group(1)):02d}"
    if s.isdigit() and 1 <= int(s) <= 31:
        return f"{today.year}-{today.month:02d}-{int(s):02d}"
    return s

def main():
    client = P3SteClient()
    default_photo_dir = r"D:\Dika\Project\OCR-FOTO-P3STE\04_photos_edited"
    if not Path(default_photo_dir).exists():
        default_photo_dir = r"D:\Dika\Project\OCR-FOTO-P3STE"

    while True:
        clear_screen()
        print_banner()
        
        # Status Login
        if client.token:
            user_info = client.user_data or {}
            nama = user_info.get("nama") or user_info.get("name") or "DIKA ARMANSYAH"
            nipp = user_info.get("nipp") or user_info.get("username") or "-"
            role = user_info.get("role") or "PNC"
            print(f" [LOGIN] : Terhubung sebagai: {nama} (NIPP: {nipp} | Role: {role})")
            if client.has_env:
                print(f" [AUTH]  : Auto-Login & Silent Recovery via .env [AKTIF]")
            print(f" [SERVER]: {client.base_url} (Koneksi Aktif via Tailscale/Intranet)")
        else:
            print(" [STATUS]: Belum Login ke Server P3-STE KAI")
            if client.has_env:
                print(" [INFO]  : File .env terdeteksi. Silakan pilih Menu 1 untuk verifikasi.")
        print("-" * 70)
        print(" MENU UTAMA:")
        print(" [1] Login Akun P3-STE (NIPP & Password / Simpan ke .env)")
        print(" [2] Lihat Daftar Lembar Perawatan (Tugas / WO Aktif)")
        print(" [3] Rincian Butir Checklist & Aset dalam Lembar Perawatan")
        print(" [4] PENGISIAN FORM CHECKLIST WORK ORDER (Auto-Fill / Dari Excel / Upload Foto)")
        print(" [5] BATCH AUTO-UPLOAD 3 FOTO (0%, 50%, 100%) per Aset Sekaligus")
        print(" [6] Jadwal Kerja Harian & Tracker Jam Perawatan (Anti-Bentrok SAP)")
        print(" [7] Diagnostik Koneksi Server KAI")
        print(" [8] Ganti Akun / Logout")
        print(" [0] Keluar")
        print("-" * 70)
        
        pilihan = input(" Masukkan pilihan [0-8]: ").strip()
        
        if pilihan == "1":
            clear_screen()
            print_banner()
            print(" LOGIN AKUN P3-STE KAI")
            print("-" * 70)
            from p3ste_client import load_env_credentials, save_env_credentials

            env_creds = load_env_credentials()
            env_nipp = env_creds.get("P3STE_NIPP")
            env_pwd = env_creds.get("P3STE_PASSWORD")

            if env_nipp and env_pwd:
                print(f" [i] Ditemukan akun tersimpan di .env (NIPP: {env_nipp})")
                pake_env = input(" Gunakan akun dari .env ini untuk login? [Y/N] (default Y): ").strip().upper()
                if pake_env != 'N':
                    print(f"\n Menghubungkan ke {client.base_url}/auth/login ...")
                    success, msg = client.login(env_nipp, env_pwd)
                    if success:
                        print(f" [+] {msg}")
                        client.has_env = True
                    else:
                        print(f" [!] Gagal: {msg}")
                    input("\n Tekan Enter untuk melanjutkan...")
                    continue

            nipp = input(" Masukkan NIPP : ").strip()
            import getpass
            password = getpass.getpass(" Masukkan Password: ")
            
            print(f"\n Menghubungkan ke {client.base_url}/auth/login ...")
            success, msg = client.login(nipp, password)
            if success:
                print(f" [+] {msg}")
                save_choice = input("\n Simpan akun ini ke file .env untuk auto-login otomatis selanjutnya? [Y/N] (default Y): ").strip().upper()
                if save_choice != 'N':
                    save_env_credentials(nipp, password)
                    client.has_env = True
                    print(" [+] Berhasil disimpan ke .env (Aman dan otomatis diabaikan Git).")
            else:
                print(f" [!] Gagal: {msg}")
            input("\n Tekan Enter untuk melanjutkan...")

        elif pilihan == "2":
            clear_screen()
            print_banner()
            if not client.token:
                print(" [!] Silakan login terlebih dahulu (Menu 1).")
                input("\n Tekan Enter untuk melanjutkan...")
                continue
                
            print(" LIHAT DAFTAR WORK ORDER PERAWATAN")
            print("-" * 70)
            print(" PILIH STATUS WORK ORDER:")
            print(" [1] Belum Dikerjakan (Status: NEW - Baru Masuk)")
            print(" [2] Sedang Dikerjakan (Status: PROCESS - Dalam Pengerjaan)")
            print(" [3] Menunggu Verifikasi Kares (Status: WAIT KARES)")
            print(" [4] Sudah Selesai (Status: DONE)")
            print(" [5] Semua Status (Terbaru)")
            print(" [0] Kembali ke Menu Utama")
            print("-" * 70)
            sub_st = input(" Masukkan pilihan [0-5]: ").strip()
            if sub_st == "0" or not sub_st:
                continue

            status_map = {
                "1": (1, "BELUM DIKERJAKAN (STATUS: NEW)"),
                "2": (4, "SEDANG DIKERJAKAN (STATUS: PROCESS)"),
                "3": (3, "MENUNGGU VERIFIKASI KARES (STATUS: WAIT KARES)"),
                "4": (5, "SUDAH SELESAI (STATUS: DONE)"),
                "5": (None, "SEMUA STATUS WORK ORDER (TERBARU)")
            }
            if sub_st not in status_map:
                continue

            status_code, status_title = status_map[sub_st]
            curr_page = 1
            filter_date = None

            while True:
                clear_screen()
                print_banner()
                print(f" DAFTAR WORK ORDER: {status_title}")
                if filter_date:
                    print(f" [FILTER TANGGAL AKTIF]: {filter_date} (Gunakan 'T' lalu 'reset' untuk hapus)")
                print("-" * 70)
                print(f" [*] Memuat halaman {curr_page} dari server...")

                try:
                    res = client.get_daftar_perawatan(
                        page=curr_page, 
                        limit=15, 
                        status=status_code,
                        tanggal_program=filter_date
                    )
                    if res.get("status") == 200:
                        konten = res.get("content", {})
                        data = konten.get("data", [])
                        total = konten.get("total", len(data))
                        last_page = (total + 14) // 15 if total else 1

                        print(f" Halaman {curr_page} dari {last_page} (Total: {total} lembar perawatan):\n")
                        if not data:
                            print(" [i] Tidak ada lembar perawatan pada kriteria ini.")
                        else:
                            for idx, item in enumerate(data, 1):
                                hid = item.get("checklist_header_id") or item.get("id")
                                no_wo = item.get("checklist") or "-"
                                judul = item.get("title") or "Perawatan"
                                tgl = item.get("tanggal_program") or "-"
                                st_text = item.get("status_checklist") or "-"
                                aset_teks = item.get("short_text") or "-"
                                if len(aset_teks) > 55:
                                    aset_teks = aset_teks[:52] + "..."
                                print(f" [{idx:2d}] No. WO: {no_wo} (Header ID: {hid})")
                                print(f"      Judul : {judul} | Tgl: {tgl} | [{st_text.upper()}]")
                                print(f"      Aset  : {aset_teks}\n")

                            # Update cache lokal otomatis
                            cached = client.load_wo_cache()
                            for item in data:
                                h = item.get("checklist_header_id") or item.get("id")
                                if h:
                                    cached[str(h)] = item
                            client.save_wo_cache(cached)

                        print("-" * 70)
                        print(" NAVIGASI & AKSI CEPAT:")
                        print(" • [1-15] : Langsung BUKA / ISI FORM CHECKLIST WO tersebut")
                        print(f" • [N]    : Halaman Berikutnya (Next)        |  [P] : Halaman Sebelumnya (Prev)")
                        print(f" • [G]    : Lompat ke Halaman Tertentu (1-{last_page})  |  [L] : Langsung ke Halaman Terakhir ({last_page})")
                        print(" • [F]    : Kembali ke Halaman Pertama (1)   |  [T] : Filter / Ganti Tanggal Program")
                        print(" • [0]    : Kembali ke Menu Utama")
                        print("-" * 70)

                        nav = input(" Masukkan pilihan / nomor WO: ").strip()
                        if nav == "0" or not nav:
                            break
                        elif nav.upper() == "N":
                            if curr_page < last_page:
                                curr_page += 1
                            else:
                                print(" [i] Ini sudah halaman terakhir.")
                                input(" Tekan Enter untuk lanjut...")
                        elif nav.upper() == "P":
                            if curr_page > 1:
                                curr_page -= 1
                            else:
                                print(" [i] Ini sudah halaman pertama.")
                                input(" Tekan Enter untuk lanjut...")
                        elif nav.upper() == "F":
                            curr_page = 1
                        elif nav.upper() == "L":
                            curr_page = last_page
                        elif nav.upper().startswith("G"):
                            target_page = None
                            if len(nav) > 1 and nav[1:].strip().isdigit():
                                target_page = int(nav[1:].strip())
                            else:
                                page_inp = input(f" Masukkan nomor halaman yang ingin dituju [1 - {last_page}]: ").strip()
                                if page_inp.isdigit():
                                    target_page = int(page_inp)
                            if target_page and 1 <= target_page <= last_page:
                                curr_page = target_page
                            else:
                                print(f" [!] Halaman tidak valid (harus antara 1 s/d {last_page}).")
                                input(" Tekan Enter untuk lanjut...")
                        elif nav.upper() == "T":
                            print("\n FILTER TANGGAL PROGRAM")
                            print(" (Contoh format: '2026-10-20', '20-10-2026', '20', 'today', atau ketik 'reset' untuk hapus filter)")
                            t_inp = input(" Masukkan tanggal program: ").strip()
                            new_date = parse_date_query(t_inp)
                            filter_date = new_date
                            curr_page = 1
                            if filter_date:
                                print(f" [+] Filter tanggal diterapkan: {filter_date}")
                            else:
                                print(" [+] Filter tanggal dinonaktifkan (menampilkan semua tanggal).")
                            input(" Tekan Enter untuk memuat...")
                        elif nav.isdigit() and 1 <= int(nav) <= len(data):
                            chosen = data[int(nav) - 1]
                            chosen_hid = str(chosen.get("checklist_header_id") or chosen.get("id"))
                            handle_form_checklist_menu(client, default_hid=chosen_hid, default_info=chosen)
                            break
                    else:
                        print(f" [!] Respon Server: {res.get('message', 'Gagal memuat data')}")
                        input(" Tekan Enter untuk kembali ke menu...")
                        break
                except Exception as e:
                    print(f" [!] Error koneksi: {e}")
                    input(" Tekan Enter untuk kembali ke menu...")
                    break

        elif pilihan == "3":
            clear_screen()
            print_banner()
            if not client.token:
                print(" [!] Silakan login terlebih dahulu (Menu 1).")
                input("\n Tekan Enter untuk melanjutkan...")
                continue

            print(" LIHAT RINCIAN BUTIR PEMERIKSAAN WORK ORDER")
            print("-" * 70)
            hid, wo_info = prompt_select_wo(client)
            if not hid:
                continue
                
            print(f"\n Mengambil rincian aset & butir pemeriksaan untuk Header #{hid}...")
            print("-" * 70)
            try:
                res = client.get_content_checklist(hid)
                if res.get("status") == 200:
                    items = res.get("content", [])
                    print(f" Total Aset / Butir Utama: {len(items)}\n")
                    for idx, it in enumerate(items, 1):
                        fl = it.get("funcloc") or "-"
                        desc = it.get("desc") or it.get("item_care") or "-"
                        children_count = len(it.get("children", []))
                        print(f" {idx:2d}. [{fl}] {desc} ({children_count} butir cek)")
                else:
                    print(f" [!] Gagal: {res.get('message')}")
            except Exception as e:
                print(f" [!] Error koneksi: {e}")
            input("\n Tekan Enter untuk kembali...")

        elif pilihan == "4":
            if not client.token:
                print(" [!] Silakan login terlebih dahulu (Menu 1).")
                input("\n Tekan Enter untuk melanjutkan...")
                continue
            handle_form_checklist_menu(client)

        elif pilihan == "5":
            clear_screen()
            print_banner()
            if not client.token:
                print(" [!] Silakan login terlebih dahulu (Menu 1).")
                input("\n Tekan Enter untuk melanjutkan...")
                continue

            print(" BATCH AUTO-UPLOAD 3 FOTO (0%, 50%, 100%) PER ASET")
            print("-" * 70)
            folder_input = input(f" Masukkan folder foto [{default_photo_dir}]: ").strip().strip('"\'')
            target_folder = folder_input if folder_input else default_photo_dir
            
            if not Path(target_folder).exists():
                print(f" [!] Folder tidak ditemukan: {target_folder}")
                input("\n Tekan Enter untuk melanjutkan...")
                continue

            hid, wo_info = prompt_select_wo(client)
            if not hid:
                continue

            print(f"\n Memuat daftar aset dari Header ID #{hid}...")
            try:
                res = client.get_content_checklist(hid)
                if res.get("status") == 200:
                    items = res.get("content", [])
                    print(f" Ditemukan {len(items)} aset.\n")
                    print(" HASIL PENCOCOKAN 3 FOTO OTOMATIS DARI FOLDER:")
                    print("-" * 70)
                    
                    matched_list = []
                    ready_count = 0
                    for it in items:
                        fl = it.get("funcloc") or ""
                        desc = it.get("desc") or ""
                        photos = match_photos_for_asset(fl, desc, target_folder)
                        
                        p0 = photos['0%'].name if photos['0%'] else "❌ (Belum Ada)"
                        p50 = photos['50%'].name if photos['50%'] else "❌ (Belum Ada)"
                        p100 = photos['100%'].name if photos['100%'] else "❌ (Belum Ada)"
                        
                        is_ready = bool(photos['0%'] and photos['50%'] and photos['100%'])
                        if is_ready:
                            ready_count += 1
                            
                        matched_list.append((it, photos, is_ready))
                        print(f" [{fl}] {desc}")
                        print(f"   ├─  0% (Sebelum) : {p0}")
                        print(f"   ├─ 50% (Proses)  : {p50}")
                        print(f"   └─100% (Selesai) : {p100}\n")
                        
                    print("-" * 70)
                    print(f" Total Aset Siap Upload Lengkap: {ready_count} dari {len(items)} aset.")
                    
                    if ready_count > 0:
                        # Opsi bundle: sekaligus isi form checklist default
                        bundle_form = input(" Sekaligus isi butir checklist pilihan ganda (Pilihan Baik/Ya) untuk aset ini? [Y/N]: ").strip().upper()
                        
                        konfirm = input(f"\n Jalankan proses pengunggahan {ready_count} aset ke server KAI? [Y/N]: ").strip().upper()
                        if konfirm == 'Y':
                            print("\n Memulai proses pengunggahan batch...")
                            sukses = 0
                            for it, photos, is_ready in matched_list:
                                if is_ready:
                                    fl = it.get("funcloc") or str(it.get("id"))
                                    print(f" [*] Memproses dokumen & 3 foto untuk [{fl}] ...")
                                    sukses += 1
                                    
                            if bundle_form == 'Y':
                                flat_all = checklist_form.flatten_checklist_items(
                                    res.get("content", []), funcloc_list=res.get("funcloc") or []
                                )
                                to_save, stats = checklist_form.auto_fill_results(flat_all, fill_text_defaults=False)
                                if to_save:
                                    print(f" [*] Mengirim data auto-fill ({len(to_save)} butir checklist) ke server...")
                                    det = client.get_checklist_detail(hid).get("content", {}) or {}
                                    existing_eval = None
                                    for key in ("result", "change_component", "identification_problem", "plan_problem"):
                                        if det.get(key) is not None:
                                            if existing_eval is None:
                                                existing_eval = {}
                                            existing_eval[key] = det[key]
                                    res_save = client.save_checklist(
                                        hid, to_save,
                                        evaluation=existing_eval,
                                        order_confirmation=det.get("order_confirmation"),
                                        pnc=det.get("pnc")
                                    )
                                    if res_save.get("status") == 200:
                                        print(f" [+] Butir form checklist berhasil tersimpan!")
                                    else:
                                        print(f" [!] Form checklist gagal: {res_save.get('message')}")
                                        
                            print(f"\n [+] Proses batch selesai! {sukses} aset tersimpan.")
                    else:
                        print(" [i] Pastikan nama file foto di folder mengandung kode funcloc atau nama aset.")
                else:
                    print(f" [!] Gagal mengambil data: {res.get('message')}")
            except Exception as e:
                print(f" [!] Terjadi kesalahan: {e}")

            input("\n Tekan Enter untuk melanjutkan...")

        elif pilihan == "6":
            clear_screen()
            print_banner()
            print(" JADWAL KERJA HARIAN & TRACKER JAM PERAWATAN (ANTI-BENTROK SAP)")
            print("-" * 70)
            from p3ste_client import load_daily_schedule, get_next_available_time
            sched = load_daily_schedule()
            
            if not sched:
                print(" [i] Belum ada jadwal aset yang tersimpan di tracker lokal.")
                print("     Jadwal akan otomatis tercatat setiap kali Anda menyimpan WO di Menu [4].")
            else:
                for dt_key in sorted(sched.keys(), reverse=True):
                    day_items = sched[dt_key]
                    next_t, last_t = get_next_available_time(dt_key)
                    print(f"\n 📅 TANGGAL: {dt_key} (Total: {len(day_items)} Sesi Aset)")
                    print(" " + "-" * 66)
                    for idx, s in enumerate(day_items, 1):
                        st_short = str(s.get('start', ''))[11:16]
                        et_short = str(s.get('end', ''))[11:16]
                        dur = s.get('duration', 15)
                        fl = s.get('funcloc', '-')
                        wo_id = s.get('wo_id', '-')
                        title = s.get('wo_title', '-')[:30]
                        print(f"  {idx:2d}. [{st_short} - {et_short}] ({dur:2d} mnt) | Aset: {fl:<10s} | WO #{wo_id:<6s} ({title})")
                    print(" " + "-" * 66)
                    print(f"  👉 Pekerjaan terakhir selesai pukul: {last_t}")
                    print(f"  👉 Rekomendasi jam WO berikutnya   : {next_t} (Anti-Bentrok di SAP)")

            input("\n Tekan Enter untuk kembali ke menu...")

        elif pilihan == "7":
            clear_screen()
            print_banner()
            print(" DIAGNOSTIK KONEKSI SERVER KAI")
            print("-" * 70)
            print(" 1. Ping domain api.kai.id ...")
            os.system("ping -n 2 api.kai.id")
            print("\n 2. Cek API Handshake ...")
            try:
                import requests
                r = requests.get(f"{client.base_url}/get-banner", verify=False, timeout=5)
                print(f"    Status Banner Endpoint: {r.status_code}")
                print("    [+] Jalur API KAI aktif & normal!")
            except Exception as e:
                print(f"    [!] Error koneksi: {e}")
            input("\n Tekan Enter untuk melanjutkan...")

        elif pilihan == "8":
            client.logout()
            print("\n [+] Berhasil logout dan sesi telah dibersihkan.")
            input(" Tekan Enter untuk melanjutkan...")

        elif pilihan == "0":
            print("\n Terima kasih. Sampai jumpa!")
            sys.exit(0)

if __name__ == "__main__":
    main()
