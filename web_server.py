import os
import sys
import io
import json
import base64
import urllib.parse
from http.server import HTTPServer, ThreadingHTTPServer, BaseHTTPRequestHandler
from pathlib import Path
from p3ste_client import P3SteClient, load_daily_schedule, save_daily_schedule, get_next_available_time, generate_order_confirmation
import checklist_form

PORT = 8765
client = P3SteClient()
# Sesi dianggap kosong sampai user memilih akun, walau session.json masih menyimpan token lama.
session_chosen = False

def is_logged_in():
    return session_chosen and client.check_auth()

def _get_accounts_file():
    tmp = Path("/tmp/accounts.json")
    if tmp.exists():
        return tmp
    local = Path(__file__).resolve().parent / "accounts.json"
    if local.exists():
        return local
    return local

def load_accounts():
    f = _get_accounts_file()
    if f.exists():
        try:
            return json.loads(f.read_text(encoding="utf-8"))
        except Exception:
            pass
    return {
        "active_nipp": "72347",
        "accounts": [
            {"nipp": "72347", "name": "DIKA ARMANSYAH", "password": "123472347Akiid!", "role": "PNC"},
            {"nipp": "75276", "name": "RAIHAN HERPIAN", "password": "@Raihanherpian01", "role": "PNC"}
        ]
    }

def save_accounts(data):
    content = json.dumps(data, indent=2)
    local = Path(__file__).resolve().parent / "accounts.json"
    try:
        local.write_text(content, encoding="utf-8")
    except OSError:
        try:
            Path("/tmp/accounts.json").write_text(content, encoding="utf-8")
        except Exception:
            pass

def ensure_active_account_login():
    accs = load_accounts()
    active_nipp = str(accs.get("active_nipp", "72347"))
    target = None
    for a in accs.get("accounts", []):
        if str(a.get("nipp")) == active_nipp:
            target = a
            break
    if not target and accs.get("accounts"):
        target = accs["accounts"][0]
        accs["active_nipp"] = str(target["nipp"])
        save_accounts(accs)
    
    if target and target.get("nipp") and target.get("password"):
        current_nipp = str(client.user_data.get("nipp")) if client.user_data else None
        if not client.token or current_nipp != str(target["nipp"]):
            ok, msg = client.login(target["nipp"], target["password"])
            if ok and client.user_data:
                target["name"] = client.user_data.get("nama") or target.get("name")
                save_accounts(accs)

try:
    ensure_active_account_login()
except Exception as e:
    print(f"[!] Warning ensure_active_account_login: {e}")

