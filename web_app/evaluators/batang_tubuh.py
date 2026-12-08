"""
Anatomi 9: Layout Isi, Batang Tubuh, Pembatas Bab, & Tipografi
Memeriksa tata letak pembatas bab ganjil, ulasan narasi kosong, gambar dummy kamera,
lorem ipsum, running title, format tabel statistik, catatan kaki, superskrip km2, dan saltik global.
"""
def evaluate_layout_isi(meta, kabupaten_str, kab_upper, kab_raw, level_id, level_en, level_en_upper):
    region = meta["region"]
    year = meta["year"]
    region_up = region.upper()
    dummy_figs = meta.get("dummy_figures", [])
    
    layout_isi = []
    if meta.get("divider_even_pages"):
        div_strs = ", ".join(f"{b_lbl} pada hal {p} (GENAP)" for b_lbl, p in meta["divider_even_pages"])
        layout_isi.append(
            f'Kesalahan penempatan pembatas bab (Pembatas Bab pada Halaman Genap): Terdeteksi lembar pembatas bab pada halaman genap: {div_strs}. '
            f'Sesuai Pedoman Pembuatan Publikasi BPS 2023 Bab 4.4 (hal. 53) dan Instrumen baris 119, lembar pembatas bab WAJIB selalu diletakkan '
            f'pada halaman GANJIL (recto / halaman sebelah kanan).'
        )
    if meta.get("chapter_opening_has_rt"):
        ch_rt_strs = ", ".join(f"{b_lbl} pada slide PDF {p}" for b_lbl, p in meta["chapter_opening_has_rt"])
        layout_isi.append(
            f'Running title tercetak pada halaman pertama bab ({ch_rt_strs}): '
            f'Sesuai Pedoman Pembuatan Publikasi BPS 2023 Bab 4.4 (hal. 57) & Instrumen baris 131, '
            f'halaman pertama setiap bab (awal bab yang memuat judul bab) DILARANG memuat running title (judul kepala).'
        )
    if meta.get("lorem_ipsum_pages"):
        pg_strs = [f"halaman buku {lbl} (slide PDF {p})" for p, lbl in meta["lorem_ipsum_pages"][:8]]
        layout_isi.append(
            f'Ulasan statistik pada batang tubuh masih berupa teks dummy template Latin ("Lorem ipsum dolor sit amet..." / "Duis autem vel eum..."): '
            f'Terdeteksi pada {", ".join(pg_strs)}. Seluruh teks narasi ulasan Bab 1, Bab 2 s.d. Bab 7 wajib diganti dengan analisis deskriptif fenomena data riil {level_id} {region}.'
        )
    if meta.get("yyyyy_running_title_pages"):
        pg_strs = [f"halaman buku {lbl} (slide PDF {p})" for p, lbl in meta["yyyyy_running_title_pages"][:8]]
        layout_isi.append(
            f'Running title di halaman ganjil/genap batang tubuh masih memuat teks template "YYYYY" ("YYYYY IN FIGURES" / "YYYYY DISTRICT IN FIGURES"): '
            f'Terdeteksi pada {", ".join(pg_strs)}. Running title wajib diganti dengan nama wilayah publikasi ("{region_up}").'
        )
    if meta.get("empty_peta_wilayah"):
        layout_isi.append(
            f'Gambar 1 (Peta Wilayah {level_id} / Map of {region} {level_en}) pada bab geografi masih kosong atau belum disisipkan peta spasial riil. '
            f'Wajib disisipkan peta orientasi batas wilayah.'
        )
    if meta.get("empty_grafik_jarak"):
        layout_isi.append(
            'Gambar 2 (Grafik Jarak ke Ibukota / Distance to Capital) belum menyajikan diagram visual data riil (sumber data masih tertulis "...."). '
            'Wajib dilengkapi dengan grafik visual riil dan sumber data resmi.'
        )
    if meta.get("xxx_figures"):
        xxx_figs_str = ", ".join([f"Gambar {f_num} pada hal {lbl}" for f_num, p, lbl in meta["xxx_figures"][:8]])
        layout_isi.append(
            f'Judul gambar grafik di Bab 2 s.d. Bab 7 belum dicantumkan dan masih berupa placeholder template ("xxx"): '
            f'Terdeteksi pada {xxx_figs_str}. Jika tidak menyajikan grafik riil, seluruh lembar placeholder gambar tersebut wajib dihapus dari naskah buku.'
        )
    if meta.get("missing_chapter_dividers"):
        ch_str = ", ".join(f"Bab {b}" for b in meta["missing_chapter_dividers"])
        layout_isi.append(
            f'Lembar pembatas bab (chapter divider) tidak ditemukan pada {ch_str}: '
            f'Sesuai Pedoman Publikasi BPS 2023 Bab 4.4 hal. 53 & Instrumen baris 117–118, setiap bab baru (Bab 1 s.d. Bab 7) wajib didahului oleh lembar pembatas bab berwarna.'
        )
    # ── KONSOLIDASI VISUAL GAMBAR DUMMY & SUMBER ELIPSIS ──
    fig_ell = meta.get("fig_source_ellipsis", [])
    if dummy_figs or fig_ell:
        all_phys = sorted(set(df[2] for df in dummy_figs) | set(f[0] for f in fig_ell))
        pg_strs = ", ".join(str(p) for p in all_phys[:14])
        first_phys = all_phys[0] if all_phys else 29
        layout_isi.append(
            f"[PEMBERSIHAN VISUAL GAMBAR DUMMY & SUMBER ELIPSIS] Ditemukan {len(all_phys)} lembar halaman gambar "
            f"(slide PDF {pg_strs}) yang masih memuat kotak abu-abu placeholder ikon kamera bawaan template dan baris Sumber/Source hanya berupa tanda elipsis '...'. "
            f"Sesuai Pedoman Pembuatan Publikasi BPS 2023 & Standar Rilis: Masukkan grafik/peta riil beserta sumber instansi valid, "
            f"atau HAPUS seluruh ke-{len(all_phys)} lembar gambar placeholder ini beserta daftarnya dari buku."
        )
    for jump in meta.get("page_number_jumps", []):
        aff = jump.get("affected_count", 0)
        diff_val = jump.get("diff", 0)
        diff_str = f"+{diff_val}" if diff_val > 0 else str(diff_val)
        last_p = jump.get("last_phys")
        if aff > 5:
            layout_isi.append(
                f'[LONCATAN PENOMORAN HALAMAN SISTEMIK] Pada slide PDF {jump["phys_curr"]} tercetak nomor halaman buku {jump["num_curr"]}, '
                f'padahal urutan seharusnya adalah halaman {jump["expected_num"]} '
                f'(terjadi loncatan penomoran dari halaman buku {jump["num_prev"]} pada slide PDF {jump["phys_prev"]}). '
                f'Loncatan ini berdampak sistemik menyebabkan {aff} halaman berikutnya (hingga akhir buku di slide PDF {last_p}) '
                f'memiliki nomor halaman yang SALAH GESER ({diff_str}), mengakibatkan rujukan nomor halaman di Daftar Isi tidak sinkron '
                f'dan catatan jumlah halaman di Halaman Katalog keliru. '
                f'Sesuai Pedoman Pembuatan Publikasi BPS 2023 Bab 4.1.3 (hal. 47): Lakukan penomoran ulang (re-sequence) secara berkesinambungan mulai dari bab ini.'
            )
        else:
            layout_isi.append(
                f'Urutan nomor halaman tidak sesuai: Pada slide PDF {jump["phys_curr"]} tercantum nomor halaman buku {jump["num_curr"]}, '
                f'padahal urutan seharusnya adalah halaman {jump["expected_num"]} '
                f'(terjadi loncatan penomoran dari halaman buku {jump["num_prev"]} pada slide PDF {jump["phys_prev"]}).'
            )
    for tf in meta.get("table_findings", []):
        if tf not in layout_isi:
            layout_isi.append(tf)

    if meta.get("table_findings") and not any("PERATAAN" in x for x in layout_isi):
        layout_isi.append(
            '[STANDAR PERATAAN TABEL STATISTIK] Penyelarasan perataan angka dalam tabel statistik: '
            'Angka numerik pada sel data tabel wajib rata kanan (right aligned) agar nilai tempat desimal/satuan sejajar. '
            'Kepala kolom (header), satuan, dan simbol khusus (seperti tanda dash "–" atau "~0") wajib rata tengah (center aligned) (Pedoman BPS 2023 Bab 4 hal. 68).'
        )

    if meta.get("divider_has_page_num"):
        layout_isi.append(
            'Nomor halaman tercetak pada lembar pembatas bab. '
            'Sesuai Pedoman Publikasi BPS 2023 hal. 53 & Instrumen baris 124, '
            'lembar pembatas bab dilarang memuat nomor halaman dan running title.'
        )
    if meta.get("divider_has_running_title"):
        layout_isi.append(
            'Running title tercetak pada lembar pembatas bab. '
            'Sesuai Pedoman Publikasi BPS 2023 hal. 53 & Instrumen baris 124, '
            'lembar pembatas bab dilarang mencantumkan running title.'
        )

    if meta.get("even_start_chapters"):
        ch_str = ", ".join(f"Bab {b} pada hal {p} (GENAP)" for b, p in meta["even_start_chapters"])
        layout_isi.append(
            f'Pelanggaran aturan awal bab (Awal Bab wajib di Halaman Ganjil): Sesuai Pedoman 2023 hal. 53 & Instrumen baris 119–120, '
            f'setiap bab wajib dimulai pada halaman baru yaitu halaman GANJIL (halaman kanan) setelah pembatas bab. '
            f'Pada publikasi ini, {ch_str} akibat ketiadaan halaman kosong penyelarasan di balik pembatas bab.'
        )
    # ── KONSOLIDASI BAB ULASAN STATISTIK KOSONG ──
    empty_ulasan = meta.get("empty_ulasan_chapters", [])
    if empty_ulasan:
        if len(empty_ulasan) >= 3:
            prt_pages = ", ".join(str(u[1]) for u in empty_ulasan)
            first_phys = empty_ulasan[0][0]
            layout_isi.append(
                f"[BAB ULASAN STATISTIK KOSONG] Terdeteksi {len(empty_ulasan)} halaman ulasan bab "
                f"(Bab 1 s.d. Bab {len(empty_ulasan)} pada halaman buku cetak {prt_pages} / slide PDF mulai {first_phys}) "
                f"KOSONG TOTAL tanpa narasi ulasan statistik sama sekali. "
                f"Bab ulasan wajib menyajikan deskripsi tematik fenomena pembangunan wilayah kecamatan sebelum penyajian tabel data."
            )
        else:
            for phys_p, prt_p, bab_info in empty_ulasan:
                loc_str = f"{bab_info} pada Halaman Buku {prt_p} (slide PDF {phys_p})" if "Bab" in bab_info else f"Halaman Buku {prt_p} (slide PDF {phys_p})"
                layout_isi.append(
                    f'Ulasan {loc_str} KOSONG TOTAL: Halaman hanya memuat header '
                    f'tanpa narasi ulasan statistik sama sekali. Bab ulasan wajib menyajikan deskripsi tematik '
                    f'yang menguraikan fenomena perkembangan data di kecamatan.'
                )
    if meta.get("rt_odd_wrong") or meta.get("rt_even_wrong"):
        wrong_pg_list = sorted(set(meta.get("rt_odd_wrong", []) + meta.get("rt_even_wrong", [])))[:10]
        wrong_str = ", ".join(f"hal {p}" for p in wrong_pg_list)
        layout_isi.append(
            f'Kesalahan format running title pada halaman batang tubuh ({wrong_str}): Sesuai Pedoman BPS 2023 hal. 49 & Instrumen baris 132, '
            f'halaman GANJIL (kanan) wajib memuat judul BAB aktif, dan halaman GENAP (kiri) wajib memuat judul publikasi '
            f'bahasa Indonesia.'
        )
    for p_phys, p_lbl, txt_found, exp_y in meta.get("wrong_year_refs", []):
        if int(p_phys) > 20: # Halaman isi
            layout_isi.append(
                f'Referensi tahun salah terdeteksi otomatis pada batang tubuh: Halaman {p_lbl}: tertulis "{txt_found}". '
                f'Seluruh referensi tahun wajib diselaraskan ke tahun {exp_y}.'
            )
            break

    for p_num, p_lbl, fig_title in meta.get("fig_has_tahun", []):
        layout_isi.append(
            f'Gambar pada halaman buku {p_lbl} (slide PDF {p_num}): Judul gambar memuat kata "Tahun" sebelum angka tahun (\'{fig_title}\'). '
            f'Sesuai Pedoman Pembuatan Publikasi BPS 2023 hal. 101 & Instrumen Baris 169, judul gambar tidak perlu menampilkan kata "Tahun", '
            f'tetapi cukup diberikan tanda koma sebelum keterangan tahun (contoh: "..., 2024").'
        )
    for p_num, p_lbl, fig_txt, fig_corr, dot_type in meta.get("fig_has_trailing_dot", []):
        layout_isi.append(
            f'Gambar pada halaman buku {p_lbl} (slide PDF {p_num}): Terdapat tanda titik (.) di akhir {dot_type} gambar (\'{fig_txt}\'). '
            f'Sesuai Pedoman Pembuatan Publikasi BPS 2023 Bab 4.4 hal. 69 & Instrumen baris 164, nomor dan judul gambar '
            f'TIDAK BOLEH diakhiri tanda titik (contoh perbaikan: \'{fig_corr}\').'
        )
    for p_num, p_lbl in meta.get("fig_note_has_keterangan", []):
        layout_isi.append(
            f'Gambar pada halaman buku {p_lbl} (slide PDF {p_num}): Catatan di bawah gambar menggunakan kata "Keterangan:". '
            f'Sesuai Pedoman Pembuatan Publikasi BPS 2023 Bab 4.4 & Instrumen baris 172, penjelasan atau catatan di bawah gambar '
            f'WAJIB didahului dengan kata "Catatan:" bukan "Keterangan:".'
        )
    for p_num, p_lbl, wrong_sub, corr_sub in meta.get("body_subchapter_has_trailing_dot", []):
        layout_isi.append(
            f'Subbab pada halaman buku {p_lbl} (slide PDF {p_num}): Nomor subbab diakhiri tanda titik (\'{wrong_sub}\'). '
            f'Sesuai Pedoman Pembuatan Publikasi BPS 2023 Bab 4.4 hal. 55 & Instrumen baris 130, nomor subbab tidak boleh diakhiri '
            f'tanda titik (contoh yang benar: \'{corr_sub}\').'
        )
    for p_num, p_lbl, f_num in meta.get("fig_title_above_image", []):
        layout_isi.append(
            f'Gambar {f_num} pada halaman buku {p_lbl} (slide PDF {p_num}): Posisi judul gambar diletakkan di BAGIAN ATAS visual gambar/grafik. '
            f'Sesuai Pedoman Pembuatan Publikasi BPS 2023 Bab 4.4 hal. 44 & Instrumen baris 171, judul gambar/grafik WAJIB diletakkan '
            f'di BAGIAN BAWAH grafik/gambar (kebalikan dari judul tabel statistik yang diletakkan di atas tabel).'
        )

    if meta.get("preliminary_odd_without_blank"):
        p_phys, r_str, r_val, b1_phys = meta["preliminary_odd_without_blank"]
        layout_isi.append(
            f'Pelanggaran aturan penyelarasan halaman Romawi dan awal Bab 1 (Recto): '
            f'Bagian pendahuluan (angka Romawi) berakhir di halaman ganjil {r_str} ({r_val}) pada slide PDF {p_phys}, '
            f'dan langsung disusul halaman isi berikutnya pada slide PDF {b1_phys} (GENAP). '
            f'Sesuai Pedoman Pembuatan Publikasi BPS 2023 Bab 4.3.2 hal. 37, hal. 42 & Instrumen baris 28 poin 4 & baris 119, '
            f'jumlah halaman Romawi HARUS GENAP. Sisipkan 1 halaman kosong (blank page) tanpa nomor halaman dan tanpa running title '
            f'setelah halaman {r_str} agar Bab 1 selalu dimulai pada halaman GANJIL (recto / sebelah kanan buku saat dibuka).'
        )
    if meta.get("bab1_even_start"):
        b1_phys = meta["bab1_even_start"]
        layout_isi.append(
            f'Pelanggaran penempatan Bab 1 pada halaman genap (Verso): Bab 1 (atau pembatas Bab 1) dimulai pada slide PDF {b1_phys} (GENAP). '
            f'Sesuai Pedoman Pembuatan Publikasi BPS 2023 Bab 4.4 hal. 53 & Instrumen baris 119, '
            f'lembar pembatas bab dan awal bab WAJIB selalu diletakkan pada halaman GANJIL (recto / halaman sebelah kanan).'
        )

    return layout_isi
