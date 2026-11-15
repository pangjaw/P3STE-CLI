import os
import csv
from pathlib import Path
from datetime import datetime

try:
    import openpyxl
    from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
    from openpyxl.utils import get_column_letter
    from openpyxl.worksheet.datavalidation import DataValidation
    HAS_OPENPYXL = True
except ImportError:
    HAS_OPENPYXL = False

def flatten_checklist_items(content_data, funcloc_list=None):
    """
    Mengubah struktur hierarki dari API /checklist/content menjadi daftar datar (flat)
    secara rekursif (mendukung sub-level berapapun seperti counter dan grounding).
    """
    flat_items = []
    
    if isinstance(content_data, dict):
        if not funcloc_list:
            funcloc_list = content_data.get("funcloc") or []
        content_data = content_data.get("content") or []

    if not isinstance(content_data, list):
        return flat_items

    default_fl = ""
    default_desc = ""
    if funcloc_list and isinstance(funcloc_list, list) and len(funcloc_list) > 0:
        default_fl = funcloc_list[0].get("id") or ""
        default_desc = funcloc_list[0].get("desc") or ""

    def recurse_extract(items, current_fl=default_fl, current_desc=default_desc, category="", parent_id=None):
        for item in items:
            p_id = item.get("id") or parent_id
            fl = item.get("funcloc") or current_fl
            desc = item.get("desc") or current_desc
            cat = category or item.get("item_care", "")
            
            sub_children = item.get("children", [])
            if sub_children:
                # Tambahkan penanda section jika ini level atas tanpa result_type
                if not item.get("result_type"):
                    flat_items.append({
                        "parent_id": p_id,
                        "funcloc": fl,
                        "asset_desc": desc,
                        "item_id": p_id,
                        "category": cat,
                        "item_care": item.get("item_care") or "",
                        "reference": item.get("reference") or "-",
                        "result_type": None, # section header
                        "current_result": None
                    })
                recurse_extract(sub_children, current_fl=fl, current_desc=desc, category=cat, parent_id=p_id)
            else:
                flat_items.append({
                    "parent_id": parent_id or p_id,
                    "funcloc": fl,
                    "asset_desc": desc,
                    "item_id": p_id,
                    "category": cat,
                    "item_care": item.get("item_care") or "",
                    "reference": item.get("reference") or "-",
                    "result_type": item.get("result_type"),
                    "current_result": item.get("result")
                })

    recurse_extract(content_data)
    return flat_items

def auto_fill_results(flat_items, fill_text_defaults=False):
    """
    Mengisi otomatis butir pilihan ganda:
    - 'ryt' -> 'Ya'
    - 'rbt' -> 'Baik'
    - 'text' -> Diisi acuan jika fill_text_defaults=True, atau dipertahankan.
    """
    result_list = []
    stats = {
        "total": len(flat_items),
        "ryt_filled": 0,
        "rbt_filled": 0,
        "text_filled": 0,
        "skipped_header": 0,
        "empty_text_needed": 0
    }
    
    for item in flat_items:
        rtype = item.get("result_type")
        item_id = item.get("item_id")
        funcloc = item.get("funcloc")
        curr = item.get("current_result")
        ref = item.get("reference") or ""
        
        if not rtype:
            # Header section / no input needed
            stats["skipped_header"] += 1
            continue
            
        chosen_val = curr
        if rtype == "ryt":
            chosen_val = "Ya"
            stats["ryt_filled"] += 1
        elif rtype == "rbt":
            chosen_val = "Baik"
            stats["rbt_filled"] += 1
        elif rtype == "text":
            if curr:
                chosen_val = curr
            elif fill_text_defaults:
                # Jika diminta auto-fill teks, gunakan acuan jika ada atau 'Baik'
                if ref and ref != "-" and len(ref) < 30:
                    chosen_val = ref
                else:
                    chosen_val = "Baik"
                stats["text_filled"] += 1
            else:
                stats["empty_text_needed"] += 1
                chosen_val = None
                
        if chosen_val is not None:
            result_list.append({
                "id": item_id,
                "funcloc": funcloc,
                "result": str(chosen_val),
                "item_care": item.get("item_care"),
                "result_type": rtype
            })
            
    return result_list, stats

