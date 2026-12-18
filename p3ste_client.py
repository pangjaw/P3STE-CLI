import os
import io
import json
import requests
import urllib3
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

# Disable SSL warnings since internal KAI certificate may use internal CA
urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

BASE_URL = "https://api.kai.id/p3ste"
SESSION_FILE = Path(__file__).parent / "session.json"
WO_CACHE_FILE = Path(__file__).parent / "wo_cache.json"
KNOWN_PPKA_FILE = Path(__file__).parent / "known_ppka_cache.json"
ENV_FILE = Path(__file__).parent / ".env"

def load_known_ppka():
    """
    Memuat cache data PPKA terverifikasi server (termasuk unit Operasi stasiun).
    """
    if KNOWN_PPKA_FILE.exists():
        try:
            return json.loads(KNOWN_PPKA_FILE.read_text(encoding="utf-8"))
        except Exception:
            pass
    return {
        "60708": {
            "nipp": "60708",
            "name": "RIZKI SETIAWAN",
            "position": "Pengatur Perjalanan Kereta Api",
            "work_location": "Stasiun Bogor"
        }
    }

def save_known_ppka(data):
    """
    Menyimpan cache data PPKA terverifikasi ke known_ppka_cache.json.
    """
    try:
        KNOWN_PPKA_FILE.write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")
    except Exception:
        pass

def load_env_credentials():
    """
    Membaca NIPP dan Password dari Environment Variables sistem (Vercel / Cloud)
    atau dari file .env lokal jika ada.
    """
    creds = {}
    if os.environ.get("P3STE_NIPP"):
        creds["P3STE_NIPP"] = os.environ.get("P3STE_NIPP").strip()
    if os.environ.get("P3STE_PASSWORD"):
        creds["P3STE_PASSWORD"] = os.environ.get("P3STE_PASSWORD").strip()

    if ENV_FILE.exists():
        try:
            with open(ENV_FILE, "r", encoding="utf-8") as f:
                for line in f:
                    line = line.strip()
                    if not line or line.startswith("#") or "=" not in line:
                        continue
                    k, v = line.split("=", 1)
                    creds[k.strip()] = v.strip().strip("'\"")
        except Exception:
            pass
    return creds

def save_env_credentials(nipp, password):
    """
    Menyimpan NIPP dan Password ke file .env lokal.
    File .env otomatis diproteksi oleh .gitignore agar tidak terunggah ke Git.
    """
    try:
        with open(ENV_FILE, "w", encoding="utf-8") as f:
            f.write("# ========================================================\n")
            f.write("# P3STE-CLI Environment Configuration\n")
            f.write("# Berkas ini diproteksi oleh .gitignore (TIDAK terunggah ke Git)\n")
            f.write("# ========================================================\n\n")
            f.write(f"P3STE_NIPP={str(nipp).strip()}\n")
            f.write(f"P3STE_PASSWORD={str(password).strip()}\n")
        return True
    except Exception:
        return False