class P3SteHandler(BaseHTTPRequestHandler):
    def send_json(self, data, status=200):
        self.send_response(status)
        self.send_header('Content-Type', 'application/json; charset=utf-8')
        self.send_header('Access-Control-Allow-Origin', '*')
        self.send_header('Access-Control-Allow-Methods', 'GET, POST, OPTIONS')
        self.send_header('Access-Control-Allow-Headers', 'Content-Type')
        self.end_headers()
        self.wfile.write(json.dumps(data).encode('utf-8'))

    def do_OPTIONS(self):
        self.send_response(200)
        self.send_header('Access-Control-Allow-Origin', '*')
        self.send_header('Access-Control-Allow-Methods', 'GET, POST, OPTIONS')
        self.send_header('Access-Control-Allow-Headers', 'Content-Type')
        self.end_headers()

    def resolve_request_path(self):
        """
        Mendeteksi rute API yang diminta, baik di localhost maupun di Vercel Serverless.
        Mendukung rute langsung, x-forwarded-uri, query __path/path, dan fallback Vercel.
        """
        parsed_self = urllib.parse.urlparse(self.path)
        path = parsed_self.path
        qs = urllib.parse.parse_qs(parsed_self.query)

        # Periksa x-forwarded-uri (URL asli dari browser jika di-proxy)
        fwd_uri = self.headers.get('x-forwarded-uri')
        if fwd_uri:
            parsed_fwd = urllib.parse.urlparse(fwd_uri)
            if parsed_fwd.path and parsed_fwd.path not in ['/api/index', '/api/index.py', '/api', '/api/']:
                path = parsed_fwd.path
                fwd_qs = urllib.parse.parse_qs(parsed_fwd.query)
                for k, v in fwd_qs.items():
                    if k not in qs:
                        qs[k] = v

        # Jika path masih /api/index atau /api/index.py, ambil sub-path dari query param __path atau path
        if path in ['/api/index.py', '/api/index', '/api', '/api/']:
            sub = qs.get('__path', qs.get('path', ['']))[0]
            if sub:
                path = '/' + sub.lstrip('/')
                if not path.startswith('/api/'):
                    path = f"/api/{path.lstrip('/')}"

        return path, qs

    def do_GET(self):
        path, qs = self.resolve_request_path()

        # Root API status
        if path in ['/api', '/api/', '/api/index', '/api/index.py']:
            self.send_json({
                'status': 200,
                'service': 'P3-STE API Serverless Engine',
                'logged_in': is_logged_in(),
                'active_user': client.user_data if is_logged_in() else None
            })
            return

        # 1. API Status / Auth
        if path == '/api/status':
            user = client.user_data or {} if is_logged_in() else {}
            self.send_json({
                'logged_in': is_logged_in(),
                'user': user,
                'token': client.token[:10] + '...' if client.token else None,
                'has_env': getattr(client, 'has_env', False),
                'session_chosen': session_chosen
            })

        # 1b. API List Personil PNC dari Server KAI (/users)
        elif path == '/api/pnc-users':
            try:
                res = client.get_team_users()
                self.send_json(res)
            except Exception as e:
                self.send_json({'status': 500, 'message': str(e)}, status=500)

        # 1c. API List Accounts (Multi-Akun Teknisi)
        elif path == '/api/accounts':
            accs = load_accounts()
            active_nipp = str(accs.get("active_nipp", "72347"))
            sanitized = []
            for a in accs.get("accounts", []):
                sanitized.append({
                    "nipp": str(a.get("nipp")),
                    "name": a.get("name", "TEKNISI"),
                    "role": a.get("role", "PNC"),
                    "is_active": (str(a.get("nipp")) == active_nipp)
                })
            self.send_json({
                "status": 200,
                "active_nipp": active_nipp,
                "accounts": sanitized
            })

        # 2. API List WOs
        elif path == '/api/wos':
            page = int(qs.get('page', [1])[0])
            limit = min(25, max(1, int(qs.get('limit', [25])[0])))
            status = qs.get('status', [None])[0]
            date_filter = qs.get('date', [None])[0]
            type_filter = qs.get('type', [None])[0]
            rejected_only = qs.get('rejected', [None])[0] in ('1', 'true', 'True')
            # Rejected selalu berstatus 4 (process) di KAI; tidak ada kode status khusus.
            status_int = 4 if rejected_only else (int(status) if status and status.isdigit() else None)
            try:
                # ponytail: filter tipe sebelum paginasi; limit 5 halaman KAI untuk hindari hang
                # Upgrade path: implementasi filter di endpoint KAI atau cache prediktif multi-halaman
                raw_items = []
                total_from_kai = 0
                current_page = page
                pages_checked = 0
                max_pages = 5
                
                # Halaman pertama selalu diambil lebih dulu (书记 order & 401 check)
                res = client.get_daftar_perawatan(
                    page=current_page,
                    status=status_int,
                    tanggal_program=date_filter,
                    limit=limit
                )
                if not res or res.get('status') == 401 or 'content' not in res:
                    self.send_json({'status': 401, 'message': 'Token KAI kedaluwarsa. Login ulang.'}, status=401)
                    return

                def collect_page(res):
                    page_items = res.get('content', {}).get('data', [])
                    kept = []
                    if type_filter and type_filter in ['pemeriksaan', 'perawatan']:
                        for it in page_items:
                            title_upper = (it.get('title') or '').upper()
                            t_id = it.get('type_id')
                            if type_filter == 'pemeriksaan' and ('PEMERIKSAAN' in title_upper or t_id == 1):
                                kept.append(it)
                            elif type_filter == 'perawatan' and ('PERAWATAN' in title_upper or t_id == 2):
                                kept.append(it)
                    else:
                        kept = list(page_items)
                    return kept

                # Filter REJECTED: pindai halaman status 4 lalu saring is_rejected (client-side di server)
                if rejected_only:
                    first_total = res.get('content', {}).get('total', 0) or 0
                    scan_total_pages = min(max_pages, max(1, (first_total + limit - 1) // limit))
                    pages_res = {}
                    if scan_total_pages > 1:
                        pages_res = client.get_daftar_perawatan_pages_parallel(
                            list(range(2, scan_total_pages + 1)),
                            status=status_int,
                            tanggal_program=date_filter,
                            limit=limit
                        )
                    rejected_items = []
                    for p in range(1, scan_total_pages + 1):
                        r = res if p == 1 else pages_res.get(p)
                        if not r or r.get('status') == 401 or 'content' not in r:
                            continue
                        rejected_items.extend([it for it in collect_page(r) if it.get('is_rejected')])
                    start = max(0, (page - 1) * limit)
                    self.send_json({
                        'status': 200,
                        'content': {
                            'page': page,
                            'limit': limit,
                            'total': len(rejected_items),
                            'data': rejected_items[start:start + limit]
                        }
                    })
                    return

                raw_items.extend(collect_page(res))
                total_from_kai = res.get('content', {}).get('total', 0) or 0
                pages_checked = 1

                # Jika filter aktif dan belum cukup, ambil halaman lanjutan paralel
                if type_filter and type_filter in ['pemeriksaan', 'perawatan'] and len(raw_items) < limit:
                    first_items = res.get('content', {}).get('data', [])
                    max_page_avail = max(1, (total_from_kai + limit - 1) // limit) if total_from_kai else (page if first_items else page - 1)
                    candidate_pages = [p for p in range(page + 1, page + max_pages) if p <= max_page_avail]
                    pages_res = client.get_daftar_perawatan_pages_parallel(
                        candidate_pages,
                        status=status_int,
                        tanggal_program=date_filter,
                        limit=limit
                    )
                    for p in candidate_pages:
                        r = pages_res.get(p)
                        if not r or r.get('status') == 401 or 'content' not in r:
                            continue
                        raw_items.extend(collect_page(r))
                        if len(raw_items) >= limit:
                            break
                
                # Balas dengan items terkumpul dan total asli dari KAI
                self.send_json({
                    'status': 200,
                    'content': {
                        'page': page,
                        'limit': limit,
                        'total': total_from_kai,
                        'data': raw_items[:limit]
                    }
                })
            except Exception as e:
                self.send_json({'status': 500, 'message': str(e)}, status=500)

        # 3. API WO Detail & Items
        elif path == '/api/wo-detail':
            hid = qs.get('hid', [None])[0]
            if not hid:
                self.send_json({'status': 400, 'message': 'hid required'}, status=400)
                return
            try:
                det, cont = client.get_wo_detail_parallel(hid)
                flat = checklist_form.flatten_checklist_items(cont.get('content', []), funcloc_list=cont.get('funcloc') or [])
                self.send_json({
                    'status': 200,
                    'detail': det.get('content', {}),
                    'items': flat
                })
            except Exception as e:
                self.send_json({'status': 500, 'message': str(e)}, status=500)

        # 4. API Daily Schedule Tracker
        elif path == '/api/schedule':
            from datetime import datetime
            today_str = datetime.now().strftime('%Y-%m-%d')
            date_val = qs.get('date', [today_str])[0]
            sched = load_daily_schedule()
            next_t, last_t = get_next_available_time(date_val)
            self.send_json({
                'date': date_val,
                'items': sched.get(date_val, []),
                'suggested_start': next_t,
                'last_occupied': last_t
            })

        # 5. API Export Excel
        elif path == '/api/export-excel':
            hid = qs.get('hid', [None])[0]
            title = qs.get('title', [f'WO #{hid}'])[0]
            if not hid:
                self.send_json({'status': 400, 'message': 'hid required'}, status=400)
                return
            try:
                cont = client.get_content_checklist(hid)
                flat = checklist_form.flatten_checklist_items(cont.get('content', []), funcloc_list=cont.get('funcloc') or [])
                buf = io.BytesIO()
                checklist_form.export_to_excel(hid, title, flat, buf)

                # Kirim berkas excel langsung dari memori sebagai file download
                self.send_response(200)
                self.send_header('Content-Type', 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet')
                self.send_header('Content-Disposition', f'attachment; filename="WO_{hid}_form_checklist.xlsx"')
                self.end_headers()
                self.wfile.write(buf.getvalue())
            except Exception as e:
                self.send_json({'status': 500, 'message': str(e)}, status=500)

        # 6. API Scan Photos in Folder
        elif path == '/api/scan-photos':
            folder = qs.get('folder', [''])[0].strip('"\'')
            fl = qs.get('funcloc', [''])[0]
            desc = qs.get('desc', [''])[0]
            if not folder:
                self.send_json({'status': 400, 'message': 'folder path required'}, status=400)
                return
            p = Path(folder)
            if not p.exists() or not p.is_dir():
                self.send_json({'status': 404, 'message': f'Folder tidak ditemukan: {folder}', 'photos': []}, status=404)
                return
            
            from cli import match_photos_for_asset
            matched = match_photos_for_asset(fl, desc, folder)
            
            photos = []
            for prog, label in [(0, '0% (Sebelum)'), (50, '50% (Proses)'), (100, '100% (Selesai)')]:
                k = f"{prog}%"
                fpath = matched.get(k)
                if fpath and fpath.exists():
                    sb = fpath.stat().st_size
                    sz = f"{sb/1024:.1f} KB" if sb < 1024*1024 else f"{sb/(1024*1024):.2f} MB"
                    try:
                        from PIL import Image
                        im = Image.open(fpath)
                        if im.mode in ('RGBA', 'P'):
                            im = im.convert('RGB')
                        im.thumbnail((1280, 1280), Image.Resampling.LANCZOS)
                        buf = io.BytesIO()
                        im.save(buf, format='JPEG', quality=82, optimize=True)
                        b64_str = base64.b64encode(buf.getvalue()).decode('utf-8')
                    except Exception:
                        try:
                            b64_str = base64.b64encode(fpath.read_bytes()).decode('utf-8')
                        except Exception:
                            b64_str = ''
                    photos.append({
                        'progress': prog,
                        'label': label,
                        'filename': fpath.name,
                        'path': str(fpath.resolve()),
                        'size': sz,
                        'url': f"/api/photo-file?path={urllib.parse.quote(str(fpath.resolve()))}",
                        'b64': b64_str,
                        'found': True
                    })
                else:
                    photos.append({
                        'progress': prog,
                        'label': label,
                        'filename': '-',
                        'path': '',
                        'size': '-',
                        'url': '',
                        'found': False
                    })
            
            found_count = sum(1 for ph in photos if ph['found'])
            self.send_json({
                'status': 200,
                'folder': folder,
                'found_count': found_count,
                'photos': photos
            })

        # 7. API Serve Local Photo File
        elif path == '/api/photo-file':
            file_path_str = qs.get('path', [''])[0].strip('"\'')
            if not file_path_str:
                self.send_response(400)
                self.end_headers()
                return
            fp = Path(file_path_str)
            if not fp.exists() or not fp.is_file():
                self.send_response(404)
                self.end_headers()
                return
            ext = fp.suffix.lower()
            mime_map = {
                '.jpg': 'image/jpeg',
                '.jpeg': 'image/jpeg',
                '.png': 'image/png',
                '.webp': 'image/webp',
                '.gif': 'image/gif',
                '.bmp': 'image/bmp'
            }
            mime = mime_map.get(ext, 'application/octet-stream')
            try:
                content = fp.read_bytes()
                self.send_response(200)
                self.send_header('Content-Type', mime)
                self.send_header('Content-Length', str(len(content)))
                self.send_header('Cache-Control', 'public, max-age=3600')
                self.end_headers()
                self.wfile.write(content)
            except Exception as e:
                self.send_response(500)
                self.end_headers()

        # 8. API Proxy Server Photo (P3-STE Authorized Image)
        elif path == '/api/proxy-image':
            img_url = qs.get('url', [''])[0]
            if not img_url:
                self.send_response(400)
                self.end_headers()
                return
            try:
                res = client.request_with_retry('GET', img_url, timeout=20)
                if res.status_code == 200:
                    self.send_response(200)
                    self.send_header('Content-Type', res.headers.get('content-type', 'image/jpeg'))
                    self.send_header('Content-Length', str(len(res.content)))
                    self.send_header('Cache-Control', 'no-cache, no-store, must-revalidate')
                    self.send_header('Pragma', 'no-cache')
                    self.send_header('Expires', '0')
                    self.end_headers()
                    self.wfile.write(res.content)
                else:
                    self.send_response(res.status_code)
                    self.end_headers()
            except Exception:
                self.send_response(502)
                self.end_headers()

        # 9. Serve HTML App
        elif path == '/' or path == '/index.html' or path == '/app_gui.html':
            html_file = Path(__file__).resolve().parent / "app_gui.html"
            if html_file.exists():
                self.send_response(200)
                self.send_header('Content-Type', 'text/html; charset=utf-8')
                self.send_header('Cache-Control', 'no-cache, no-store, must-revalidate')
                self.send_header('Pragma', 'no-cache')
                self.send_header('Expires', '0')
                self.end_headers()
                self.wfile.write(html_file.read_bytes())
            else:
                self.send_response(404)
                self.end_headers()
        else:
            self.send_response(404)
            self.end_headers()

    def do_POST(self):
        try:
            path, qs = self.resolve_request_path()
            length = int(self.headers.get('Content-Length', 0))
            body = self.rfile.read(length)
            data = json.loads(body.decode('utf-8')) if body else {}

            # 1. API Login
            if path == '/api/login':
                nipp = data.get('nipp')
                pwd = data.get('password')
                ok, msg = client.login(nipp, pwd)
                self.send_json({'success': ok, 'message': msg, 'user': client.user_data})

            # 1b. API Switch Account
            elif path == '/api/accounts/switch':
                global session_chosen
                target_nipp = str(data.get("nipp", "")).strip()
                accs = load_accounts()
                target = next((a for a in accs.get("accounts", []) if str(a.get("nipp")) == target_nipp), None)
                if not target:
                    self.send_json({"status": 404, "message": f"Akun NIPP {target_nipp} tidak ditemukan di sistem."}, status=404)
                    return
                ok, msg = client.login(target["nipp"], target["password"])
                if ok:
                    session_chosen = True
                    accs["active_nipp"] = target["nipp"]
                    if client.user_data and client.user_data.get("nama"):
                        target["name"] = client.user_data.get("nama")
                    save_accounts(accs)
                    self.send_json({
                        "status": 200,
                        "message": f"Berhasil beralih ke akun {target.get('name')} (NIPP: {target['nipp']}).",
                        "user": client.user_data,
                        "active_nipp": target["nipp"],
                        "session_chosen": True
                    })
                else:
                    self.send_json({"status": 400, "message": f"Gagal login ke server KAI: {msg}"}, status=400)

            # 1c. API Save / Add / Edit Account
            elif path == '/api/accounts/save':
                nipp = str(data.get("nipp", "")).strip()
                pwd = str(data.get("password", "")).strip()
                accs = load_accounts()
                accounts_list = accs.get("accounts", [])
                existing = next((a for a in accounts_list if str(a.get("nipp")) == nipp), None)
            
                # Jika edit (NIPP ada) dan password kosong, pakai password tersimpan
                if existing and not pwd:
                    pwd = existing.get("password", "")
            
                if not nipp or not pwd:
                    self.send_json({"status": 400, "message": "NIPP dan Password wajib diisi."}, status=400)
                    return
            
                # Verifikasi langsung kredensial ke server KAI
                test_c = P3SteClient()
                ok, msg = test_c.login(nipp, pwd)
                if not ok:
                    self.send_json({"status": 400, "message": f"Kredensial tidak valid di server KAI: {msg}"}, status=400)
                    return
            
                u_name = test_c.user_data.get("nama") if test_c.user_data else (data.get("name") or "TEKNISI")
                u_role = test_c.user_data.get("role") if test_c.user_data else "PNC"
            
                if existing:
                    existing["password"] = pwd
                    existing["name"] = u_name
                    existing["role"] = u_role
                else:
                    accounts_list.append({
                        "nipp": nipp,
                        "password": pwd,
                        "name": u_name,
                        "role": u_role
                    })
                accs["accounts"] = accounts_list
                save_accounts(accs)
                self.send_json({
                    "status": 200,
                    "message": f"Akun {u_name} ({nipp}) berhasil disimpan & diverifikasi oleh server KAI.",
                    "account": {"nipp": nipp, "name": u_name, "role": u_role}
                })

            # 1d. API Delete Account
            elif path == '/api/accounts/delete':
                del_nipp = str(data.get("nipp", "")).strip()
                accs = load_accounts()
                accounts_list = accs.get("accounts", [])
                if len(accounts_list) <= 1:
                    self.send_json({"status": 400, "message": "Minimal harus ada 1 akun tersimpan."}, status=400)
                    return
            
                accs["accounts"] = [a for a in accounts_list if str(a.get("nipp")) != del_nipp]
                if str(accs.get("active_nipp")) == del_nipp:
                    new_active = accs["accounts"][0]
                    accs["active_nipp"] = new_active["nipp"]
                    client.login(new_active["nipp"], new_active["password"])
            
                save_accounts(accs)
                self.send_json({"status": 200, "message": f"Akun NIPP {del_nipp} berhasil dihapus."})

            # 1c. API Verify PPKA Organik (POST /otp/verify via sesi normal)
            elif path == '/api/ppka/confirm':
                if not isinstance(data, dict):
                    self.send_json({'status': 400, 'ok': False, 'result': 'invalid_request', 'found': False, 'message': 'Body JSON harus berupa object.'}, status=400)
                    return
                outcome = client.verify_ppka_organik(data.get('hid'), data.get('nipp'))
                result = outcome.get('result')
                if result == 'success':
                    self.send_json({
                        'status': 200,
                        'ok': True,
                        'result': 'success',
                        'found': True,
                        'message': outcome.get('message'),
                        'data': outcome.get('data')
                    })
                else:
                    status_map = {
                        'invalid_request': 400,
                        'rejected': 422,
                        'auth_expired': 401,
                        'malformed': 502,
                        'transport': 503
                    }
                    http_status = status_map.get(result, 502)
                    self.send_json({
                        'status': http_status,
                        'ok': False,
                        'result': result,
                        'found': False,
                        'message': outcome.get('message')
                    }, status=http_status)
                return

            # 2. API Save Checklist
            elif path == '/api/save-checklist':
                hid = data.get('hid')
                items = data.get('items', [])
                evaluation = data.get('evaluation')
                order_conf = data.get('order_confirmation')
                ppka = data.get('ppka')
                pnc = data.get('pnc', [])
                user_nipp = str(client.user_data.get('nipp') or '72347') if client.user_data else '72347'
                if not pnc:
                    pnc = [user_nipp]
                elif user_nipp not in pnc:
                    pnc.insert(0, user_nipp)
                submit_date = data.get('submit_date')
                base_date = data.get('base_date', '2026-10-20')
                wo_title = data.get('wo_title', f'WO #{hid}')
                latitude = data.get('latitude', '-6.597140')
                longitude = data.get('longitude', '106.790510')
                is_final = bool(data.get('is_final', False))
                m_checklist_id = data.get('m_checklist_id')
                tipe_kegiatan = data.get('tipe_kegiatan', 2)
                images = data.get('images')
                formatted_images = None
                if images is not None and isinstance(images, list):
                    formatted_images = []
                    for img_obj in images:
                        raw_b64 = img_obj.get('image', '')
                        if raw_b64.startswith('/api/') or not raw_b64:
                            self.send_json({'status': 400, 'message': 'Foto tidak valid: URL relatif atau data kosong.'}, status=400)
                            return
                        if raw_b64.startswith('http://') or raw_b64.startswith('https://'):
                            try:
                                f_res = client.request_with_retry('GET', raw_b64, timeout=20)
                            except Exception:
                                print('[!] Gagal mengunduh foto cloud sebelumnya.')
                                self.send_json({'status': 502, 'message': 'Gagal mengunduh foto cloud sebelumnya.'}, status=502)
                                return
                            if f_res.status_code != 200:
                                self.send_json({'status': 502, 'message': f'Gagal mengunduh foto cloud sebelumnya (HTTP {f_res.status_code}).'}, status=502)
                                return
                            raw_b64 = base64.b64encode(f_res.content).decode('utf-8')
                        elif ',' in raw_b64:
                            raw_b64 = raw_b64.split(',', 1)[1]

                        # Validasi base64 + format gambar sebelum kirim ke KAI
                        try:
                            img_bytes = base64.b64decode(raw_b64, validate=True)
                            if not img_bytes:
                                raise ValueError('empty')
                            try:
                                from PIL import Image
                                im = Image.open(__import__('io').BytesIO(img_bytes))
                                fmt = (im.format or '').upper()
                                if fmt != 'JPEG':
                                    if im.mode in ('RGBA', 'P'):
                                        im = im.convert('RGB')
                                    _buf = __import__('io').BytesIO()
                                    im.save(_buf, format='JPEG', quality=82)
                                    img_bytes = _buf.getvalue()
                            except ImportError:
                                pass
                            raw_b64 = base64.b64encode(img_bytes).decode('utf-8')
                        except Exception:
                            self.send_json({'status': 400, 'message': 'Foto tidak valid: base64 bukan gambar yang dapat dibaca.'}, status=400)
                            return

                        formatted_images.append({
                            'funcloc': img_obj.get('funcloc'),
                            'progress': int(img_obj.get('progress', 0)),
                            'image': raw_b64
                        })

                try:
                    res = client.save_checklist(
                        checklist_header_id=hid,
                        checklist_items=items,
                        evaluation=evaluation,
                        order_confirmation=order_conf,
                        ppka=ppka,
                        pnc=pnc,
                        submit_date=submit_date,
                        latitude=latitude,
                        longitude=longitude,
                        image_kegiatan=formatted_images,
                        m_checklist_id=m_checklist_id,
                        tipe_kegiatan=tipe_kegiatan,
                        is_final=is_final
                    )
                    if res.get('status') == 200 and order_conf:
                        save_daily_schedule(base_date, hid, wo_title, order_conf)
                    self.send_json(res)
                except Exception as e:
                    self.send_json({'status': 500, 'message': str(e)}, status=500)

            # 3. API Import Excel
            elif path == '/api/import-excel':
                file_b64 = data.get('file_data')
                filename = data.get('filename', 'upload.xlsx')
                if not file_b64:
                    self.send_json({'status': 400, 'message': 'file_data required'}, status=400)
                    return
                try:
                    # Decode and save to temp file
                    if ',' in file_b64:
                        file_b64 = file_b64.split(',', 1)[1]
                    file_bytes = base64.b64decode(file_b64)
                    temp_file = Path(f"_temp_{filename}")
                    temp_file.write_bytes(file_bytes)

                    parsed_items, skipped, kegiatan_data = checklist_form.import_from_excel(str(temp_file))
                    if temp_file.exists():
                        try: os.remove(temp_file)
                        except Exception: pass

                    self.send_json({
                        'status': 200,
                        'message': f'Berhasil membaca {len(parsed_items)} butir dari file Excel ({skipped} baris kosong).',
                        'items': parsed_items,
                        'kegiatan': kegiatan_data
                    })
                except Exception as e:
                    self.send_json({'status': 500, 'message': f'Gagal membaca Excel: {str(e)}'}, status=500)

            else:
                self.send_json({'status': 404, 'message': 'Not Found'}, status=404)
        except Exception as e:
            try:
                self.send_json({'status': 500, 'message': str(e)}, status=500)
            except Exception:
                pass


def run_server():
    server = ThreadingHTTPServer(('127.0.0.1', PORT), P3SteHandler)
    print(f"[*] P3-STE Web App Server berjalan di http://localhost:{PORT}")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    server.server_close()

if __name__ == '__main__':
    run_server()