def export_to_excel(checklist_header_id, title, flat_items, output_path):
    """
    Mengekspor daftar butir checklist ke file Excel (.xlsx) dengan styling rapi.
    """
    if not HAS_OPENPYXL:
        raise RuntimeError("Library openpyxl belum terinstal.")
        
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = f"WO_{checklist_header_id}"
    
    # Header Banner
    ws.merge_cells("A1:H1")
    title_cell = ws["A1"]
    title_cell.value = f"P3-STE LEMBAR PERAWATAN | WO #{checklist_header_id} - {title.upper()}"
    title_cell.font = Font(name="Calibri", size=13, bold=True, color="FFFFFF")
    title_cell.fill = PatternFill(start_color="1E3A8A", end_color="1E3A8A", fill_type="solid")
    title_cell.alignment = Alignment(horizontal="center", vertical="center")
    ws.row_dimensions[1].height = 32

    # Sub banner info
    ws.merge_cells("A2:H2")
    info_cell = ws["A2"]
    info_cell.value = f"Panduan: Isi kolom 'Hasil Pemeriksaan (Input)'. Nilai pilihan: Ya/- (tipe ryt), Baik/Rusak (tipe rbt), atau angka/teks."
    info_cell.font = Font(name="Calibri", size=10, italic=True, color="FFFFFF")
    info_cell.fill = PatternFill(start_color="3B82F6", end_color="3B82F6", fill_type="solid")
    info_cell.alignment = Alignment(horizontal="center", vertical="center")
    ws.row_dimensions[2].height = 20

    # Table Headers
    headers = [
        "No",
        "Funcloc",
        "Deskripsi Aset",
        "ID Butir",
        "Item Pemeriksaan",
        "Acuan / Standar Nilai",
        "Tipe Butir",
        "Hasil Pemeriksaan (Input)"
    ]
    
    ws.row_dimensions[4].height = 26
    header_fill = PatternFill(start_color="1E40AF", end_color="1E40AF", fill_type="solid")
    header_font = Font(name="Calibri", size=10, bold=True, color="FFFFFF")
    thin_border = Border(
        left=Side(style='thin', color='D1D5DB'),
        right=Side(style='thin', color='D1D5DB'),
        top=Side(style='thin', color='D1D5DB'),
        bottom=Side(style='thin', color='D1D5DB')
    )
    
    for col_idx, h_text in enumerate(headers, 1):
        c = ws.cell(row=4, column=col_idx, value=h_text)
        c.font = header_font
        c.fill = header_fill
        c.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
        c.border = thin_border
        
    # Highlight input header
    ws.cell(row=4, column=8).fill = PatternFill(start_color="B45309", end_color="B45309", fill_type="solid")

    # Data Validation Dropdowns
    dv_ryt = DataValidation(type="list", formula1='"Ya,-"', allow_blank=True)
    dv_rbt = DataValidation(type="list", formula1='"Baik,Rusak,Tidak Baik"', allow_blank=True)
    ws.add_data_validation(dv_ryt)
    ws.add_data_validation(dv_rbt)

    input_fill = PatternFill(start_color="FEF9C3", end_color="FEF9C3", fill_type="solid") # soft yellow

    row_idx = 5
    counter = 1
    for item in flat_items:
        rtype = item.get("result_type")
        if not rtype:
            # Section header row
            ws.merge_cells(start_row=row_idx, start_column=1, end_row=row_idx, end_column=8)
            sec_cell = ws.cell(row=row_idx, column=1, value=f">> {item.get('item_care', 'BAGIAN')} [{item.get('funcloc')}]")
            sec_cell.font = Font(name="Calibri", size=10, bold=True, color="1E3A8A")
            sec_cell.fill = PatternFill(start_color="E0E7FF", end_color="E0E7FF", fill_type="solid")
            sec_cell.alignment = Alignment(horizontal="left", vertical="center")
            ws.row_dimensions[row_idx].height = 22
            row_idx += 1
            continue
            
        type_label = "Pilihan Ya/- (ryt)" if rtype == "ryt" else ("Pilihan Baik/Rusak (rbt)" if rtype == "rbt" else "Isian Teks/Angka (text)")
        
        ws.cell(row=row_idx, column=1, value=counter).alignment = Alignment(horizontal="center", vertical="center")
        ws.cell(row=row_idx, column=2, value=item.get("funcloc")).alignment = Alignment(horizontal="center", vertical="center")
        ws.cell(row=row_idx, column=3, value=item.get("asset_desc")).alignment = Alignment(horizontal="left", vertical="center")
        ws.cell(row=row_idx, column=4, value=item.get("item_id")).alignment = Alignment(horizontal="center", vertical="center")
        ws.cell(row=row_idx, column=5, value=item.get("item_care")).alignment = Alignment(horizontal="left", vertical="center", wrap_text=True)
        ws.cell(row=row_idx, column=6, value=item.get("reference")).alignment = Alignment(horizontal="left", vertical="center", wrap_text=True)
        ws.cell(row=row_idx, column=7, value=type_label).alignment = Alignment(horizontal="center", vertical="center")
        
        # Kolom Input Hasil (Editable)
        curr_val = item.get("current_result")
        if rtype == "ryt" and curr_val in ["Tidak", "-", "tidak"]:
            curr_val = "-"
        cell_input = ws.cell(row=row_idx, column=8, value=curr_val or "")
        cell_input.fill = input_fill
        cell_input.alignment = Alignment(horizontal="center", vertical="center")
        cell_input.font = Font(name="Calibri", size=10, bold=True, color="000000")
        
        # Terapkan dropdown validation
        if rtype == "ryt":
            dv_ryt.add(cell_input)
        elif rtype == "rbt":
            dv_rbt.add(cell_input)

        # Borders
        for c_idx in range(1, 9):
            ws.cell(row=row_idx, column=c_idx).border = thin_border
            
        ws.row_dimensions[row_idx].height = 24
        row_idx += 1
        counter += 1

    # Auto Column Widths
    col_widths = {
        1: 6,   # No
        2: 14,  # Funcloc
        3: 28,  # Deskripsi
        4: 12,  # ID Butir
        5: 42,  # Item Care
        6: 30,  # Acuan
        7: 24,  # Tipe
        8: 26   # Input Hasil
    }
    for col_num, width in col_widths.items():
        ws.column_dimensions[get_column_letter(col_num)].width = width
        
    wb.save(output_path)
    return output_path