class P3SteClient:
    def __init__(self):
        self.base_url = BASE_URL
        self.session = requests.Session()
        self.session.verify = False
        self.token = None
        self.user_data = None
        self.has_env = False
        self.load_session()
        self.check_or_auto_login()

    def check_or_auto_login(self):
        """
        Mengecek apakah .env memiliki kredensial. Jika token kosong atau expired,
        otomatis melakukan login di background.
        """
        creds = load_env_credentials()
        nipp = creds.get("P3STE_NIPP")
        pwd = creds.get("P3STE_PASSWORD")
        if nipp and pwd:
            self.has_env = True
            # Jika belum ada token atau token sudah mati, login otomatis
            if not self.token or not self.check_auth():
                self.login(nipp, pwd)

    def request_with_retry(self, method, url, **kwargs):
        """
        Wrapper HTTP Request dengan auto-recovery jika token expired (401).
        Jika .env tersedia, otomatis re-login dan ulangi request 1 kali secara transparan.
        """
        kwargs.setdefault("timeout", 30)
        resp = self.session.request(method, url, **kwargs)
        
        # Cek apakah 401 Unauthenticated
        is_401 = (resp.status_code == 401)
        if not is_401:
            try:
                res_json = resp.json()
                if isinstance(res_json, dict) and res_json.get("status") == 401:
                    is_401 = True
            except Exception:
                pass

        if is_401:
            creds = load_env_credentials()
            nipp = creds.get("P3STE_NIPP")
            pwd = creds.get("P3STE_PASSWORD")
            if nipp and pwd:
                success, _ = self.login(nipp, pwd)
                if success:
                    resp = self.session.request(method, url, **kwargs)
        return resp

    def _new_worker_session(self):
        """Buat requests.Session ringan per-worker untuk request paralel aman."""
        s = requests.Session()
        s.verify = False
        if self.token:
            s.headers.update({
                "Authorization": f"Bearer {self.token}",
                "Accept": "application/json",
                "User-Agent": "P3STE-PC/1.0.0 (Windows NT)"
            })
        return s

    def _request_via_session(self, session, method, url, **kwargs):
        """Request via session worker; fallback ke request_with_retry bila 401."""
        kwargs.setdefault("timeout", 30)
        resp = session.request(method, url, **kwargs)
        if resp.status_code == 401:
            return self.request_with_retry(method, url, **kwargs)
        return resp

    def get_wo_detail_parallel(self, hid):
        """Ambil detail + content checklist secara paralel, kembalikan (det, cont)."""
        url_detail = f"{BASE_URL}/checklist/detail/{hid}"
        url_content = f"{BASE_URL}/checklist/content"

        def fetch(url, params=None):
            session = self._new_worker_session()
            try:
                resp = self._request_via_session(
                    session, "GET", url, params=params, timeout=15
                )
                return resp.json()
            finally:
                session.close()

        with ThreadPoolExecutor(max_workers=2) as ex:
            f_det = ex.submit(fetch, url_detail)
            f_cont = ex.submit(fetch, url_content, {"checklist_header_id": hid})
            return f_det.result(), f_cont.result()

    def get_daftar_perawatan_pages_parallel(self, pages, status=None, tanggal_program=None, limit=25):
        """Ambil beberapa halaman daftar WO secara paralel; kembalikan {page: res}."""
        url = f"{BASE_URL}/checklist"

        def fetch(page):
            session = self._new_worker_session()
            try:
                params = {"page": page, "limit": limit}
                if status is not None:
                    params["status"] = status
                if tanggal_program:
                    params["tanggal_program"] = str(tanggal_program)
                resp = self._request_via_session(
                    session, "GET", url, params=params, timeout=60
                )
                return page, resp.json()
            finally:
                session.close()

        results = {}
        with ThreadPoolExecutor(max_workers=2) as ex:
            futures = [ex.submit(fetch, p) for p in pages]
            for fut in futures:
                try:
                    page, res = fut.result()
                    results[page] = res
                except Exception as e:
                    print(f"[WARN] parallel page fetch failed: {e}")
        return results

    def load_session(self):
        tmp = Path("/tmp/session.json")
        target = tmp if tmp.exists() else SESSION_FILE
        if target.exists():
            try:
                with open(target, "r", encoding="utf-8") as f:
                    data = json.load(f)
                    self.token = data.get("token")
                    self.user_data = data.get("user")
                    if self.token:
                        self.session.headers.update({
                            "Authorization": f"Bearer {self.token}",
                            "Accept": "application/json",
                            "User-Agent": "P3STE-PC/1.0.0 (Windows NT)"
                        })
            except Exception:
                pass

    def save_session(self, token, user_data):
        self.token = token
        self.user_data = user_data
        self.session.headers.update({
            "Authorization": f"Bearer {self.token}",
            "Accept": "application/json",
            "User-Agent": "P3STE-PC/1.0.0 (Windows NT)"
        })
        payload = json.dumps({
            "token": token,
            "user": user_data
        }, indent=2)
        try:
            with open(SESSION_FILE, "w", encoding="utf-8") as f:
                f.write(payload)
        except OSError:
            try:
                with open("/tmp/session.json", "w", encoding="utf-8") as f:
                    f.write(payload)
            except Exception:
                pass

    def logout(self):
        self.token = None
        self.user_data = None
        for p in [SESSION_FILE, Path("/tmp/session.json")]:
            try:
                if p.exists():
                    p.unlink()
            except Exception:
                pass
        self.session.headers.pop("Authorization", None)

    def login(self, nipp, password):
        url = f"{BASE_URL}/auth/login"
        payload = {
            "nipp": str(nipp).strip(),
            "password": str(password).strip()
        }
        try:
            resp = self.request_with_retry("POST", url, json=payload, timeout=30)
            res_json = resp.json()
        except Exception as e:
            return False, f"KAI tidak merespons (timeout/koneksi): {e}"

        if resp.status_code == 200 and res_json.get("status") == 200:
            content = res_json.get("content", {})
            token = content.get("token") or content.get("access_token")
            user = content.get("user") or content
            self.save_session(token, user)
            return True, "Login Berhasil!"
        else:
            msg = res_json.get("message", "Gagal login. Periksa NIPP / Password Anda.")
            return False, msg

    def check_auth(self):
        if not self.token:
            return False
        try:
            resp = self.session.get(f"{BASE_URL}/get-banner", timeout=10)
            return resp.status_code == 200
        except Exception:
            return False

    def load_wo_cache(self):
        """
        Memuat mapping cache Work Order dari wo_cache.json
        """
        if WO_CACHE_FILE.exists():
            try:
                with open(WO_CACHE_FILE, "r", encoding="utf-8") as f:
                    data = json.load(f)
                    items = data.get("items", [])
                    return {str(it.get("checklist_header_id")): it for it in items if it.get("checklist_header_id")}
            except Exception:
                pass
        return {}

    def save_wo_cache(self, items_dict):
        """
        Menyimpan daftar Work Order ke wo_cache.json
        """
        try:
            with open(WO_CACHE_FILE, "w", encoding="utf-8") as f:
                json.dump({"items": list(items_dict.values())}, f, indent=2)
        except Exception:
            pass

    def sync_wo_cache(self, max_pages=5, limit=25):
        """
        Mengambil beberapa halaman daftar perawatan dari server KAI dan memperbarui cache lokal
        """
        cached = self.load_wo_cache()
        for page in range(1, max_pages + 1):
            try:
                resp = self.get_daftar_perawatan(page=page, limit=limit)
                data = resp.get("content", {}).get("data", [])
                if not data:
                    break
                for d in data:
                    hid = d.get("checklist_header_id")
                    if hid:
                        s_hid = str(hid)
                        cached[s_hid] = {
                            "checklist_header_id": hid,
                            "checklist": d.get("checklist") or "",
                            "title": d.get("title") or "",
                            "tanggal_program": d.get("tanggal_program") or "",
                            "status_checklist": d.get("status_checklist") or "",
                            "short_text": d.get("short_text") or ""
                        }
            except Exception:
                break
        self.save_wo_cache(cached)
        return len(cached)

    def search_wo(self, query, auto_sync=True):
        """
        Mencari lembar perawatan berdasarkan query:
        - Angka nomor WO (misal: '3495', '3496', '3457')
        - String nomor WO lengkap (misal: '3495/KP.401/X/D.1/OSV/2026')
        - Header ID (misal: '910530', '910533')
        - Kata kunci judul perawatan / aset
        """
        q = str(query).strip().lower()
        if not q:
            return []

        if q.startswith("wo "):
            q = q[3:].strip()
        elif q.startswith("#"):
            q = q[1:].strip()

        cached = self.load_wo_cache()

        def do_match(items):
            matches = []
            for it in items.values():
                hid = str(it.get("checklist_header_id") or "").lower()
                chk = str(it.get("checklist") or "").lower()
                ttl = str(it.get("title") or "").lower()
                stxt = str(it.get("short_text") or "").lower()

                # 1. Exact match on Header ID
                if q == hid:
                    return [it]
                # 2. Match on WO number prefix (e.g. '3495' matches '3495/...')
                if chk.startswith(q + "/") or chk.startswith(q):
                    matches.append(it)
                # 3. Substring match
                elif q in chk or q in hid:
                    matches.append(it)
                elif not q.isdigit() and (q in ttl or q in stxt):
                    matches.append(it)
            return matches

        res = do_match(cached)
        if res:
            return res

        # Jika belum ada di cache lokal, sinkronkan dari server lalu cari ulang
        if auto_sync:
            self.sync_wo_cache(max_pages=8, limit=25)
            cached = self.load_wo_cache()
            res = do_match(cached)
            if res:
                return res

        # Jika query adalah 6+ digit angka (kemungkinan direct checklist_header_id)
        if q.isdigit() and len(q) >= 6:
            try:
                detail = self.get_checklist_detail(int(q))
                if detail.get("status") == 200 and detail.get("content"):
                    item = {
                        "checklist_header_id": int(q),
                        "checklist": f"WO #{q}",
                        "title": "Pemeriksaan Perawatan",
                        "tanggal_program": "-",
                        "status_checklist": "process",
                        "short_text": "-"
                    }
                    cached[q] = item
                    self.save_wo_cache(cached)
                    return [item]
            except Exception:
                pass

        return []

    def get_daftar_perawatan(self, page=1, limit=15, status=None, category_id=None, tanggal_program=None, start_date=None, end_date=None):
        """
        Endpoint resmi checklist perawatan
        status:
          1 = NEW (Belum dikerjakan / Baru)
          2 = WAIT KAUR (Menunggu verifikasi Kaur; Pemeriksaan -> wait qc)
          3 = WAIT KARES (Menunggu verifikasi Kares)
          4 = PROCESS (Sedang dikerjakan)
          5 = DONE (Selesai)
        """
        url = f"{BASE_URL}/checklist"
        params = {
            "page": page,
            "limit": limit
        }
        if status is not None:
            params["status"] = status
        if category_id is not None:
            params["category_id"] = category_id
        if tanggal_program:
            params["tanggal_program"] = str(tanggal_program)
        if start_date:
            params["start_date"] = str(start_date)
        if end_date:
            params["end_date"] = str(end_date)

        resp = self.request_with_retry("GET", url, params=params, timeout=60)
        return resp.json()

    def get_content_checklist(self, checklist_header_id):
        """
        Mengambil detail aset & butir checklist
        """
        url = f"{BASE_URL}/checklist/content"
        params = {
            "checklist_header_id": checklist_header_id
        }
        resp = self.request_with_retry("GET", url, params=params, timeout=15)
        return resp.json()

    def get_checklist_detail(self, checklist_header_id):
        """
        Mengambil metadata detail lembar checklist (petugas pnc, foto, evaluasi, waktu)
        """
        url = f"{BASE_URL}/checklist/detail/{checklist_header_id}"
        resp = self.request_with_retry("GET", url, timeout=15)
        return resp.json()

    def get_team_users(self):
        """
        Mengambil daftar rekan personil teknisi / pegawai satu resor dari server KAI (/users)
        """
        url = f"{BASE_URL}/users"
        resp = self.request_with_retry("GET", url, timeout=15)
        return resp.json()

    def verify_ppka_organik(self, hid, nipp):
        """
        Verifikasi PPKA Organik ke POST /otp/verify memakai sesi login normal.
        Tidak memanggil save/done checklist dan tidak mengirim PNC.
        Hasil: dict dengan result success/rejected/auth_expired/malformed/transport/invalid_request.
        """
        def normalize_nipp(value):
            if isinstance(value, bool):
                return None
            if isinstance(value, int):
                return str(value) if value >= 0 else None
            if isinstance(value, str):
                s = value.strip()
                if s and s.isascii() and s.isdigit():
                    return s
            return None

        target_nipp = normalize_nipp(nipp)
        if target_nipp is None:
            return {"result": "invalid_request", "ok": False, "message": "NIPP wajib berupa angka."}

        if isinstance(hid, bool):
            hid_val = None
        elif isinstance(hid, int):
            hid_val = hid if hid > 0 else None
        elif isinstance(hid, str):
            s = hid.strip()
            if s and s.isascii() and s.isdigit():
                hid_val = int(s)
                if hid_val <= 0:
                    hid_val = None
            else:
                hid_val = None
        else:
            hid_val = None
        if hid_val is None:
            return {"result": "invalid_request", "ok": False, "message": "HID checklist wajib berupa bilangan positif."}

        payload = {
            "checklist_header": {"id": hid_val},
            "officer": {"type": "organic", "nipp": target_nipp}
        }
        try:
            resp = self.request_with_retry("POST", f"{BASE_URL}/otp/verify", json=payload, timeout=15)
        except requests.exceptions.RequestException:
            return {"result": "transport", "ok": False, "message": "Gagal menghubungi server KAI saat verifikasi PPKA."}

        if resp.status_code == 401:
            return {"result": "auth_expired", "ok": False, "message": "Sesi login KAI berakhir. Silakan login ulang."}
        if resp.status_code >= 500:
            return {"result": "transport", "ok": False, "message": f"Server KAI mengalami gangguan saat verifikasi PPKA (HTTP {resp.status_code})."}

        malformed_msg = "Respons verifikasi PPKA dari server KAI tidak valid."
        try:
            body = resp.json()
        except ValueError:
            return {"result": "malformed", "ok": False, "message": malformed_msg}
        if not isinstance(body, dict):
            return {"result": "malformed", "ok": False, "message": malformed_msg}

        upstream_status = body.get("status")
        if isinstance(upstream_status, bool) or not isinstance(upstream_status, int):
            return {"result": "malformed", "ok": False, "message": malformed_msg}
        if upstream_status == 401:
            return {"result": "auth_expired", "ok": False, "message": "Sesi login KAI berakhir. Silakan login ulang."}
        if upstream_status != 200:
            message = body.get("message")
            if not isinstance(message, str) or not message.strip():
                message = "Permintaan verifikasi PPKA ditolak server KAI."
            return {"result": "rejected", "ok": False, "message": message}
        if resp.status_code != 200:
            return {"result": "malformed", "ok": False, "message": malformed_msg}

        content = body.get("content")
        if not isinstance(content, dict):
            return {"result": "malformed", "ok": False, "message": malformed_msg}
        c_nipp = normalize_nipp(content.get("nipp"))
        nama_raw = content.get("nama")
        jabatan_raw = content.get("jabatan")
        email_raw = content.get("email")
        if (
            c_nipp is None or c_nipp != target_nipp
            or not isinstance(nama_raw, str) or not nama_raw.strip()
            or not isinstance(jabatan_raw, str) or not jabatan_raw.strip()
            or (email_raw is not None and not isinstance(email_raw, str))
        ):
            return {
                "result": "malformed",
                "ok": False,
                "message": "Profil PPKA pada respons server KAI tidak valid atau tidak cocok dengan NIPP."
            }
        nama = nama_raw.strip()
        jabatan = jabatan_raw.strip()
        email = email_raw.strip() if isinstance(email_raw, str) else ""
        message = body.get("message")
        if not isinstance(message, str) or not message.strip():
            message = "PPKA Organik terverifikasi."
        return {
            "result": "success",
            "ok": True,
            "message": message,
            "data": {
                "nipp": c_nipp,
                "nama": nama,
                "jabatan": jabatan,
                "email": email
            }
        }

    def save_checklist(self, checklist_header_id, checklist_items, start_time=None, 
                       longitude="106.8", latitude="-6.2", evaluation=None,
                       order_confirmation=None, ppka=None, pnc=None, submit_date=None,
                       image_kegiatan=None, end_time=None, m_checklist_id=None,
                       tipe_kegiatan=2, is_final=False):
        """
        Menyimpan atau mengirim final (/checklist/done) butir checklist, activity (evaluasi),
        order confirmation (jam), ppka, pnc, submit_date, dan image_kegiatan.
        """
        tk_val = int(tipe_kegiatan or 2)
        if not start_time:
            if order_confirmation and len(order_confirmation) > 0 and order_confirmation[0].get("actual_start_date"):
                start_time = order_confirmation[0].get("actual_start_date")
            else:
                from datetime import datetime
                start_time = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

        if not end_time and order_confirmation and len(order_confirmation) > 0:
            end_time = order_confirmation[-1].get("actual_end_date")

        header_data = {
            "id": int(checklist_header_id),
            "start": str(start_time),
            "longitude": str(longitude),
            "latitude": str(latitude),
            "tipe_kegiatan": tk_val
        }
        if end_time:
            header_data["end"] = str(end_time)
        if m_checklist_id is not None and str(m_checklist_id).strip().isdigit():
            header_data["m_checklist_id"] = int(m_checklist_id)

        activity_data = None
        if evaluation and isinstance(evaluation, dict):
            res_map = {"baik": "Baik", "tidak baik": "Tidak Baik", "-": "-"}
            res_val = res_map.get(str(evaluation.get("result", "baik")).strip().lower(), "-")
            activity_data = {
                "result": res_val,
                "change_component": str(evaluation.get("change_component") or "").strip() or "-",
                "identification_problem": str(evaluation.get("identification_problem") or "").strip() or "-",
                "plan_problem": str(evaluation.get("plan_problem") or "").strip() or "-"
            }

        officer_payload = None
        if ppka and isinstance(ppka, dict):
            p_type = str(ppka.get("type", "organic")).strip().lower()
            if "non" in p_type:
                officer_payload = {
                    "type": "non organic",
                    "name": str(ppka.get("name") or "PPKA"),
                    "email": str(ppka.get("email") or "-")
                }
            else:
                nipp_str = str(ppka.get("nipp", "")).strip()
                if nipp_str:
                    officer_payload = {
                        "type": "organic",
                        "nipp": nipp_str,
                        "name": ppka.get("name"),
                        "position": ppka.get("position") or "Pengatur Perjalanan Kereta Api"
                    }
            if officer_payload:
                header_data["ppka"] = officer_payload

        if submit_date:
            header_data["submit_date"] = str(submit_date)

        payload = {
            "checklist_header": header_data,
            "checklist": checklist_items,
            "tipe_kegiatan": tk_val
        }

        if activity_data is not None:
            payload["activity"] = activity_data

        if order_confirmation:
            payload["order_confirmation"] = order_confirmation

        if officer_payload:
            payload["ppka"] = officer_payload
            payload["officer"] = officer_payload

        if pnc:
            norm_pnc = []
            for p in pnc:
                val = p.get("nipp") if isinstance(p, dict) else p
                s_val = str(val or "").strip()
                if s_val.isdigit():
                    norm_pnc.append(int(s_val))
            if norm_pnc:
                payload["pnc"] = norm_pnc

        if submit_date:
            payload["submit_date"] = str(submit_date)

        if longitude is not None:
            payload["longitude"] = str(longitude)
        if latitude is not None:
            payload["latitude"] = str(latitude)

        if image_kegiatan is not None:
            payload["image_kegiatan"] = image_kegiatan

        endpoint = "done" if is_final else "save"
        resp = self.request_with_retry("POST", f"{BASE_URL}/checklist/{endpoint}", json=payload, timeout=45)
        res_json = resp.json()
        if res_json.get("status") == 200 and officer_payload and officer_payload.get("type") == "organic":
            o_nipp = officer_payload.get("nipp")
            if o_nipp and officer_payload.get("name"):
                cache = load_known_ppka()
                if o_nipp not in cache or not cache[o_nipp].get("name"):
                    cache[o_nipp] = {
                        "nipp": o_nipp,
                        "name": officer_payload.get("name"),
                        "position": officer_payload.get("position") or "Pengatur Perjalanan Kereta Api",
                        "work_location": "Stasiun"
                    }
                    save_known_ppka(cache)
        return res_json

    def upload_foto_aset(self, endpoint_url, fields, files):
        resp = self.session.post(endpoint_url, data=fields, files=files, timeout=45)
        return resp.json()

