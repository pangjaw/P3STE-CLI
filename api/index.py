import sys
from pathlib import Path
from http.server import BaseHTTPRequestHandler

# Tambahkan root direktori ke sys.path agar seluruh modul backend dapat di-import
ROOT_DIR = Path(__file__).resolve().parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from web_server import P3SteHandler

class handler(P3SteHandler):
    """
    Vercel Serverless Function entrypoint.
    Vercel mendeteksi class bernama 'handler' yang merupakan turunan dari BaseHTTPRequestHandler.
    """
    pass