def import_from_excel(file_path):
    """
    Membaca berkas Excel hasil input pengguna dan mengembalikan list payload item yang siap dikirim.
    """
    if not HAS_OPENPYXL:
        raise RuntimeError("Library openpyxl belum terinstal.")
        
    wb = openpyxl.load_workbook(file_path, data_only=True)
    ws = wb.active
    
    parsed_items = []
    skipped_empty = 0
    kegiatan_data = {
        "result": "baik",
        "change_component": "-",
        "identification_problem": "-",
        "plan_problem": "-"
    }

    # Cari letak baris header secara dinamis (baris 1 s/d 10)
    header_row = None
    col_map = {}
    for r in range(1, 11):
        temp_map = {}
        for c in range(1, 15):
            val = str(ws.cell(row=r, column=c).value or "").strip().lower()
            if "id butir" in val or "item_id" in val or val == "id":
                temp_map["id"] = c
            elif "funcloc" in val:
                temp_map["funcloc"] = c
            elif "hasil pemeriksaan" in val or "input" in val or "hasil" in val:
                temp_map["result"] = c
            elif "item pemeriksaan" in val or "item_care" in val:
                temp_map["care"] = c
        if "id" in temp_map and "result" in temp_map:
            header_row = r
            col_map = temp_map
            break
            
    if not header_row or "id" not in col_map or "result" not in col_map:
        raise ValueError("Format file Excel tidak sesuai standar template P3-STE CLI.")

    fl_col = col_map.get("funcloc")

    for row in range(header_row + 1, ws.max_row + 1):
        item_id_val = ws.cell(row=row, column=col_map["id"]).value
        funcloc_val = ws.cell(row=row, column=fl_col).value if fl_col else ""
        result_val = ws.cell(row=row, column=col_map["result"]).value
        care_val = ws.cell(row=row, column=col_map.get("care", 5)).value or ""
        
        if not item_id_val:
            continue

        clean_fl = str(funcloc_val).strip() if funcloc_val else ""
        clean_res = str(result_val).strip() if result_val is not None else ""

        # Tangkap nilai evaluasi kegiatan
        id_str = str(item_id_val).strip().upper()
        if id_str == "KEGIATAN_HASIL":
            kegiatan_data["result"] = clean_res.lower() if clean_res else "baik"
            continue
        elif id_str == "KEGIATAN_KOMPONEN":
            kegiatan_data["change_component"] = clean_res if clean_res else "-"
            continue
        elif id_str == "KEGIATAN_MASALAH":
            kegiatan_data["identification_problem"] = clean_res if clean_res else "-"
            continue
        elif id_str == "KEGIATAN_RENCANA":
            kegiatan_data["plan_problem"] = clean_res if clean_res else "-"
            continue
            
        try:
            item_id = int(item_id_val)
        except ValueError:
            continue
            
        if clean_res:
            # Normalisasi nilai pilihan
            low = clean_res.lower()
            if low in ["ya", "y", "yes", "true", "ok"]:
                final_res = "Ya"
            elif low in ["tidak", "t", "no", "false", "-", "strip", "--"]:
                final_res = "-"
            elif low in ["baik", "b", "normal"]:
                final_res = "Baik"
            elif low in ["rusak", "tidak baik", "nok"]:
                final_res = "Rusak"
            else:
                final_res = clean_res
                
            parsed_items.append({
                "id": item_id,
                "funcloc": clean_fl,
                "result": final_res,
                "item_care": care_val
            })
        else:
            skipped_empty += 1
            
    return parsed_items, skipped_empty, kegiatan_data

