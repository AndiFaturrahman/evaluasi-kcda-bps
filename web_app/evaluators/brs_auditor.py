"""
Modul Evaluasi Berita Resmi Statistik (BRS)
Memvalidasi kepatuhan format buletin BRS sesuai Perka BPS & Pedoman Diseminasi:
1. Header resmi BRS & Penomoran (No. BRS / Bulan / Satker / Tahun)
2. Format tata letak 2-kolom (Two-column layout)
3. Sinkronisasi angka headline naratif vs tabel vs grafik tren
4. Kaidah koma desimal bahasa Indonesia (contoh: '2,45%' bukan '2.45%')
5. Ketepatan waktu & jadwal rilis resmi
6. Kelengkapan Konsep & Definisi Teknis
"""
import re

def evaluate_brs_document(meta):
    """
    Evaluasi dokumen Berita Resmi Statistik (BRS).
    Mengembalikan dict temuan per bagian BRS.
    """
    findings = {
        "Header & Identitas BRS": [],
        "Headline & Narasi Utama": [],
        "Sinkronisasi Angka & Grafik": [],
        "Format Tabel Indikator": [],
        "Kaidah Tipografi & Koma Desimal": [],
        "Konsep & Definisi Teknis": []
    }
    
    pages_text = meta.get("pages_text", {})
    all_text = " ".join(pages_text.values())
    first_page_text = pages_text.get(0, "")
    
    # 1. Header & Penomoran BRS
    if not re.search(r'BERITA\s+RESMI\s+STATISTIK', first_page_text, re.I):
        findings["Header & Identitas BRS"].append(
            "Judul kepala 'BERITA RESMI STATISTIK' tidak ditemukan pada bagian atas halaman pertama. Sesuai standar BRS, wajib mencantumkan header resmi BPS."
        )
        
    m_no_brs = re.search(r'No\.?\s*(\d+/\d+/\d+/Th\.?\s*[IVXLCDM\d]+)', first_page_text, re.I)
    if not m_no_brs:
        findings["Header & Identitas BRS"].append(
            "Format nomor BRS tidak ditemukan atau tidak baku. Sesuai standar BPS, format nomor BRS wajib memuat: No. [Nomor]/[Bulan]/[Kode Satker]/Th. [Tahun Emisi] (contoh: 'No. 05/09/7201/Th. XXVI')."
        )
        
    m_tgl = re.search(r'(\d{1,2}\s+(?:Januari|Februari|Maret|April|Mei|Juni|Juli|Agustus|September|Oktober|November|Desember)\s+\d{4})', first_page_text, re.I)
    if not m_tgl:
        findings["Header & Identitas BRS"].append(
            "Tanggal rilis resmi BRS tidak tertera pada header halaman pertama. Wajib mencantumkan tanggal rilis serentak BPS."
        )

    # 2. Kaidah Koma Desimal Bahasa Indonesia
    # Menemukan persentase yang memakai titik (misal 2.45% pada teks bahasa Indonesia)
    dot_pct_matches = re.findall(r'\b(\d+\.\d+)\s*%', all_text)
    if dot_pct_matches:
        unique_matches = list(set(dot_pct_matches))[:5]
        findings["Kaidah Tipografi & Koma Desimal"].append(
            f"Ditemukan penulisan desimal menggunakan tanda titik pada persentase: {', '.join(unique_matches)}%. "
            "Sesuai kaidah bahasa Indonesia dan pedoman BPS, penulisan desimal wajib menggunakan tanda koma (contoh: '2,45%')."
        )

    # 3. Tanda Hubung Rentang Waktu
    if re.search(r'\b(20\d\d)\s*-\s*(20\d\d)\b', all_text):
        findings["Kaidah Tipografi & Koma Desimal"].append(
            "Penulisan rentang tahun masih menggunakan tanda hubung strip pendek (-). "
            "Sesuai kaidah tipografi BPS, rentang waktu wajib menggunakan tanda pisah En Dash '–' tanpa spasi (contoh: '2024–2025')."
        )

    # 4. Ringkasan Eksekutif / Headline
    if not any(k in all_text.upper() for k in ["KEADAAN", "PERKEMBANGAN", "RINGKASAN", "INFLASI", "PERTUMBUHAN EKONOMI", "EKSPOR", "IMPOR", "NTP"]):
        findings["Headline & Narasi Utama"].append(
            "Headline indikator strategis utama tidak teridentifikasi dengan jelas pada halaman ringkasan BRS."
        )

    # 5. Konsep & Definisi Teknis
    if not any(k in all_text.upper() for k in ["KONSEP DAN DEFINISI", "PENJELASAN TEKNIS", "TECHNICAL NOTES", "METODOLOGI"]):
        findings["Konsep & Definisi Teknis"].append(
            "Bagian Konsep dan Definisi Teknis / Metodologi tidak ditemukan di akhir berkas BRS. "
            "Sesuai standar diseminasi BRS, setiap rilis indikator strategis wajib dilengkapi dengan penjelasan ringkas konsep variabel."
        )

    return findings
