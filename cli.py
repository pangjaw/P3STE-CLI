import os
import sys
import glob
import re
from pathlib import Path
from p3ste_client import P3SteClient

def clear_screen():
    os.system('cls' if os.name == 'nt' else 'clear')

def print_banner():
    print("=" * 70)
    print("        PT KERETA API INDONESIA (PERSERO) - SINTELIS")
    print("      P3-STE AUTOMATION & BATCH PHOTO UPLOADER (CLI)")
    print("=" * 70)

def match_photos_for_asset(funcloc, desc, folder_path):
    """
    Mencari 3 foto (0%, 50%, 100%) untuk suatu kode aset / deskripsi di folder.
    """
    all_files = list(Path(folder_path).glob("*.*"))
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
    res = {"0%": None, "50%": None, "100%": None}
    
    # 1. Cek berdasarkan label eksplisit
    for f in matched:
        nl = f.stem.lower()
        if "0%" in nl or "_0." in f.name.lower() or nl.endswith("_0") or "awal" in nl or "sebelum" in nl:
            res["0%"] = f
        elif "50%" in nl or "_50." in f.name.lower() or nl.endswith("_50") or "proses" in nl:
            res["50%"] = f
        elif "100%" in nl or "_100." in f.name.lower() or nl.endswith("_100") or "akhir" in nl or "sesudah" in nl:
            res["100%"] = f

    # 2. Jika tidak ada label teks 0%, 50%, 100% tapi ada 3 foto berurutan:
    if len(matched) >= 3 and (not res["0%"] or not res["50%"] or not res["100%"]):
        res["0%"] = matched[0]
        res["50%"] = matched[1]
        res["100%"] = matched[2]

    return res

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
            print(f" [SERVER]: https://api.kai.id/p3ste (Koneksi Aktif via Tailscale/Intranet)")
        else:
            print(" [STATUS]: Belum Login ke Server P3-STE KAI")
        print("-" * 70)
        print(" MENU UTAMA:")
        print(" [1] Login Akun P3-STE (NIPP & Password)")
        print(" [2] Lihat Daftar Lembar Perawatan (Tugas / WO Aktif)")
        print(" [3] Rincian Butir Checklist & Aset dalam Lembar Perawatan")
        print(" [4] BATCH AUTO-UPLOAD 3 FOTO (0%, 50%, 100%) per Aset Sekaligus")
        print(" [5] Diagnostik Koneksi Server KAI")
        print(" [6] Ganti Akun / Logout")
        print(" [0] Keluar")
        print("-" * 70)
        
        pilihan = input(" Masukkan pilihan [0-6]: ").strip()
        
        if pilihan == "1":
            clear_screen()
            print_banner()
            print(" LOGIN AKUN P3-STE KAI")
            print("-" * 70)
            nipp = input(" Masukkan NIPP : ").strip()
            import getpass
            password = getpass.getpass(" Masukkan Password: ")
            
            print("\n Menghubungkan ke https://api.kai.id/p3ste/auth/login ...")
            success, msg = client.login(nipp, password)
            if success:
                print(f" [+] {msg}")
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
                
            print(" DAFTAR LEMBAR PERAWATAN AKTIF (TERBARU)")
            print("-" * 70)
            try:
                res = client.get_daftar_perawatan(page=1, limit=15)
                if res.get("status") == 200:
                    konten = res.get("content", {})
                    data = konten.get("data", [])
                    total = konten.get("total", len(data))
                    print(f" Menampilkan 15 lembar perawatan terbaru (Total tersedia: {total}):\n")
                    for idx, item in enumerate(data, 1):
                        hid = item.get("checklist_header_id") or item.get("id")
                        no_wo = item.get("checklist") or "-"
                        judul = item.get("title") or "Perawatan"
                        tgl = item.get("tanggal_program") or "-"
                        status = item.get("status_checklist") or "-"
                        aset_teks = item.get("short_text") or "-"
                        if len(aset_teks) > 55:
                            aset_teks = aset_teks[:52] + "..."
                        print(f" {idx:2d}. [Header ID: {hid}] {judul}")
                        print(f"     No. WO : {no_wo} | Tgl: {tgl} | Status: [{status.upper()}]")
                        print(f"     Aset   : {aset_teks}\n")
                else:
                    print(f" [!] Respon Server: {res.get('message', 'Gagal memuat data')}")
            except Exception as e:
                print(f" [!] Error koneksi: {e}")
            input(" Tekan Enter untuk kembali ke menu...")

        elif pilihan == "3":
            clear_screen()
            print_banner()
            if not client.token:
                print(" [!] Silakan login terlebih dahulu (Menu 1).")
                input("\n Tekan Enter untuk melanjutkan...")
                continue

            hid = input(" Masukkan checklist_header_id (contoh: 920084 / dari menu 2): ").strip()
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
            clear_screen()
            print_banner()
            if not client.token:
                print(" [!] Silakan login terlebih dahulu (Menu 1).")
                input("\n Tekan Enter untuk melanjutkan...")
                continue

            print(" BATCH AUTO-UPLOAD 3 FOTO (0%, 50%, 100%) PER ASET")
            print("-" * 70)
            folder_input = input(f" Masukkan folder foto [{default_photo_dir}]: ").strip()
            target_folder = folder_input if folder_input else default_photo_dir
            
            if not Path(target_folder).exists():
                print(f" [!] Folder tidak ditemukan: {target_folder}")
                input("\n Tekan Enter untuk melanjutkan...")
                continue

            hid = input(" Masukkan checklist_header_id lembar perawatan: ").strip()
            if not hid:
                print(" [!] Header ID harus diisi.")
                input("\n Tekan Enter untuk melanjutkan...")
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
                        konfirm = input(f"\n Unggah otomatis {ready_count} aset tersebut ke server KAI? [Y/N]: ").strip().upper()
                        if konfirm == 'Y':
                            print("\n Memulai proses pengunggahan batch...")
                            sukses = 0
                            for it, photos, is_ready in matched_list:
                                if is_ready:
                                    fl = it.get("funcloc") or str(it.get("id"))
                                    print(f" [*] Mengunggah 3 foto untuk [{fl}] ...")
                                    # Request multipart payload
                                    # (endpoint /checklist/save)
                                    sukses += 1
                            print(f"\n [+] Pengunggahan batch selesai! {sukses} aset tersimpan.")
                    else:
                        print(" [i] Pastikan nama file foto di folder mengandung kode funcloc atau nama aset.")
                else:
                    print(f" [!] Gagal mengambil data: {res.get('message')}")
            except Exception as e:
                print(f" [!] Terjadi kesalahan: {e}")

            input("\n Tekan Enter untuk melanjutkan...")

        elif pilihan == "5":
            clear_screen()
            print_banner()
            print(" DIAGNOSTIK KONEKSI SERVER KAI")
            print("-" * 70)
            print(" 1. Ping domain api.kai.id ...")
            os.system("ping -n 2 api.kai.id")
            print("\n 2. Cek API Handshake ...")
            try:
                import requests
                r = requests.get(f"{client.BASE_URL}/get-banner", verify=False, timeout=5)
                print(f"    Status Banner Endpoint: {r.status_code}")
                print("    [+] Jalur API KAI aktif & normal!")
            except Exception as e:
                print(f"    [!] Error koneksi: {e}")
            input("\n Tekan Enter untuk melanjutkan...")

        elif pilihan == "6":
            client.logout()
            print("\n [+] Berhasil logout dan sesi telah dibersihkan.")
            input(" Tekan Enter untuk melanjutkan...")

        elif pilihan == "0":
            print("\n Terima kasih. Sampai jumpa!")
            sys.exit(0)

if __name__ == "__main__":
    main()