def generate_order_confirmation(funcloc_list, base_date_str="2026-10-20", start_hour=7, start_minute=0, default_duration_minutes=15, custom_start_time=None):
    """
    Menghasilkan list order_confirmation berurutan untuk setiap funcloc
    (Default: mulai 07:00, 15 menit per aset).
    Contoh:
    Aset 1: 07:00 - 07:15 (15 menit)
    Aset 2: 07:16 - 07:31 (15 menit)
    """
    from datetime import datetime, timedelta
    
    if custom_start_time and ":" in str(custom_start_time):
        try:
            sp = str(custom_start_time).strip().split(":")
            start_hour = int(sp[0])
            start_minute = int(sp[1])
        except Exception:
            pass

    try:
        parts = [int(p) for p in str(base_date_str).replace("/", "-").split("-") if p.isdigit()]
        if len(parts) == 3:
            if parts[0] > 1000: # YYYY-MM-DD
                dt_base = datetime(parts[0], parts[1], parts[2], start_hour, start_minute, 0)
            else: # DD-MM-YYYY
                dt_base = datetime(parts[2], parts[1], parts[0], start_hour, start_minute, 0)
        else:
            dt_base = datetime.now().replace(hour=start_hour, minute=start_minute, second=0)
    except Exception:
        dt_base = datetime.now().replace(hour=start_hour, minute=start_minute, second=0)

    cur_time = dt_base
    order_conf = []
    
    for item in funcloc_list:
        fl_id = item.get("id") if isinstance(item, dict) else (item.get("funcloc") if isinstance(item, dict) else str(item))
        if not fl_id:
            continue
            
        t_start = cur_time
        t_end = t_start + timedelta(minutes=default_duration_minutes)
        
        order_conf.append({
            "funcloc": fl_id,
            "actual_start_date": t_start.strftime("%Y-%m-%d %H:%M:%S"),
            "actual_end_date": t_end.strftime("%Y-%m-%d %H:%M:%S"),
            "waktu_pekerjaan": default_duration_minutes
        })
        
        # Jeda 1 menit ke aset berikutnya
        cur_time = t_end + timedelta(minutes=1)
        
    return order_conf

