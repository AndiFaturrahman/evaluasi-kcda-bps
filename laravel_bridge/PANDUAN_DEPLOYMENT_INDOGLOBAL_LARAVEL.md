# Panduan Deployment di IndoGlobal Hosting & Integrasi Laravel
**Sistem Evaluasi Publikasi BPS (KCDA, BRS, DDA) & Multi-Agent AI Suite**

Dokumen ini menjelaskan strategi penerapan sistem di **IndoGlobal Hosting** (cPanel / VPS) dan opsi integrasinya ke dalam ekosistem **PHP / Laravel**.

---

## 1. Analisis: Bisakah 100% Menggunakan PHP/Laravel Murni?

### Kenapa Mesin Analisis PDF Tetap Wajib Berbasis Python?
Untuk mengevaluasi publikasi BPS dengan tingkat akurasi tinggi, sistem melakukan operasi tingkat rendah (*low-level inspection*) yang **hanya bisa dilakukan oleh Python (PyMuPDF / C-bindings & OpenCV)**:
1. **Deteksi Superskrip Kuadrat & Tanda Rujukan**: Memeriksa bitmask karakter (*font flags 21* dan rasio ukuran font `< 85%`) pada satuan `km²` / `m²`. Pustaka PDF PHP murni (seperti `smalot/pdfparser` atau `TCPDF`) hanya mengekstrak teks mentah (`km2`) tanpa flag font.
2. **Koordinat Bounding Box & Perataan Kolom Tabel**: Memeriksa apakah angka rata kanan (*right-aligned*) dan kepala tabel rata tengah (*center-aligned*) dengan memeriksa koordinat `rect` per span teks.
3. **Pendeteksian Gambar Latar & Residu Template**: Pindai gambar dengan ukuran raster piksel untuk mendeteksi placeholder kamera abu-abu dan duplikasi foto kover depan di Halaman Judul Utama.
4. **Verifikasi Algoritma ISO 3297 Modulo 11**: Pengecekan checksum ISSN resmi BRIN.

Oleh karena itu, **arsitektur terbaik untuk IndoGlobal Hosting** adalah:
- **Opsi A (Paling Mudah & Direkomendasikan)**: Deploy langsung aplikasi Python FastAPI di cPanel IndoGlobal via menu **"Setup Python App"**.
- **Opsi B (Integrasi Laravel)**: Jika Anda sudah memiliki website/portal Laravel yang berjalan di IndoGlobal, Laravel bertindak sebagai UI & Manajemen Pengguna, lalu memanggil mesin Python via HTTP API lokal atau CLI Subprocess.

---

## 2. OPSI A: Deploy Langsung ke cPanel IndoGlobal ("Setup Python App")

cPanel pada IndoGlobal Hosting telah dilengkapi fitur **CloudLinux Passenger / Setup Python App**, sehingga aplikasi Python FastAPI ini dapat langsung berjalan tanpa perlu install Laravel!

### Langkah-Langkah Deploy di cPanel IndoGlobal:
1. **Kompresi Folder**: Kompres folder aplikasi ini menjadi file `.zip` (tanpa folder `.git` atau arsip lama).
2. **Buka File Manager cPanel**: Upload dan ekstrak file `.zip` ke direktori hosting Anda (misalnya: `/home/username/bps_evaluator`).
3. **Buka Menu "Setup Python App" di cPanel**:
   - Klik **Create Application**.
   - **Python version**: Pilih `Python 3.10` atau `3.11`.
   - **Application root**: Isi path folder (contoh: `bps_evaluator`).
   - **Application URL**: Isi subdomain atau path web Anda (contoh: `evaluasi.bps-daerah.id`).
   - **Application startup file**: Isi `passenger_wsgi.py`.
   - **Application Entry point**: Isi `application`.
   - Klik **CREATE**.
4. **Instalasi Dependencies (requirements.txt)**:
   - Di halaman Setup Python App, klik **Enter to the virtual environment** (salin perintah source virtualenv yang diberikan, lalu buka terminal cPanel).
   - Jalankan perintah:
     ```bash
     pip install -r requirements.txt
     pip install a2wsgi uvicorn
     ```
5. **Restart Aplikasi**:
   - Klik tombol **RESTART** di cPanel Setup Python App.
   - Buka URL website Anda di browser. Sistem langsung aktif 100%!

---

## 3. OPSI B: Integrasi ke dalam Website Laravel di IndoGlobal

Jika kantor BPS Anda sudah memiliki website portal berbasis **Laravel**, Anda bisa menggabungkan mesin evaluasi ini ke dalam Laravel menggunakan **Laravel Bridge** yang telah kami siapkan di folder `laravel_bridge/`:

### Langkah Integrasi ke Laravel:
1. **Salin File Controller**:
   - Salin file `laravel_bridge/BpsPublicationEvaluatorController.php` ke dalam proyek Laravel Anda di:
     `app/Http/Controllers/BpsPublicationEvaluatorController.php`
2. **Daftarkan Route**:
   - Buka `routes/web.php` di Laravel, dan tambahkan route berikut:
     ```php
     use App\Http\Controllers\BpsPublicationEvaluatorController;

     Route::prefix('evaluasi-publikasi')->group(function () {
         Route::get('/', [BpsPublicationEvaluatorController::class, 'index'])->name('bps.evaluasi.index');
         Route::post('/analyze-upload', [BpsPublicationEvaluatorController::class, 'evaluateSingle'])->name('bps.evaluasi.upload');
     });
     ```
3. **Jalankan Mesin Python di Background (Port 8000)**:
   - Di server/cPanel IndoGlobal, jalankan mesin Python pada port internal:
     ```bash
     python -m uvicorn web_app.main:app --host 127.0.0.1 --port 8000
     ```
   - Laravel akan meneruskan file PDF yang diunggah pengguna ke port internal `127.0.0.1:8000` via `Http::attach()`, menerima hasil evaluasi dalam format JSON, dan menampilkannya di tampilan Blade Laravel Anda!

---

## 4. Keamanan Kunci API Pribadi (BYOK - Bring Your Own Key)

Sesuai permintaan Anda, **sistem tidak menggunakan API Key milik pengembang**:
- Pengguna memasukkan API Key mereka sendiri (Google Gemini API Key atau OpenAI API Key) langsung pada antarmuka web.
- Kunci API disimpan secara aman di **LocalStorage browser pengguna** (di sisi klien), sehingga:
  1. Pengembang tidak terbebani biaya kuota atau tagihan API.
  2. Kunci API tidak pernah bocor atau tersimpan di database server hosting.
  3. Pengguna memiliki kontrol penuh terhadap model yang ingin digunakan (`gemini-1.5-flash`, `gemini-1.5-pro`, `gpt-4o-mini`, atau `gpt-4o`).