def export_to_csv(checklist_header_id, flat_items, output_path):
    """
    Ekspor versi CSV sederhana
    """
    with open(output_path, "w", newline="", encoding="utf-8-sig") as f:
        writer = csv.writer(f)
        writer.writerow(["No", "Funcloc", "Deskripsi Aset", "ID Butir", "Item Pemeriksaan", "Acuan Nilai", "Tipe", "Hasil Pemeriksaan (Input)"])
        counter = 1
        for it in flat_items:
            rtype = it.get("result_type")
            if not rtype:
                continue
            writer.writerow([
                counter,
                it.get("funcloc"),
                it.get("asset_desc"),
                it.get("item_id"),
                it.get("item_care"),
                it.get("reference"),
                rtype,
                it.get("current_result") or ""
            ])
            counter += 1
    return output_path

def import_from_csv(file_path):
    """
    Membaca berkas CSV hasil input pengguna dan mengembalikan list payload item yang siap dikirim.
    """
    parsed_items = []
    skipped_empty = 0
    with open(file_path, "r", encoding="utf-8-sig") as f:
        reader = csv.reader(f)
        header = next(reader, None)
        if not header:
            return parsed_items, 0
        
        col_map = {}
        for idx, col in enumerate(header):
            c_low = col.lower().strip()
            if "id butir" in c_low or "item_id" in c_low or c_low == "id":
                col_map["id"] = idx
            elif "funcloc" in c_low:
                col_map["funcloc"] = idx
            elif "hasil" in c_low or "input" in c_low or "result" in c_low:
                col_map["result"] = idx
            elif "item" in c_low or "pemeriksaan" in c_low:
                col_map["care"] = idx
                
        id_idx = col_map.get("id", 3)
        fl_idx = col_map.get("funcloc", 1)
        res_idx = col_map.get("result", 7)
        care_idx = col_map.get("care", 4)
        
        for row in reader:
            if not row or len(row) <= max(id_idx, res_idx):
                continue
            id_val = row[id_idx].strip()
            fl_val = row[fl_idx].strip() if len(row) > fl_idx else ""
            res_val = row[res_idx].strip() if len(row) > res_idx else ""
            care_val = row[care_idx].strip() if len(row) > care_idx else ""
            
            if not id_val:
                continue
            try:
                item_id = int(id_val)
            except ValueError:
                continue
                
            if res_val:
                low = res_val.lower()
                if low in ["ya", "y", "yes", "true", "ok"]:
                    final_res = "Ya"
                elif low in ["tidak", "t", "no", "false"]:
                    final_res = "Tidak"
                elif low in ["baik", "b", "normal"]:
                    final_res = "Baik"
                elif low in ["rusak", "tidak baik", "nok"]:
                    final_res = "Rusak"
                else:
                    final_res = res_val
                parsed_items.append({
                    "id": item_id,
                    "funcloc": fl_val if (fl_val and fl_val != "-") else None,
                    "result": final_res,
                    "item_care": care_val
                })
            else:
                skipped_empty += 1
                
    return parsed_items, skipped_empty
