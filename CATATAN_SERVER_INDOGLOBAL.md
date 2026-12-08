# Catatan Cepat Server IndoGlobal

## Aktivasi Virtual Environment Python
```bash
source ~/venv/bin/activate
```

## Perintah Rutin Update & Deploy
```bash
# 1. Aktifkan virtual environment
source ~/venv/bin/activate

# 2. Tarik update terbaru (jika pakai Git)
git pull origin main

# 3. Install / perbarui dependensi
pip install -r requirements.txt

# 4. Jalankan manual (opsional untuk tes)
uvicorn web_app.main:app --host 0.0.0.0 --port 8000 --workers 1
```