def _get_daily_schedule_file():
    tmp = Path("/tmp/daily_schedule.json")
    if tmp.exists():
        return tmp
    local = Path(__file__).resolve().parent / "daily_schedule.json"
    if local.exists():
        return local
    return local

def load_daily_schedule():
    """
    Memuat tracker riwayat jam yang sudah terisi per tanggal (daily_schedule.json)
    """
    import json
    sched_file = _get_daily_schedule_file()
    if sched_file.exists():
        try:
            with open(sched_file, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            return {}
    return {}

def save_daily_schedule(date_str, wo_id, wo_title, order_conf_items):
    """
    Menyimpan atau memperbarui riwayat jam kerja yang terisi pada tanggal tertentu
    """
    import json
    sched = load_daily_schedule()
    d_key = str(date_str)[:10]
    if d_key not in sched:
        sched[d_key] = []
        
    # Hapus entri lama untuk WO yang sama jika ada update
    sched[d_key] = [item for item in sched[d_key] if str(item.get("wo_id")) != str(wo_id)]
    
    for oc in order_conf_items:
        sched[d_key].append({
            "wo_id": str(wo_id),
            "wo_title": wo_title,
            "funcloc": oc.get("funcloc"),
            "start": oc.get("actual_start_date"),
            "end": oc.get("actual_end_date"),
            "duration": oc.get("waktu_pekerjaan")
        })
        
    # Urutkan berdasarkan waktu mulai
    sched[d_key].sort(key=lambda x: str(x.get("start", "")))
    
    payload = json.dumps(sched, indent=2)
    local = Path(__file__).resolve().parent / "daily_schedule.json"
    try:
        with open(local, "w", encoding="utf-8") as f:
            f.write(payload)
    except OSError:
        try:
            with open("/tmp/daily_schedule.json", "w", encoding="utf-8") as f:
                f.write(payload)
        except Exception:
            pass

def get_next_available_time(date_str):
    """
    Menghitung jam rekomendasi berikutnya dari daily_schedule.json (format 'HH:MM')
    """
    from datetime import datetime, timedelta
    sched = load_daily_schedule()
    d_key = str(date_str)[:10]
    items = sched.get(d_key, [])
    if not items:
        return "07:00", None
        
    last_end = items[-1].get("end")
    if not last_end:
        return "07:00", None
        
    try:
        dt_end = datetime.strptime(last_end, "%Y-%m-%d %H:%M:%S")
        # Berikan jeda 2 menit atau sesudah istirahat siang jika mendekati 12:00
        if 11 <= dt_end.hour < 13:
            dt_next = dt_end.replace(hour=13, minute=0, second=0)
        else:
            dt_next = dt_end + timedelta(minutes=2)
        return dt_next.strftime("%H:%M"), dt_end.strftime("%H:%M")
    except Exception:
        return "07:00", None
