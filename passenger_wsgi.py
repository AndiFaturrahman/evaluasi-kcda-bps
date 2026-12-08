"""
Passenger WSGI Configuration for IndoGlobal cPanel / CloudLinux Python App
File ini digunakan untuk mendeploy Sistem Evaluasi Publikasi BPS langsung
ke cPanel IndoGlobal Hosting melalui menu 'Setup Python App'.
"""
import os
import sys

# Tambahkan direktori aplikasi ke sys.path
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, BASE_DIR)
sys.path.insert(0, os.path.join(BASE_DIR, "web_app"))

# Import ASGI FastAPI app dan konversi ke WSGI via a2wsgi agar kompatibel dengan Passenger
try:
    from a2wsgi import ASGIMiddleware
    from web_app.main import app as fastapi_app
    application = ASGIMiddleware(fastapi_app)
except ImportError:
    # Fallback standard handler jika a2wsgi belum terpasang
    from web_app.main import app as application
