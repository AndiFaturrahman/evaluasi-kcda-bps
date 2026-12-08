"""
Anatomi 11: Kover Belakang Publikasi BPS
Memeriksa posisi barcode pojok kanan bawah, slogan Data Mencerdaskan Bangsa,
kluster logo BerAKHLAK dan #BanggaMelayaniBangsa, nama satker dwibahasa BPS-Statistics,
dan alamat resmi satker sesuai Pedoman Pembuatan Publikasi BPS 2023 hal. 64.
"""
def evaluate_kover_belakang(meta):
    region = meta.get("region", "Wilayah")
    year = meta.get("year", 2026)
    
    kover_belakang = list(meta.get("kover_belakang_errors", []))
    if meta.get("back_cover_barcode_pos_wrong") == "kiri":
        if not any("barcode pada kover belakang" in x.lower() for x in kover_belakang):
            kover_belakang.append(
                'Kesalahan tata letak barcode pada kover belakang: Barcode ISBN/ISSN/Nomor Publikasi diletakkan di sebelah kiri bawah. '
                'Sesuai Pedoman Pembuatan Publikasi BPS 2023 (hal. 64) dan Template Baku KCDA 2026, barcode WAJIB diletakkan di pojok kanan bawah kover belakang.'
            )

    if meta.get("total_pages_odd"):
        n_p = meta.get("num_pages", 0)
        kover_belakang.append(
            f'[FORMAT DUA MUKA / FACING PAGES] Total slide PDF dokumen bernilai GANJIL ({n_p} halaman). '
            f'Berdasarkan Pedoman Pembuatan Publikasi BPS 2023 Bab 4.1.2 (hal. 45), publikasi dalam bentuk buku BPS '
            f'WAJIB dibuat dalam format bolak-balik/dua muka (facing pages) sehingga jumlah halaman keseluruhan HARUS GENAP, '
            f'mulai dari halaman kover depan, isi, sampai kover belakang. '
            f'Tambahkan 1 halaman kosong penyelarasan sebelum kover belakang.'
        )

    if meta.get("tail_blank_error"):
        err = meta["tail_blank_error"]
        par_str = "GANJIL" if err["is_odd"] else "GENAP"
        kover_belakang.append(
            f'[HALAMAN KOSONG PENYELARASAN AKHIR BUKU] Halaman terakhir isi buku adalah halaman {err["last_content_num"]} '
            f'({par_str} pada slide PDF {err["last_phys"]}). '
            f'Sesuai Pedoman Pembuatan Publikasi BPS 2023 Bab 4.1.3 (hal. 47–48 & Gambar 10/11), jika halaman terakhir buku merupakan '
            f'halaman {par_str}, WAJIB tersedia {err["needed"]} halaman kosong penyelarasan sebelum kover belakang. '
            f'Saat ini hanya terdeteksi {err["actual"]} halaman kosong.'
        )

    return kover_belakang
