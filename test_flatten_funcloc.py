"""Cek flatten_checklist_items meneruskan funcloc utk WO tipe_form=1 (per-butir funcloc null).

Latar: API mengisi funcloc di level root utk sebagian WO (tipe_form=1) dan di level
butir utk sebagian lain (tipe_form=2). Bila call site hanya mengoper list content,
seluruh kolom funcloc jadi string kosong.

Jalankan: python test_flatten_funcloc.py
"""
import checklist_form as cf

# bentuk nyata /checklist/content WO 917378 (1 aset, tipe_form=1, funcloc per-butir null)
ONE_ASSET = {
    "funcloc": [{"id": "JPL10344", "desc": "JPL ELEKTRIK NO 28 CLT-BOO"}],
    "content": [
        {"id": 106018, "item_care": "PALANG DAN TIANG STATIF", "result_type": None, "funcloc": None,
         "children": [
             {"id": 106020, "item_care": "Barrier 1", "result_type": "rbt", "funcloc": None,
              "reference": "Kondisi baik, tegak dan kokoh", "children": []},
         ]},
        {"id": 106042, "item_care": "MEJA PELAYANAN", "result_type": "rbt", "funcloc": None,
         "reference": "Kondisi Baik", "children": []},
    ],
}

# 1. payload utuh (dict) -> funcloc root turun ke setiap butir
flat = cf.flatten_checklist_items(ONE_ASSET)
leaves = [i for i in flat if i["result_type"]]
assert len(leaves) == 2, f"harusnya 2 butir isian, dapat {len(leaves)}"
assert all(i["funcloc"] == "JPL10344" for i in flat), [i["funcloc"] for i in flat]

# 2. gaya call site: (content, funcloc_list=...) -> sama dengan bentuk dict
flat2 = cf.flatten_checklist_items(ONE_ASSET["content"], funcloc_list=ONE_ASSET["funcloc"])
assert [i["funcloc"] for i in flat2] == [i["funcloc"] for i in flat]

# 3. kompat lama: tanpa funcloc -> kosong, bukan crash
#    (menjaga agar call site yang lupa mengoper funcloc ketahuan lewat celah ini)
flat3 = cf.flatten_checklist_items(ONE_ASSET["content"])
assert {i["funcloc"] for i in flat3} == {""}

# 4. WO tipe_form=2: funcloc per-butir menang atas root
TWO = {"funcloc": [{"id": "ROOT", "desc": "root"}],
       "content": [{"id": 1, "item_care": "x", "result_type": "rbt", "funcloc": "PER_BUTIR",
                    "children": []}]}
assert cf.flatten_checklist_items(TWO)[0]["funcloc"] == "PER_BUTIR"

# 5. WO multi-aset: root jatuh ke aset pertama (batas: API tak memetakan butir->aset)
MULTI = {"funcloc": [{"id": "A", "desc": "aset A"}, {"id": "B", "desc": "aset B"}],
         "content": [{"id": 1, "item_care": "a", "result_type": "rbt", "funcloc": None,
                      "children": []}]}
f5 = cf.flatten_checklist_items(MULTI)
assert len(f5) == 1 and f5[0]["funcloc"] == "A"

# 6. funcloc_list eksplisit menang atas isi dict
OVERRIDE = cf.flatten_checklist_items(ONE_ASSET, funcloc_list=[{"id": "XXX", "desc": "override"}])
assert {i["funcloc"] for i in OVERRIDE} == {"XXX"}

print("OK - 6 cek lulus")
