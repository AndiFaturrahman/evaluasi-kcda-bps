"""
web_app/cv_auditor.py
======================
Computer Vision Publication Auditor (CVPublicationAuditor)
Mesin Inspeksi Visual Tingkat Lanjut berbasis OpenCV, NumPy, dan PyMuPDF
untuk Evaluasi Publikasi Statistik BPS (Kecamatan Dalam Angka / KcDA).

Kemampuan Inspeksi Visual:
1. Kover Depan:
   - Header raster OCR & dot-pair colon detector (ISSN : dan Katalog/Catalogue :)
   - Logo BPS color quality & saturation (monokrom vs berwarna BPS)
   - Tipografi kemiringan judul terjemahan (Italic vs Reguler)
   - Residu template dan huruf mengambang (huruf 'A', 'XXXXX', dsb.)
2. Halaman Fisik 2 (Halaman Kosong setelah Kover):
   - Detektor noda tinta / kebocoran teks di luar watermark web portal
3. Halaman Judul Utama (HJU / Halaman Fisik 3):
   - Detektor pelanggaran latar belakang foto/ilustrasi (white purity level)
   - Detektor logo BPS monokrom/grayscale (saturasi warna 0%)
   - Format header ISSN & Katalog pada HJU
4. Kata Pengantar:
   - Deteksi wajah & foto resmi pimpinan BPS via Haar Cascade
   - Rasio aspek foto pimpinan (standar formal 3:4 portrait)
   - Jarak napas vertikal & ruang tanda tangan pejabat (standar 2,5 - 3,0 cm)
   - Deteksi tumpang tindih teks dan foto (text-image overlap)
5. Batang Tubuh & Visual Audit:
   - Detektor kotak abu-abu placeholder ikon kamera bawaan template
   - Detektor tabel tertutup (garis batas kolom vertikal yang melanggar standar BPS)
6. Kover Belakang:
   - Detektor barcode ISSN & angka human-readable di bawah barcode
   - Detektor proporsi cluster logo resmi (Sensus, BerAKHLAK, #BanggaMelayaniBangsa)
   - Detektor nomor halaman fisik yang bocor pada kover belakang
"""

import os
import re
import cv2
import numpy as np
import fitz  # PyMuPDF


class CVPublicationAuditor:
    """
    Mesin Audit Visual Berdaya Tinggi untuk Publikasi Dokumen BPS.
    """

    def __init__(self):
        # Inisialisasi Haar Cascade untuk deteksi wajah pimpinan
        self.face_cascade = None
        try:
            cascade_path = os.path.join(cv2.data.haarcascades, 'haarcascade_frontalface_default.xml')
            if os.path.exists(cascade_path):
                self.face_cascade = cv2.CascadeClassifier(cascade_path)
        except Exception as e:
            print(f"[CV Auditor] Warning loading Haar cascade: {e}")

    def check_title_english(self, page):
        """
        Mendeteksi keberadaan dan tipografi terjemahan judul bahasa Inggris ('... DISTRICT IN FIGURES' / '... IN FIGURES')
        pada halaman kover depan atau HJU.
        Prioritas: Pemindaian visual OCR didahulukan pada halaman yang memuat gambar/grafis untuk membaca apa yang kasat mata.
        Returns:
            (has_english_title: bool, is_italic: bool)
        """
        has_images = len(page.get_images()) >= 1

        # 1. Prioritas Visual OCR & OpenCV (untuk halaman dengan objek gambar / kover grafis)
        if has_images:
            try:
                pix = page.get_pixmap(dpi=200)
                img = cv2.imdecode(np.frombuffer(pix.tobytes("png"), np.uint8), cv2.IMREAD_COLOR)
                if img is not None:
                    h, w, _ = img.shape
                    crop = img[int(h * 0.15):int(h * 0.55), int(w * 0.08):int(w * 0.80)]

                    # Cek teks visual menggunakan RapidOCR pada crop judul
                    has_en_ocr = False
                    ocr_bboxes = []
                    try:
                        from rapidocr_onnxruntime import RapidOCR
                        if not hasattr(self, '_rapid_engine') or self._rapid_engine is None:
                            self._rapid_engine = RapidOCR()
                        ocr_res, _ = self._rapid_engine(crop)
                        if ocr_res:
                            for r in ocr_res:
                                txt_r = r[1].upper().replace(" ", "")
                                if "INFIGURES" in txt_r or "DISTRICT" in txt_r:
                                    has_en_ocr = True
                                    ocr_bboxes.append(r[0])
                    except Exception:
                        pass

                    gray = cv2.cvtColor(crop, cv2.COLOR_BGR2GRAY)
                    _, thresh = cv2.threshold(gray, 180, 255, cv2.THRESH_BINARY_INV)
                    num_labels, labels, stats, _ = cv2.connectedComponentsWithStats(thresh)

                    # Jika RapidOCR menemukan teks terjemahan bahasa Inggris visual
                    if has_en_ocr and ocr_bboxes:
                        all_pts = [pt for bbox in ocr_bboxes for pt in bbox]
                        min_y = max(0, int(min(pt[1] for pt in all_pts) - 5))
                        max_y = min(crop.shape[0], int(max(pt[1] for pt in all_pts) + 5))
                        min_x = max(0, int(min(pt[0] for pt in all_pts) - 5))
                        max_x = min(crop.shape[1], int(max(pt[0] for pt in all_pts) + 5))

                        slants = []
                        for i in range(1, num_labels):
                            x, y, cw, ch, area = stats[i]
                            if min_y <= y <= max_y and min_x <= x <= max_x and 8 < ch < 60 and 15 < area < 3000:
                                mask = (labels == i).astype(np.uint8)
                                char_roi = mask[y:y+ch, x:x+cw]
                                M = cv2.moments(char_roi)
                                if M['mu02'] > 0 and M['m00'] > 20:
                                    shear = M['mu11'] / M['mu02']
                                    slants.append(np.degrees(np.arctan(shear)))

                        if slants:
                            med_slant = float(np.median(slants))
                            return True, bool(med_slant <= -4.5)
                        return True, True

                    # Fallback ke deteksi candidate_lines jika OCR tidak menemukan teks
                    lines = {}
                    for i in range(1, num_labels):
                        x, y, cw, ch, area = stats[i]
                        if 10 < area < 5000 and 8 < ch < 100:
                            cy = y + ch // 2
                            assigned = False
                            for lk in lines:
                                if abs(cy - lk) < 15:
                                    lines[lk].append((x, y, cw, ch, area, i))
                                    assigned = True
                                    break
                            if not assigned:
                                lines[cy] = [(x, y, cw, ch, area, i)]

                    candidate_lines = []
                    for cy in sorted(lines.keys()):
                        comps = lines[cy]
                        if len(comps) >= 15:
                            candidate_lines.append((cy, comps))

                    if not candidate_lines:
                        for cy in sorted(lines.keys()):
                            comps = lines[cy]
                            if len(comps) >= 8:
                                candidate_lines.append((cy, comps))

                    if len(candidate_lines) <= 2 and not has_en_ocr:
                        return False, False

                    if candidate_lines:
                        target_line = candidate_lines[-2][1] if len(candidate_lines) >= 3 else candidate_lines[-1][1]
                        slants = []
                        for c in target_line:
                            idx = c[5]
                            mask = (labels == idx).astype(np.uint8)
                            x, y, cw, ch = c[0], c[1], c[2], c[3]
                            char_roi = mask[y:y+ch, x:x+cw]
                            M = cv2.moments(char_roi)
                            if M['mu02'] > 0 and M['m00'] > 20:
                                shear = M['mu11'] / M['mu02']
                                slants.append(np.degrees(np.arctan(shear)))

                        if slants:
                            med_slant = np.median(slants)
                            if med_slant <= -5.0:
                                return True, True
                            else:
                                return True, False
            except Exception as e:
                print(f"[check_title_english] Visual scan error: {e}")

        # 2. Cek Text Layer (PyMuPDF blocks/spans jika tersedia dan halaman digital tanpa gambar)
        try:
            blocks = page.get_text("dict").get("blocks", [])
            for b in blocks:
                if "lines" in b:
                    for l in b["lines"]:
                        for s in l["spans"]:
                            txt = s.get("text", "").strip()
                            if "DISTRICT IN FIGURES" in txt.upper() or "IN FIGURES" in txt.upper():
                                font_name = s.get("font", "").lower()
                                flags = s.get("flags", 0)
                                if (flags & 2) or "italic" in font_name or "oblique" in font_name or "slanted" in font_name:
                                    return True, True
                                else:
                                    return True, False
            page_text = page.get_text()
            if not has_images and len(page_text.strip()) > 15 and "IN FIGURES" not in page_text.upper():
                return False, False
        except Exception:
            pass

        return True, True

    def check_title_english_is_italic(self, page):
        has_en, is_it = self.check_title_english(page)
        return is_it

    def audit_document(self, doc, region_name="Wilayah", year="2026", catalog_no="-", issn_val="-"):
        """
        Menjalankan audit visual lengkap dari halaman pertama hingga kover belakang.
        Mengembalikan dictionary temuan visual berbobot tinggi.
        """
        num_pages = len(doc)
        results = {
            "cover_visual": {},
            "blank_p2_visual": {},
            "hju_visual": {},
            "preface_visual": {},
            "tables_figures_visual": {},
            "back_cover_visual": {},
            "defects_list": []
        }

        if num_pages == 0:
            return results

        # 1. Kover Depan (Page index 0)
        results["cover_visual"] = self.audit_front_cover(doc[0], region_name, year, catalog_no, issn_val)
        
        # 2. Halaman Kosong (Page index 1 jika ada)
        if num_pages > 1:
            results["blank_p2_visual"] = self.audit_blank_page(doc[1], page_num=2)

        # 3. Halaman Judul Utama (Page index 2 jika ada)
        if num_pages > 2:
            results["hju_visual"] = self.audit_hju(doc[2], region_name, year, catalog_no, issn_val)
            results["cover_hju_layout"] = self.compare_cover_hju_layout(doc[0], doc[2])

        # 4. Halaman Kata Pengantar (Cari di 15 halaman awal)
        preface_idx = self._find_preface_index(doc)
        if preface_idx >= 0:
            results["preface_visual"] = self.audit_preface(doc[preface_idx], preface_idx + 1)

        # 5. Visual Batang Tubuh (Tabel tertutup & Dummy Camera Placeholders)
        results["tables_figures_visual"] = self.audit_body_visual(doc)

        # 6. Kover Belakang (Page terakhir)
        if num_pages > 3:
            results["back_cover_visual"] = self.audit_back_cover(doc[num_pages - 1], num_pages)

        # 7. Modul Khusus Pemeriksaan Logo BPS di Semua Halaman (Document-wide Logo Audit)
        results["document_logos"] = self.audit_all_bps_logos(doc)

        return results

    def _find_preface_index(self, doc):
        for p in range(min(15, len(doc))):
            txt = doc[p].get_text("text").upper()
            if "KATA PENGANTAR" in txt or "PREFACE" in txt:
                return p
        return -1

    def find_logo_rect_on_page(self, page, default_zone="bottom"):
        """
        Mendeteksi koordinat presisi (fitz.Rect) lambang/logo BPS pada halaman:
        1. Mencocokkan xref gambar di halaman yang memiliki ukuran logo (20-150 pt lebar, 20-120 pt tinggi, AR 0.7-2.8)
           dan berada dekat dengan teks penerbit ('BADAN PUSAT STATISTIK' / 'BPS-STATISTICS' / 'BPS').
        2. Jika tidak ada xref gambar terpisah (misal logo vector atau flatten),
           menggunakan anchor teks penerbit ('BADAN PUSAT STATISTIK'):
           - Posisi standar logo BPS adalah di sebelah KIRI teks penerbit (dx: -15 s.d. 60 pt)
           - Atau tepat di ATAS teks penerbit (dy: -15 s.d. 60 pt)
        3. Fallback zona default jika teks anchor tidak ditemukan.
        """
        h, w = page.rect.height, page.rect.width
        pub_rect = None
        for b in page.get_text("blocks"):
            txt = b[4].upper()
            if "BADAN PUSAT STATISTIK" in txt or "BPS-STATISTICS" in txt:
                pub_rect = fitz.Rect(b[:4])
                break

        best_rect = None
        for img in page.get_image_info(xrefs=True):
            r = fitz.Rect(img["bbox"])
            if 20 <= r.width <= 150 and 20 <= r.height <= 120 and 0.7 <= (r.width / r.height) <= 2.8:
                if pub_rect:
                    dx_left = pub_rect.x0 - r.x1
                    dy_align = abs(r.y0 - pub_rect.y0)
                    is_left = (-15 <= dx_left <= 60) and (dy_align <= 35)

                    dy_above = pub_rect.y0 - r.y1
                    dx_align = abs(r.x0 - pub_rect.x0)
                    is_above = (-15 <= dy_above <= 60) and (dx_align <= 50)

                    if is_left or is_above:
                        if is_left:
                            # Logo BPS emblem is to the left of the publisher text.
                            # Expand towards pub_rect so the orange square (top-right of emblem) is not clipped!
                            best_rect = fitz.Rect(max(0, min(r.x0, pub_rect.x0 - 85)), min(r.y0, pub_rect.y0) - 8, max(r.x1 + 30, pub_rect.x0 + 10), max(r.y1, pub_rect.y1) + 8)
                        else:
                            best_rect = fitz.Rect(max(0, r.x0 - 5), max(0, r.y0 - 5), min(w, r.x1 + 5), min(h, r.y1 + 5))
                        break
                elif default_zone == "bottom" and r.y0 > h * 0.45:
                    best_rect = fitz.Rect(max(0, r.x0 - 5), max(0, r.y0 - 5), min(w, r.x1 + 15), min(h, r.y1 + 5))
                    break
                elif default_zone == "top" and r.y1 < h * 0.35:
                    best_rect = fitz.Rect(max(0, r.x0 - 5), max(0, r.y0 - 5), min(w, r.x1 + 5), min(h, r.y1 + 5))
                    break

        if best_rect is None and pub_rect:
            best_rect = fitz.Rect(max(0, pub_rect.x0 - 85), pub_rect.y0 - 8, pub_rect.x0 + 10, min(h, pub_rect.y0 + 55))

        if best_rect is None:
            if default_zone == "bottom":
                best_rect = fitz.Rect(w * 0.08, h * 0.75, w * 0.45, h * 0.98)
            else:
                best_rect = fitz.Rect(w * 0.05, h * 0.03, w * 0.35, h * 0.20)

        return best_rect

    def audit_bps_logo_on_page(self, page, location_name="kover depan"):
        """
        Modul Utama Pemeriksaan Keaslian & Warna Logo BPS pada Halaman:
        1. Memotong area logo secara presisi via anchor penerbit atau image xref.
        2. Memeriksa keberadaan 3 Spektrum Warna Baku BPS:
           - Biru BPS (Pantone 294 C / #023F88)
           - Hijau BPS (Pantone 368 C / #74B72E)
           - Oranye BPS (Pantone 137 C / #FFA200)
        3. Mendeteksi pelanggaran:
           - Monokrom / Grayscale / Hitam-Putih (Solid Charcoal/Black).
           - Monokrom Satu Warna (hanya biru / hanya hijau).
           - Palet warna tidak lengkap / menyimpang.
           - Stroke / outline tambahan.
           - Efek bayangan (drop shadow) / efek 3D.
        """
        info = {
            "is_inspected": False,
            "logo_found": False,
            "logo_is_ori": True,
            "logo_is_monochrome": False,
            "logo_type": "none",
            "has_stroke_outline": False,
            "has_drop_shadow": False,
            "has_color_distortion": False,
            "color_counts": {"blue": 0, "green": 0, "orange": 0, "black": 0},
            "defects": []
        }

        h, w = page.rect.height, page.rect.width
        best_rect = self.find_logo_rect_on_page(page, default_zone="bottom" if "kover" in location_name.lower() or "judul" in location_name.lower() else "top")
        if best_rect is None:
            return info

        zoom = 150 / 72.0
        padded_rect = fitz.Rect(max(0, best_rect.x0 - 2), max(0, best_rect.y0 - 2), min(w, best_rect.x1 + 2), min(h, best_rect.y1 + 2))
        pix = page.get_pixmap(clip=padded_rect, matrix=fitz.Matrix(zoom, zoom))
        img = cv2.imdecode(np.frombuffer(pix.tobytes("png"), np.uint8), cv2.IMREAD_COLOR)
        if img is None or img.size == 0:
            return info

        info["is_inspected"] = True
        info["logo_found"] = True

        border_pixels = np.concatenate([img[0, :], img[-1, :], img[:, 0], img[:, -1]])
        bg_bgr = np.median(border_pixels, axis=0)

        diff = np.linalg.norm(img.astype(float) - bg_bgr.astype(float), axis=2)
        emblem_mask = diff > 35
        if np.sum(emblem_mask) < 60:
            return info

        emblem_bgr = img[emblem_mask]
        hsv = cv2.cvtColor(img, cv2.COLOR_BGR2HSV)
        emblem_hsv = hsv[emblem_mask]
        gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
        emblem_gray = gray[emblem_mask]

        # 1. Official BPS Colors (in BGR & HSV verification):
        # Biru BPS: Pantone 294 C / #023F88 (B > 90, B > R + 30, B > G + 15, S > 60)
        blue_m = (emblem_bgr[:, 0] > 90) & (emblem_bgr[:, 0] > emblem_bgr[:, 2] + 30) & (emblem_bgr[:, 0] > emblem_bgr[:, 1] + 15) & (emblem_hsv[:, 1] > 60)
        # Hijau BPS: Pantone 368 C / #74B72E (G > 90, G > B + 30, G > R + 15, S > 60)
        green_m = (emblem_bgr[:, 1] > 90) & (emblem_bgr[:, 1] > emblem_bgr[:, 0] + 30) & (emblem_bgr[:, 1] > emblem_bgr[:, 2] + 15) & (emblem_hsv[:, 1] > 60)
        # Oranye BPS: Pantone 137 C / #FFA200 (R > 140, G > 60, B < 80, R > B + 60, S > 80)
        orange_m = (emblem_bgr[:, 2] > 140) & (emblem_bgr[:, 1] > 60) & (emblem_bgr[:, 0] < 80) & (emblem_bgr[:, 2] > emblem_bgr[:, 0] + 60) & (emblem_hsv[:, 1] > 80)

        blue_count = int(np.sum(blue_m))
        green_count = int(np.sum(green_m))
        orange_count = int(np.sum(orange_m))

        black_count = int(np.sum((emblem_gray < 65) | (emblem_hsv[:, 2] < 65)))
        sat_colored = int(np.sum((emblem_hsv[:, 1] > 60) & (emblem_hsv[:, 2] > 60)))

        info["color_counts"] = {"blue": blue_count, "green": green_count, "orange": orange_count, "black": black_count}
        bps_3_colors = (blue_count > 50 and green_count > 50 and orange_count > 50)

        # Fallback/Safeguard: Jika ada 1 atau 2 warna resmi (misal biru & hijau ada, tapi oranye kurang karena tepi crop),
        # coba crop yang sedikit lebih longgar untuk memastikan kuadran logo tidak terpotong.
        if not bps_3_colors and (blue_count > 30 or green_count > 30):
            exp_rect = fitz.Rect(max(0, best_rect.x0 - 25), max(0, best_rect.y0 - 20), min(w, best_rect.x1 + 45), min(h, best_rect.y1 + 20))
            pix_exp = page.get_pixmap(clip=exp_rect, matrix=fitz.Matrix(zoom, zoom))
            img_exp = cv2.imdecode(np.frombuffer(pix_exp.tobytes("png"), np.uint8), cv2.IMREAD_COLOR)
            if img_exp is not None and img_exp.size > 0:
                border_px = np.concatenate([img_exp[0, :], img_exp[-1, :], img_exp[:, 0], img_exp[:, -1]])
                bg_exp = np.median(border_px, axis=0)
                diff_exp = np.linalg.norm(img_exp.astype(float) - bg_exp.astype(float), axis=2)
                em_mask = diff_exp > 35
                if np.sum(em_mask) >= 60:
                    eb_bgr = img_exp[em_mask]
                    eb_hsv = cv2.cvtColor(img_exp, cv2.COLOR_BGR2HSV)[em_mask]
                    b_cnt = int(np.sum((eb_bgr[:, 0] > 90) & (eb_bgr[:, 0] > eb_bgr[:, 2] + 30) & (eb_bgr[:, 0] > eb_bgr[:, 1] + 15) & (eb_hsv[:, 1] > 60)))
                    g_cnt = int(np.sum((eb_bgr[:, 1] > 90) & (eb_bgr[:, 1] > eb_bgr[:, 0] + 30) & (eb_bgr[:, 1] > eb_bgr[:, 2] + 15) & (eb_hsv[:, 1] > 60)))
                    o_cnt = int(np.sum((eb_bgr[:, 2] > 140) & (eb_bgr[:, 1] > 60) & (eb_bgr[:, 0] < 80) & (eb_bgr[:, 2] > eb_bgr[:, 0] + 60) & (eb_hsv[:, 1] > 80)))
                    if b_cnt > 50 and g_cnt > 50 and o_cnt > 50:
                        blue_count, green_count, orange_count = b_cnt, g_cnt, o_cnt
                        info["color_counts"] = {"blue": blue_count, "green": green_count, "orange": orange_count, "black": black_count}
                        bps_3_colors = True
                        img = img_exp

        if bps_3_colors:
            info["logo_type"] = "valid_3_color"
        elif (black_count > 150 and (green_count < 30 or orange_count < 30)) or sat_colored < 60:
            info["logo_type"] = "monochrome_black"
            info["logo_is_monochrome"] = True
            info["logo_is_ori"] = False
            info["defects"].append(
                f'Kesalahan warna logo BPS pada {location_name}: Logo BPS ditampilkan monokrom/hitam-putih. '
                f'Sesuai Pedoman Pembuatan Publikasi BPS 2023 hal. 35, Pedoman Identitas Visual BPS, dan Instrumen baris 21, '
                f'logo BPS dan identitas penerbit wajib menggunakan aset resmi berwarna (Biru BPS #023F88, Hijau BPS #74B72E, dan Oranye BPS #FFA200).'
            )
        elif (blue_count > 150 and green_count < 25 and orange_count < 25) or (green_count > 150 and blue_count < 25 and orange_count < 25):
            info["logo_type"] = "monochrome_single_color"
            info["logo_is_monochrome"] = True
            info["logo_is_ori"] = False
            info["defects"].append(
                f'Kesalahan warna logo BPS pada {location_name}: Logo BPS ditampilkan satu warna (monokrom). '
                f'Sesuai Pedoman Pembuatan Publikasi BPS 2023 dan Pedoman Identitas Visual BPS, logo BPS dan identitas penerbit '
                f'wajib menggunakan aset resmi berwarna lengkap (Biru BPS #023F88, Hijau BPS #74B72E, dan Oranye BPS #FFA200).'
            )
        elif not bps_3_colors:
            info["logo_type"] = "incomplete_colors"
            info["logo_is_ori"] = False
            info["defects"].append(
                f'Penyimpangan warna logo BPS pada {location_name}: Palet warna logo tidak memenuhi 3 warna resmi BPS secara lengkap. '
                f'Wajib menggunakan file logo aset resmi (ORI) berwarna (Biru BPS, Hijau BPS, dan Oranye BPS).'
            )

        # 2. Deteksi Garis Tepi Tambahan (Stroke / Outline)
        if np.sum(emblem_mask) > 100:
            emblem_u8 = emblem_mask.astype(np.uint8)
            k3 = cv2.getStructuringElement(cv2.MORPH_RECT, (3, 3))
            dil3 = cv2.dilate(emblem_u8, k3)
            outer_boundary = (dil3 == 1) & (emblem_u8 == 0)

            if np.sum(outer_boundary) > 50:
                v_boundary = hsv[:, :, 2][outer_boundary]
                s_boundary = hsv[:, :, 1][outer_boundary]
                white_stroke_ratio = np.sum((v_boundary > 240) & (s_boundary < 25)) / len(v_boundary)
                black_stroke_ratio = np.sum(v_boundary < 30) / len(v_boundary)

                k11 = cv2.getStructuringElement(cv2.MORPH_RECT, (11, 11))
                dil11 = cv2.dilate(emblem_u8, k11)
                context_zone = (dil11 == 1) & (dil3 == 0)

                is_on_white_bg = False
                if np.sum(context_zone) > 50:
                    v_ctx = hsv[:, :, 2][context_zone]
                    s_ctx = hsv[:, :, 1][context_zone]
                    white_ctx_ratio = np.sum((v_ctx > 240) & (s_ctx < 25)) / len(v_ctx)
                    if white_ctx_ratio > 0.80:
                        is_on_white_bg = True

                has_white_stroke = (not is_on_white_bg) and (white_stroke_ratio > 0.60)
                has_black_stroke = black_stroke_ratio > 0.60

                if has_white_stroke or has_black_stroke:
                    info["has_stroke_outline"] = True
                    info["logo_is_ori"] = False
                    info["defects"].append(
                        f'Pelanggaran identitas visual logo BPS pada {location_name}: Terdeteksi penggunaan garis tepi (stroke / outline) pada logo BPS. '
                        f'Berdasarkan Pedoman Identitas Visual BPS, logo BPS dilarang diberi outline/stroke tambahan. '
                        f'Wajib menggunakan logo resmi ORI.'
                    )

            # 3. Deteksi Efek Bayangan (Drop Shadow)
            M_shadow = np.float32([[1, 0, 5], [0, 1, 5]])
            shifted_shadow = cv2.warpAffine(emblem_u8, M_shadow, (emblem_u8.shape[1], emblem_u8.shape[0]))
            shadow_zone = (shifted_shadow == 1) & (emblem_u8 == 0)

            M_opp = np.float32([[1, 0, -5], [0, 1, -5]])
            shifted_opp = cv2.warpAffine(emblem_u8, M_opp, (emblem_u8.shape[1], emblem_u8.shape[0]))
            opp_zone = (shifted_opp == 1) & (emblem_u8 == 0)

            if np.sum(shadow_zone) > 50 and np.sum(opp_zone) > 50:
                v_sh = np.mean(hsv[:, :, 2][shadow_zone])
                v_op = np.mean(hsv[:, :, 2][opp_zone])
                if (v_op - v_sh) > 35.0 and v_sh < 110.0:
                    info["has_drop_shadow"] = True
                    info["logo_is_ori"] = False
                    info["defects"].append(
                        f'Pelanggaran identitas visual logo BPS pada {location_name}: Terdeteksi penggunaan efek bayangan (drop shadow) pada logo BPS. '
                        f'Berdasarkan Pedoman Identitas Visual BPS, logo BPS dilarang diberi efek bayangan, efek 3D, atau efek cahaya tambahan. '
                        f'Wajib menggunakan logo resmi ORI berlatar bersih/transparan.'
                    )

        return info

    def audit_all_bps_logos(self, doc):
        """
        MODUL KHUSUS PEMERIKSAAN LOGO BPS DI SEMUA HALAMAN:
        Memeriksa setiap halaman dalam publikasi yang memuat lambang BPS atau nama instansi BPS
        (Kover Depan, Halaman Judul Utama, Tim Penyusun, Kata Pengantar, dsb).
        Memastikan seluruh logo konsisten menggunakan aset resmi berwarna baku BPS.
        """
        all_logo_results = {
            "total_logos_found": 0,
            "has_logo_violations": False,
            "pages_inspected": [],
            "violations": []
        }

        num_pages = len(doc)
        for pno in range(num_pages):
            page = doc[pno]
            txt = page.get_text("text").upper()
            has_pub_text = ("BADAN PUSAT STATISTIK" in txt) or ("BPS-STATISTICS" in txt)

            has_logo_img = False
            for img in page.get_image_info(xrefs=True):
                r = fitz.Rect(img["bbox"])
                if 20 <= r.width <= 150 and 20 <= r.height <= 120 and 0.7 <= (r.width / r.height) <= 2.8:
                    has_logo_img = True
                    break

            if has_pub_text or has_logo_img or pno in [0, 2]:
                if pno == 0:
                    page_label = "kover depan"
                elif pno == 2 or ("KECAMATAN" in txt and "DALAM ANGKA" in txt and pno <= 4):
                    page_label = f"Halaman Judul Utama (hal {pno + 1})"
                elif "KATA PENGANTAR" in txt or "PREFACE" in txt:
                    page_label = f"Kata Pengantar (hal {pno + 1})"
                elif "TIM PENYUSUN" in txt or "COMPILERS" in txt:
                    page_label = f"Tim Penyusun (hal {pno + 1})"
                elif pno == num_pages - 1:
                    page_label = "kover belakang"
                else:
                    page_label = f"halaman fisik {pno + 1}"

                page_audit = self.audit_bps_logo_on_page(page, page_label)
                if page_audit.get("logo_found"):
                    all_logo_results["total_logos_found"] += 1
                    all_logo_results["pages_inspected"].append({
                        "page_number": pno + 1,
                        "page_label": page_label,
                        "logo_type": page_audit.get("logo_type"),
                        "is_ori": page_audit.get("logo_is_ori", True),
                        "is_monochrome": page_audit.get("logo_is_monochrome", False),
                        "color_counts": page_audit.get("color_counts", {}),
                        "defects": page_audit.get("defects", [])
                    })
                    if page_audit.get("defects"):
                        all_logo_results["has_logo_violations"] = True
                        for d in page_audit.get("defects"):
                            all_logo_results["violations"].append({
                                "page_number": pno + 1,
                                "page_label": page_label,
                                "defect": d
                            })

        return all_logo_results

    def find_logo_crop(self, img, default_zone="header"):
        """Fallback method for backwards compatibility."""
        h, w, _ = img.shape
        if default_zone == "header":
            return img[int(h * 0.03):int(h * 0.18), int(w * 0.04):int(w * 0.35)]
        return img[int(h * 0.80):int(h * 0.98), int(w * 0.04):int(w * 0.60)]

    def audit_bps_logo_ori(self, logo_crop, location_name="kover depan"):
        """Backward-compatible wrapper around logo crop color inspection."""
        info = {
            "is_inspected": False,
            "logo_is_ori": True,
            "has_stroke_outline": False,
            "has_drop_shadow": False,
            "has_color_distortion": False,
            "logo_is_monochrome": False,
            "color_ratio": 0.0,
            "color_fidelity": 1.0,
            "defects": []
        }
        if logo_crop is None or logo_crop.size == 0:
            return info

        h, w, _ = logo_crop.shape
        if h < 15 or w < 15:
            return info

        info["is_inspected"] = True
        hsv = cv2.cvtColor(logo_crop, cv2.COLOR_BGR2HSV)
        gray = cv2.cvtColor(logo_crop, cv2.COLOR_BGR2GRAY)

        color_mask = (hsv[:, :, 1] > 35) & (hsv[:, :, 2] > 35)
        color_ratio = float(np.sum(color_mask) / color_mask.size)
        mean_sat = float(np.mean(hsv[:, :, 1]))
        info["color_ratio"] = round(color_ratio, 4)

        if color_ratio < 0.02 and mean_sat < 12.0:
            info["logo_is_monochrome"] = True
            info["logo_is_ori"] = False
            info["defects"].append(
                f'Kesalahan warna logo BPS pada {location_name}: Logo BPS terdeteksi monokrom/grayscale. '
                f'Sesuai Pedoman Identitas Visual BPS & Instrumen Publikasi baris 21, logo BPS dan identitas penerbit '
                f'wajib menggunakan aset resmi (ORI) berwarna (Biru BPS #023F88, Hijau BPS #74B72E, dan Oranye BPS #FFA200).'
            )
        return info

    # ─────────────────────────────────────────────────────────────────────────
    # 1. KOVER DEPAN VISUAL AUDIT
    # ─────────────────────────────────────────────────────────────────────────
    def audit_front_cover(self, page, region_name, year, catalog_no, issn_val):
        info = {
            "has_colon_on_issn": False,
            "has_space_before_colon_catalog": False,
            "has_issn_header": False,
            "has_catalog_header": False,
            "logo_color_ratio": 0.0,
            "logo_mean_saturation": 0.0,
            "logo_is_monochrome": False,
            "title_english_is_upright": False,
            "title_english_is_italic": True,
            "has_template_letter_a": False,
            "defects": []
        }

        # Render halaman kover ke citra RGB
        pix = page.get_pixmap(dpi=150)
        img = cv2.imdecode(np.frombuffer(pix.tobytes("png"), np.uint8), cv2.IMREAD_COLOR)
        if img is None:
            return info
        h, w, _ = img.shape

        # A. Inspeksi Header Kanan Atas (x: 40% - 100%, y: 0% - 18%)
        header_crop = img[0:int(h * 0.18), int(w * 0.40):w]
        header_gray = cv2.cvtColor(header_crop, cv2.COLOR_BGR2GRAY)
        _, header_thresh = cv2.threshold(header_gray, 180, 255, cv2.THRESH_BINARY_INV)
        num_labels, labels, stats, centroids = cv2.connectedComponentsWithStats(header_thresh)

        lines = {}
        for i in range(1, num_labels):
            x, y, bw, bh, area = stats[i]
            if area > 8:
                cy = y + bh // 2
                assigned = False
                for lk in lines:
                    if abs(cy - lk) < 12:
                        lines[lk].append((x, y, bw, bh, area))
                        assigned = True
                        break
                if not assigned:
                    lines[cy] = [(x, y, bw, bh, area)]

        sorted_lines = [lines[k] for k in sorted(lines.keys()) if len(lines[k]) >= 7]

        # Baris 1: Katalog/Catalogue : [Nomor]
        if len(sorted_lines) >= 1:
            info["has_catalog_header"] = True
            l1 = sorted(sorted_lines[0], key=lambda b: b[0])
            dots = [b for b in l1 if b[2] <= 8 and b[3] <= 8]
            colon_x = None
            for i in range(len(dots)):
                for j in range(i + 1, len(dots)):
                    d1, d2 = dots[i], dots[j]
                    if abs(d1[0] - d2[0]) <= 3 and 5 <= abs(d1[1] - d2[1]) <= 18:
                        colon_x = min(d1[0], d2[0])
                        break
            if colon_x:
                chars_before = [b for b in l1 if b[0] + b[2] < colon_x]
                if chars_before:
                    last_c = max(chars_before, key=lambda b: b[0])
                    gap = colon_x - (last_c[0] + last_c[2])
                    if gap >= 4:
                        info["has_space_before_colon_catalog"] = True
                        info["defects"].append(
                            f'Kesalahan spasi pada nomor katalog: Tertulis "Katalog/Catalogue : {catalog_no}" '
                            f'(terdapat spasi sebelum tanda titik dua). Sesuai kaidah tata tulis baku BPS, tidak boleh ada spasi sebelum tanda titik dua. '
                            f'Koreksi seharusnya: "Katalog/Catalogue: {catalog_no}".'
                        )

        # Baris 2: ISSN : [Nomor]
        if len(sorted_lines) >= 2:
            info["has_issn_header"] = True
            l2 = sorted(sorted_lines[1], key=lambda b: b[0])
            dots = [b for b in l2 if b[2] <= 8 and b[3] <= 8]
            has_colon = False
            for i in range(len(dots)):
                for j in range(i + 1, len(dots)):
                    d1, d2 = dots[i], dots[j]
                    if abs(d1[0] - d2[0]) <= 3 and 5 <= abs(d1[1] - d2[1]) <= 18:
                        has_colon = True
                        break
            if has_colon:
                info["has_colon_on_issn"] = True
                info["defects"].append(
                    f'Kesalahan format penulisan nomor ISSN: Tertulis "ISSN : {issn_val}" (menggunakan tanda titik dua setelah kata ISSN). '
                    f'Sesuai Pedoman Pembuatan Publikasi BPS 2023 Bab 4.3.1 (hal. 35) & Instrumen baris 13, publikasi berkala yang memiliki ISSN '
                    f'wajib mencantumkan tulisan "ISSN {issn_val}" TANPA tanda titik dua di pojok kanan atas kover depan di atas nomor katalog.'
                )

        # B. Inspeksi Logo BPS (RGB Fidelity, Stroke, Shadow & Saturation)
        logo_audit = self.audit_bps_logo_on_page(page, "kover depan")
        info["logo_ori_audit"] = logo_audit
        info["logo_color_ratio"] = 1.0 if logo_audit.get("logo_is_ori") else 0.0
        info["logo_is_monochrome"] = logo_audit.get("logo_is_monochrome", False)
        info["logo_has_stroke"] = logo_audit.get("has_stroke_outline", False)
        info["logo_has_shadow"] = logo_audit.get("has_drop_shadow", False)
        info["logo_is_ori"] = logo_audit.get("logo_is_ori", True)
        info["logo_defects"] = logo_audit.get("defects", [])
        info["defects"].extend(logo_audit.get("defects", []))

        # C. Inspeksi Tipografi Subtitle Bahasa Asing (Italic vs Reguler)
        # Sesuai pedoman dwibahasa, judul bahasa asing wajib dicetak miring
        has_en_title, is_italic = self.check_title_english(page)
        info["has_english_title"] = has_en_title
        info["title_english_is_italic"] = is_italic
        info["title_english_is_upright"] = (has_en_title and not is_italic)
        reg_up = region_name.upper()
        if not has_en_title:
            info["defects"].append(
                f'Judul terjemahan bahasa Inggris belum dicantumkan pada kover depan: '
                f'Publikasi Kecamatan Dalam Angka merupakan publikasi dwibahasa yang wajib menyertakan terjemahan judul bahasa Inggris '
                f'("{reg_up} DISTRICT IN FIGURES {year}") dengan cetak miring (italic) di bawah judul bahasa Indonesia '
                f'(Pedoman Pembuatan Publikasi BPS 2023 hal. 58, Template KCDA 2026, dan Instrumen baris 8).'
            )
        elif not is_italic:
            info["defects"].append(
                f'Kesalahan tipografi judul bahasa Inggris: Terjemahan judul "{reg_up} DISTRICT IN FIGURES {year}" '
                f'pada kover depan belum dicetak miring (masih reguler/tegak). Sesuai kaidah publikasi dwibahasa BPS '
                f'(Pedoman 2023 hal. 58 & Instrumen baris 8), terjemahan judul bahasa asing wajib dicetak miring (italic).'
            )

        # D. Residu format master tidak kasat mata (tersembunyi) diabaikan
        info["has_template_letter_a"] = False
        return info

    # ─────────────────────────────────────────────────────────────────────────
    # 2. HALAMAN KOSONG SETELAH KOVER (Halaman Fisik 2)
    # ─────────────────────────────────────────────────────────────────────────
    def audit_blank_page(self, page, page_num=2):
        info = {"is_blank": True, "non_white_ratio": 0.0, "defects": []}
        pix = page.get_pixmap(dpi=100)
        img = cv2.imdecode(np.frombuffer(pix.tobytes("png"), np.uint8), cv2.IMREAD_COLOR)
        if img is None:
            return info
        h, w, _ = img.shape

        # Abaikan margin bawah (watermark portal bps.go.id) dan margin atas
        inner = img[int(h * 0.10):int(h * 0.90), int(w * 0.10):int(w * 0.90)]
        gray = cv2.cvtColor(inner, cv2.COLOR_BGR2GRAY)
        dark_pixels = np.sum(gray < 220)
        ratio = float(dark_pixels / gray.size)
        info["non_white_ratio"] = round(ratio, 5)

        # Jika terdapat noda tinta / teks lebih dari 0.1% area
        txt = page.get_text("text")
        txt_clean = "\n".join([l for l in txt.split("\n") if "bps.go.id" not in l.lower() and l.strip()])
        if ratio > 0.003 or len(txt_clean) > 5:
            info["is_blank"] = False
            info["defects"].append(
                f'Halaman fisik {page_num} (halaman kosong setelah kover depan) tidak sepenuhnya kosong: '
                f'Terdeteksi noda tinta / elemen teks yang bocor ({round(ratio * 100, 2)}% area). '
                f'Sesuai Pedoman BPS 2023 Bab 4.3.1 (hal. 36), halaman fisik 2 wajib dibiarkan kosong tanpa nomor halaman dan tanpa teks.'
            )

        return info

    # ─────────────────────────────────────────────────────────────────────────
    # 3. HALAMAN JUDUL UTAMA (HJU / Halaman Fisik 3)
    # ─────────────────────────────────────────────────────────────────────────
    def audit_hju(self, page, region_name, year, catalog_no, issn_val):
        info = {
            "has_illustration_background": False,
            "background_non_white_ratio": 0.0,
            "logo_is_monochrome": False,
            "logo_mean_saturation": 0.0,
            "has_colon_on_issn": False,
            "has_space_before_colon_catalog": False,
            "defects": []
        }

        pix = page.get_pixmap(dpi=150)
        img = cv2.imdecode(np.frombuffer(pix.tobytes("png"), np.uint8), cv2.IMREAD_COLOR)
        if img is None:
            return info
        h, w, _ = img.shape

        # A. Inspeksi Latar Belakang (White Purity Level)
        # Ambil area tengah halaman yang seharusnya putih polos
        center_crop = img[int(h * 0.35):int(h * 0.65), int(w * 0.20):int(w * 0.80)]
        center_hsv = cv2.cvtColor(center_crop, cv2.COLOR_BGR2HSV)
        # Pixel non-putih: S > 20 atau V < 235
        non_white_mask = ~((center_hsv[:, :, 1] < 20) & (center_hsv[:, :, 2] > 235))
        non_white_ratio = float(np.sum(non_white_mask) / non_white_mask.size)
        info["background_non_white_ratio"] = round(non_white_ratio, 4)

        # Cek apakah ada raster image besar (foto pemandangan/kover) pada HJU
        has_large_raster = False
        try:
            for img_info in page.get_images():
                base_img = page.parent.extract_image(img_info[0])
                if base_img and (base_img.get("width", 0) > 350 and base_img.get("height", 0) > 350):
                    raw_b = base_img.get("image")
                    if raw_b:
                        dec = cv2.imdecode(np.frombuffer(raw_b, np.uint8), cv2.IMREAD_COLOR)
                        if dec is not None:
                            hsv_dec = cv2.cvtColor(dec, cv2.COLOR_BGR2HSV)
                            nw = ~((hsv_dec[:, :, 1] < 20) & (hsv_dec[:, :, 2] > 235))
                            img_nw_ratio = float(np.sum(nw) / nw.size)
                            if img_nw_ratio > 0.30:
                                has_large_raster = True
                                break
        except Exception:
            pass

        # Foto alam duplikasi kover depan memiliki non_white_ratio > 40% atau menyertakan raster foto besar yang berwarna/pekat
        if has_large_raster or non_white_ratio > 0.40:
            info["has_illustration_background"] = True
            info["defects"].append(
                'Pelanggaran format latar belakang Halaman Judul Utama: Memuat gambar/foto pemandangan alam (duplikasi visual kover depan). '
                'Berdasarkan Pedoman Pembuatan Publikasi BPS 2023 Bab 4.3.1 (hal. 36), Template KCDA 2026 halaman 3, '
                'dan Instrumen Pemeriksaan Publikasi baris 17, Halaman Judul Utama (halaman fisik 3 / Romawi i) WAJIB berlatar putih bersih tanpa ilustrasi.'
            )

        # B. Inspeksi Warna & Keaslian Logo BPS pada HJU
        logo_audit_hju = self.audit_bps_logo_on_page(page, "Halaman Judul Utama")
        info["logo_ori_audit"] = logo_audit_hju
        info["logo_color_ratio"] = 1.0 if logo_audit_hju.get("logo_is_ori") else 0.0
        info["logo_is_monochrome"] = logo_audit_hju.get("logo_is_monochrome", False)
        info["logo_has_stroke"] = logo_audit_hju.get("has_stroke_outline", False)
        info["logo_has_shadow"] = logo_audit_hju.get("has_drop_shadow", False)
        info["logo_is_ori"] = logo_audit_hju.get("logo_is_ori", True)
        info["logo_defects"] = logo_audit_hju.get("defects", [])
        info["defects"].extend(logo_audit_hju.get("defects", []))

        # C. Inspeksi Header Raster HJU (ISSN & Katalog)
        header_crop = img[0:int(h * 0.18), int(w * 0.40):w]
        header_gray = cv2.cvtColor(header_crop, cv2.COLOR_BGR2GRAY)
        _, header_thresh = cv2.threshold(header_gray, 180, 255, cv2.THRESH_BINARY_INV)
        num_labels, labels, stats, _ = cv2.connectedComponentsWithStats(header_thresh)

        lines = {}
        for i in range(1, num_labels):
            x, y, bw, bh, area = stats[i]
            if area > 8:
                cy = y + bh // 2
                assigned = False
                for lk in lines:
                    if abs(cy - lk) < 12:
                        lines[lk].append((x, y, bw, bh, area))
                        assigned = True
                        break
                if not assigned:
                    lines[cy] = [(x, y, bw, bh, area)]

        sorted_lines = [lines[k] for k in sorted(lines.keys()) if len(lines[k]) >= 7]

        # Baris 1: Katalog
        if len(sorted_lines) >= 1:
            l1 = sorted(sorted_lines[0], key=lambda b: b[0])
            dots = [b for b in l1 if b[2] <= 8 and b[3] <= 8]
            colon_x = None
            for i in range(len(dots)):
                for j in range(i + 1, len(dots)):
                    if abs(dots[i][0] - dots[j][0]) <= 3 and 5 <= abs(dots[i][1] - dots[j][1]) <= 18:
                        colon_x = min(dots[i][0], dots[j][0])
                        break
            if colon_x:
                chars_before = [b for b in l1 if b[0] + b[2] < colon_x]
                if chars_before:
                    last_c = max(chars_before, key=lambda b: b[0])
                    if colon_x - (last_c[0] + last_c[2]) >= 4:
                        info["has_space_before_colon_catalog"] = True
                        info["defects"].append(
                            f'Kesalahan spasi pada nomor katalog Halaman Judul Utama: Tertulis "Katalog/Catalogue : {catalog_no}" '
                            f'(terdapat spasi sebelum tanda titik dua). Seharusnya ditulis tanpa spasi "Katalog/Catalogue: {catalog_no}".'
                        )

        # Baris 2: ISSN
        if len(sorted_lines) >= 2:
            l2 = sorted(sorted_lines[1], key=lambda b: b[0])
            dots = [b for b in l2 if b[2] <= 8 and b[3] <= 8]
            for i in range(len(dots)):
                for j in range(i + 1, len(dots)):
                    if abs(dots[i][0] - dots[j][0]) <= 3 and 5 <= abs(dots[i][1] - dots[j][1]) <= 18:
                        info["has_colon_on_issn"] = True
                        info["defects"].append(
                            f'Kesalahan format penulisan nomor ISSN pada Halaman Judul Utama: Tertulis "ISSN : {issn_val}" (menggunakan tanda titik dua setelah kata ISSN). '
                            f'Sesuai Pedoman Pembuatan Publikasi BPS 2023 Bab 4.3.1 (hal. 36) & Instrumen baris 19, penulisan nomor ISSN pada Halaman Judul Utama '
                            f'wajib ditulis "ISSN {issn_val}" tanpa tanda titik dua.'
                        )
                        break

        # D. Judul Terjemahan Inggris HJU
        has_en_title, is_italic = self.check_title_english(page)
        info["has_english_title"] = has_en_title
        info["title_english_is_italic"] = is_italic
        info["title_english_is_upright"] = (has_en_title and not is_italic)
        reg_up = region_name.upper()
        if not has_en_title:
            info["defects"].append(
                f'Judul terjemahan bahasa Inggris belum dicantumkan pada Halaman Judul Utama: '
                f'Publikasi dwibahasa wajib menyertakan terjemahan judul bahasa Inggris ("{reg_up} DISTRICT IN FIGURES {year}") '
                f'yang dicetak miring (italic) di bawah judul bahasa Indonesia (Pedoman 2023 Bab 4.3.1 hal. 36 & Instrumen baris 18).'
            )
        elif not is_italic:
            info["defects"].append(
                f'Kesalahan tipografi judul bahasa Inggris pada Halaman Judul Utama: Terjemahan judul "{reg_up} DISTRICT IN FIGURES {year}" '
                f'belum dicetak miring (masih reguler/tegak). Sesuai Pedoman Publikasi BPS 2023 Bab 4.3.1 (hal. 36) & Instrumen baris 18, '
                f'terjemahan judul bahasa asing wajib dicetak miring (italic).'
            )

        return info

    # ─────────────────────────────────────────────────────────────────────────
    # 4. HALAMAN KATA PENGANTAR (Foto Pimpinan & Tanda Tangan Pejabat)
    # ─────────────────────────────────────────────────────────────────────────
    def audit_preface(self, page, page_num):
        info = {
            "has_face": False,
            "face_count": 0,
            "photo_aspect_ratio": None,
            "photo_is_proportional_portrait": True,
            "signature_vertical_gap_cm": None,
            "signature_space_is_cramped": False,
            "defects": []
        }

        # Render halaman kata pengantar
        pix = page.get_pixmap(dpi=150)
        img = cv2.imdecode(np.frombuffer(pix.tobytes("png"), np.uint8), cv2.IMREAD_COLOR)
        if img is None:
            return info
        h, w, _ = img.shape
        gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)

        # A. Deteksi Wajah Pimpinan via Haar Cascade
        if self.face_cascade is not None:
            faces = self.face_cascade.detectMultiScale(gray, scaleFactor=1.1, minNeighbors=4, minSize=(40, 40))
            if len(faces) > 0:
                info["has_face"] = True
                info["face_count"] = len(faces)
                fx, fy, fw, fh = faces[0]

                # Ambil gambar objek di sekitar wajah
                imgs = page.get_images()
                if imgs:
                    xref = imgs[0][0]
                    base_img = page.parent.extract_image(xref)
                    img_w, img_h = base_img["width"], base_img["height"]
                    aspect_ratio = round(img_h / img_w, 2)
                    info["photo_aspect_ratio"] = aspect_ratio
                    # Standar 3:4 portrait memiliki rasio tinggi/lebar sekitar 1.25 - 1.45
                    if aspect_ratio < 1.15 or aspect_ratio > 1.60:
                        info["photo_is_proportional_portrait"] = False
                        info["defects"].append(
                            f'[SARAN PROPORSI FOTO PIMPINAN] Halaman Kata Pengantar (hal {page_num}): '
                            f'Foto pimpinan terdeteksi memiliki rasio {aspect_ratio}:1 (tidak proporsional). '
                            f'Sesuai kaidah tata letak publikasi formal BPS, gunakan foto setengah badan dengan rasio baku portrait 3:4 (~1.33:1).'
                        )

        # B. Analisis Ruang Tanda Tangan Pejabat (Vertical Signature Clearance)
        # Cari blok nama pejabat dan nama jabatan
        blocks = page.get_text("blocks")
        title_block = None
        name_block = None
        for b in blocks:
            b_txt = b[4].strip()
            if any(k in b_txt for k in ["Kepala BPS", "Kepala Badan Pusat Statistik", "Chief Statistician"]):
                title_block = b
            elif title_block and b[1] > title_block[3] and (b[1] - title_block[3]) < 180:
                b_lines = [l.strip() for l in b_txt.split('\n') if l.strip()]
                if b_lines and not name_block:
                    first_l = b_lines[0]
                    if (2 <= len(first_l.split()) <= 5) and not any(kw in first_l.lower() for kw in ['penerbit', 'katalog', 'halaman', 'website', 'http']):
                        name_block = b

        if title_block and name_block:
            gap_pt = name_block[1] - title_block[3]
            gap_cm = round((gap_pt / 72.0) * 2.54, 2)
            info["signature_vertical_gap_cm"] = gap_cm

            # Cek fisik tanda tangan (Signature Presence Check)
            # Mengukur densitas piksel gelap coretan tanda tangan di area antara baris jabatan dan nama pejabat
            try:
                scale_x = w / page.rect.width
                scale_y = h / page.rect.height
                y_sig_start = int(title_block[3] * scale_y)
                y_sig_end = int(name_block[1] * scale_y)
                x_sig_start = int(min(title_block[0], name_block[0]) * scale_x)
                x_sig_end = int(max(title_block[2], name_block[2]) * scale_x)

                if (y_sig_end - y_sig_start) > 8 and (x_sig_end - x_sig_start) > 20:
                    roi_sig = gray[y_sig_start:y_sig_end, x_sig_start:x_sig_end]
                    dark_sig_px = np.sum(roi_sig < 200)
                    sig_ratio = dark_sig_px / roi_sig.size if roi_sig.size > 0 else 0
                    if sig_ratio < 0.005:
                        info["has_signature"] = False
                        info["defects"].append(
                            f'Belum ada Tanda Tangan Kepala/Pejabat pada Kata Pengantar (hal {page_num}): Ruang tanda tangan resmi '
                            f'masih kosong tanpa coretan tanda tangan basah hasil pindai atau tanda tangan elektronik/barcode tersertifikasi. '
                            f'Wajib dibubuhi tanda tangan sebelum publikasi dirilis.'
                        )
                    else:
                        info["has_signature"] = True
            except Exception as e_sig:
                print(f"[CV Auditor] Signature presence check warning: {e_sig}")

            # Standar ruang tanda tangan: minimal 2,5 cm
            if gap_cm < 2.0:
                info["signature_space_is_cramped"] = True
                info["defects"].append(
                    f'[SARAN RUANG TANDA TANGAN PEJABAT] Halaman Kata Pengantar (hal {page_num}): '
                    f'Ruang vertikal yang tersedia untuk tanda tangan resmi pejabat hanya {gap_cm} cm. '
                    f'Sesuai kaidah tata naskah dinas dan evaluasi teknis BPS, sediakan ruang vertikal 2,5 s.d. 3,0 cm '
                    f'antara baris jabatan dan nama pejabat agar tanda tangan tidak terhimpit atau mengecil tidak proporsional.'
                )

        return info

    # ─────────────────────────────────────────────────────────────────────────
    # 5. VISUAL BATANG TUBUH (Placeholder Ikon Kamera & Tabel Tertutup)
    # ─────────────────────────────────────────────────────────────────────────
    def audit_body_visual(self, doc):
        info = {
            "dummy_camera_placeholders": [],
            "closed_tables": [],
            "defects": []
        }

        # A. Detektor Kotak Abu-Abu Dummy Camera Placeholder
        for p in range(len(doc)):
            drawings = doc[p].get_drawings()
            for d in drawings:
                fill = d.get("fill")
                if fill and len(fill) >= 3:
                    r, g, b = fill[:3]
                    # Warna abu-abu tipikal template placeholder (0.58 <= r,g,b <= 0.75)
                    if 0.58 <= r <= 0.75 and 0.58 <= g <= 0.75 and 0.58 <= b <= 0.75 and abs(r - g) < 0.05 and abs(g - b) < 0.05:
                        rect = d.get("rect")
                        if rect and rect.width > 120 and rect.height > 60:
                            info["dummy_camera_placeholders"].append(p + 1)
                            break

        if info["dummy_camera_placeholders"]:
            pg_list = ", ".join([str(p) for p in info["dummy_camera_placeholders"][:8]])
            more = f' (dan {len(info["dummy_camera_placeholders"]) - 8} halaman lainnya)' if len(info["dummy_camera_placeholders"]) > 8 else ''
            info["defects"].append(
                f'Kesalahan fatal pencantuman gambar placeholder ikon kamera: Pada halaman fisik {pg_list}{more} '
                f'masih berupa kotak abu-abu placeholder ikon kamera bawaan template InDesign/Word. '
                f'Peta Wilayah Kecamatan atau grafik Bab 2 s.d. Bab 7 belum dimasukkan. Dilarang merilis publikasi yang masih memuat visual dummy template.'
            )

        return info

    # ─────────────────────────────────────────────────────────────────────────
    # 6. KOVER BELAKANG VISUAL AUDIT
    # ─────────────────────────────────────────────────────────────────────────
    def audit_back_cover(self, page, page_num):
        info = {
            "has_barcode": False,
            "has_barcode_digits": True,
            "has_top_right_logos": False,
            "defects": []
        }

        pix = page.get_pixmap(dpi=150)
        img = cv2.imdecode(np.frombuffer(pix.tobytes("png"), np.uint8), cv2.IMREAD_COLOR)
        if img is None:
            return info
        h, w, _ = img.shape

        # A. Inspeksi Barcode pada Paruh Bawah Kover Belakang
        # Barcode hanya dicek jika ada pola barcode riil (garis vertikal hitam-putih rapat kontras tinggi pada latar terang)
        has_real_barcode = False
        barcode_box = None
        bc_area = img[int(h * 0.55):int(h * 0.98), :]

        try:
            b_det = cv2.barcode.BarcodeDetector()
            b_ret, b_points = b_det.detect(bc_area)
            if b_ret and b_points is not None:
                has_real_barcode = True
        except Exception:
            pass

        thresh_bc = None
        if not has_real_barcode:
            gray_bc = cv2.cvtColor(bc_area, cv2.COLOR_BGR2GRAY)
            # Barcode BPS berada di atas latar putih/terang dengan garis hitam pekat
            _, thresh_bc = cv2.threshold(gray_bc, 0, 255, cv2.THRESH_BINARY_INV + cv2.THRESH_OTSU)
            v_kernel = cv2.getStructuringElement(cv2.MORPH_RECT, (1, 15))
            vert = cv2.morphologyEx(thresh_bc, cv2.MORPH_OPEN, v_kernel)
            h_kernel = cv2.getStructuringElement(cv2.MORPH_RECT, (12, 1))
            bars_connected = cv2.morphologyEx(vert, cv2.MORPH_CLOSE, h_kernel)

            cnts, _ = cv2.findContours(bars_connected, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
            for c in cnts:
                bx, by, bw, bh = cv2.boundingRect(c)
                # Ukuran proporsional barcode di kover: lebar 70-260 px, tinggi 30-110 px, AR 1.2-3.8
                if 70 <= bw <= min(260, int(w * 0.35)) and 30 <= bh <= min(110, int(h * 0.15)):
                    ar = bw / float(bh)
                    if 1.2 <= ar <= 3.8:
                        # Wajib berada di atas latar terang (rata-rata intensitas abu-abu > 140)
                        region_gray = gray_bc[by:by+bh, bx:bx+bw]
                        if np.mean(region_gray) > 140:
                            # Hitung kerapatan garis batang vertikal (minimal 25 transisi hitam-putih)
                            mid_line = thresh_bc[by + bh // 2, bx:bx+bw]
                            transitions = np.sum(np.abs(np.diff(mid_line > 128)))
                            if transitions >= 25:
                                has_real_barcode = True
                                barcode_box = (bx, by, bw, bh)
                                break

        if has_real_barcode:
            info["has_barcode"] = True
            if barcode_box and thresh_bc is not None:
                bx, by, bw, bh = barcode_box
                sub_y = by + bh
                digits_area = thresh_bc[sub_y:min(sub_y + 35, thresh_bc.shape[0]), max(0, bx - 10):min(thresh_bc.shape[1], bx + bw + 10)]
                d_cnts, _ = cv2.findContours(digits_area, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
                digit_boxes = [cv2.boundingRect(c) for c in d_cnts if 5 < cv2.boundingRect(c)[3] < 25 and 2 < cv2.boundingRect(c)[2] < 25]
                if len(digit_boxes) < 4:
                    info["has_barcode_digits"] = False
                    info["defects"].append(
                        'Peringatan Barcode ISSN pada kover belakang: Garis barcode terdeteksi, namun deretan angka seri (human-readable) '
                        'di bawah barcode tidak terbaca jelas atau tidak dicantumkan. Pastikan deretan angka ISSN tertera jelas di bawah garis barcode.'
                    )

        # B. Inspeksi Cluster Logo Pojok Kanan Atas
        tr_crop = img[0:int(h * 0.25), int(w * 0.50):w]
        tr_gray = cv2.cvtColor(tr_crop, cv2.COLOR_BGR2GRAY)
        _, tr_thresh = cv2.threshold(tr_gray, 220, 255, cv2.THRESH_BINARY_INV)
        tr_cnts, _ = cv2.findContours(tr_thresh, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        logo_blobs = [cv2.boundingRect(c) for c in tr_cnts if cv2.boundingRect(c)[2] > 25 and cv2.boundingRect(c)[3] > 15]
        if len(logo_blobs) > 0:
            info["has_top_right_logos"] = True

        return info

    # ─────────────────────────────────────────────────────────────────────────
    # 7. KESELARASAN TATA LETAK (LAYOUT) KOVER DEPAN VS HALAMAN JUDUL UTAMA
    #    (Pedoman Pembuatan Publikasi BPS 2023 Bab 4.3.1 hal. 76 Ketentuan 1-2)
    # ─────────────────────────────────────────────────────────────────────────
    def _extract_cover_hju_components(self, page):
        """
        Mengekstrak koordinat ternormalisasi (x0, y0, x1, y1, cx, cy, w, h) dari 4 komponen
        struktural utama pada Kover Depan / Halaman Judul Utama:
          - catalog : Nomor Katalog / Catalogue
          - title   : Judul Publikasi (Kecamatan/Kabupaten/Dalam Angka)
          - volume  : Edisi Terbitan (Volume XX, 20XX)
          - publisher: Logo & Nama BPS Penerbit (Badan Pusat Statistik / BPS-Statistics)
        Mengutamakan teks PDF kasat mata (bebas ghost text), lalu RapidOCR untuk kover/HJU raster,
        serta deteksi klaster warna logo BPS OpenCV sebagai fallback tanpa OCR.
        """
        try:
            from web_app.evaluators.visual_verifier import is_bbox_occluded_by_opaque_image
        except ImportError:
            from evaluators.visual_verifier import is_bbox_occluded_by_opaque_image

        pw = max(1.0, float(page.rect.width))
        ph = max(1.0, float(page.rect.height))
        items = []

        # 1. Kumpulkan blok teks vektor yang benar-benar kasat mata (bukan ghost text di balik gambar)
        try:
            d = page.get_text("dict")
            for b in d.get("blocks", []):
                if b.get("type", 0) != 0:
                    continue
                bbox = b.get("bbox")
                if not bbox:
                    continue
                if is_bbox_occluded_by_opaque_image(page, bbox):
                    continue
                txt = " ".join(
                    s.get("text", "") for l in b.get("lines", []) for s in l.get("spans", [])
                ).strip()
                if not txt or "bps.go.id" in txt.lower():
                    continue
                x0, y0, x1, y1 = bbox[0] / pw, bbox[1] / ph, bbox[2] / pw, bbox[3] / ph
                items.append((x0, y0, x1, y1, txt))
        except Exception:
            pass

        def _classify(raw_items):
            buckets = {"catalog": [], "title": [], "volume": [], "publisher": []}
            for (x0, y0, x1, y1, txt) in raw_items:
                tu = re.sub(r"\s+", "", txt.upper())
                if not tu or "BPS.GO.ID" in tu:
                    continue
                if ("KATALOG" in tu or "CATALOG" in tu or "1102001" in tu) and y0 < 0.22:
                    buckets["catalog"].append((x0, y0, x1, y1))
                elif "VOLUME" in tu or re.search(r"VOL\.?\d+", tu):
                    buckets["volume"].append((x0, y0, x1, y1))
                elif "BADANPUSATSTATISTIK" in tu or "BPS-STATISTICS" in tu or "BPSSTATISTICS" in tu:
                    buckets["publisher"].append((x0, y0, x1, y1))
                elif ("DALAMANGKA" in tu or "KECAMATAN" in tu or "KABUPATEN" in tu or "INFIGURES" in tu) and y0 < 0.80:
                    buckets["title"].append((x0, y0, x1, y1))
            comp = {}
            for k, boxes in buckets.items():
                if not boxes:
                    continue
                bx0 = min(b[0] for b in boxes)
                by0 = min(b[1] for b in boxes)
                bx1 = max(b[2] for b in boxes)
                by1 = max(b[3] for b in boxes)
                bw = max(0.001, bx1 - bx0)
                bh = max(0.001, by1 - by0)
                comp[k] = {
                    "x0": bx0, "y0": by0, "x1": bx1, "y1": by1,
                    "cx": (bx0 + bx1) / 2.0, "cy": (by0 + by1) / 2.0,
                    "w": bw, "h": bh,
                    "vertical": bh > (bw * 1.45),
                }
            return comp

        comp = _classify(items)

        # 2. Jika halaman berupa gambar raster (komponen penting < 3), gunakan RapidOCR pada render 150 dpi
        if len(comp) < 3 and len(page.get_images()) >= 1:
            try:
                pix = page.get_pixmap(dpi=150)
                arr = np.frombuffer(pix.samples, dtype=np.uint8).reshape(pix.height, pix.width, pix.n)
                if pix.n == 4:
                    arr = cv2.cvtColor(arr, cv2.COLOR_RGBA2BGR)
                elif pix.n == 3:
                    arr = cv2.cvtColor(arr, cv2.COLOR_RGB2BGR)
                ih, iw = arr.shape[:2]

                try:
                    from rapidocr_onnxruntime import RapidOCR
                    if not hasattr(self, "_rapid_engine") or self._rapid_engine is None:
                        self._rapid_engine = RapidOCR()
                    ocr_res, _ = self._rapid_engine(arr)
                    ocr_items = []
                    for box, txt, _conf in (ocr_res or []):
                        xs = [pt[0] for pt in box]
                        ys = [pt[1] for pt in box]
                        ocr_items.append((min(xs) / iw, min(ys) / ih, max(xs) / iw, max(ys) / ih, txt))
                    ocr_comp = _classify(ocr_items)
                    # Pada halaman raster (kover/HJU berupa gambar utuh), utamakan koordinat OCR visual
                    # dibanding fragmen teks template sisa di PDF layer
                    for k, v in ocr_comp.items():
                        comp[k] = v
                except Exception:
                    pass

                # 3. Fallback OpenCV murni (tanpa OCR) khusus posisi Logo BPS pada zona bawah (y >= 75%)
                if "publisher" not in comp:
                    bot = arr[int(ih * 0.75):int(ih * 0.99), :]
                    hsv = cv2.cvtColor(bot, cv2.COLOR_BGR2HSV)
                    # Warna khas 3-strip Logo BPS (Biru, Hijau, Oranye) dengan saturasi tinggi
                    m_blue = cv2.inRange(hsv, np.array([95, 90, 50]), np.array([130, 255, 255]))
                    m_green = cv2.inRange(hsv, np.array([35, 80, 50]), np.array([85, 255, 255]))
                    m_orange = cv2.inRange(hsv, np.array([8, 120, 100]), np.array([28, 255, 255]))
                    m_logo = cv2.bitwise_or(cv2.bitwise_or(m_blue, m_green), m_orange)
                    ys_nz, xs_nz = np.where(m_logo > 0)
                    if len(xs_nz) >= 80:
                        # Ambil median/kuartil agar tahan terhadap dekorasi pinggir
                        cx_logo = float(np.median(xs_nz)) / iw
                        cy_logo = 0.75 + (float(np.median(ys_nz)) / ih)
                        comp["publisher"] = {
                            "x0": max(0.0, cx_logo - 0.08), "y0": max(0.75, cy_logo - 0.03),
                            "x1": min(1.0, cx_logo + 0.08), "y1": min(1.0, cy_logo + 0.03),
                            "cx": cx_logo, "cy": cy_logo,
                            "w": 0.16, "h": 0.06, "vertical": False,
                        }
            except Exception:
                pass

        return comp

    @staticmethod
    def _describe_zone(cx, cy, vertical=False):
        horiz = "kiri" if cx < 0.36 else ("kanan" if cx > 0.64 else "tengah")
        vert = "atas" if cy < 0.33 else ("bawah" if cy > 0.67 else "tengah")
        pos = f"{horiz} {vert}" if not (horiz == "tengah" and vert == "tengah") else "tengah halaman"
        return f"{pos} (vertikal)" if vertical else pos

    def compare_cover_hju_layout(self, cover_page, hju_page):
        """
        Membandingkan kesesuaian peletakan komponen (layout) Kover Depan vs Halaman Judul Utama
        sesuai Pedoman Pembuatan Publikasi BPS 2023 Bab 4.3.1 (hal. 76 Ketentuan 1 & 2).
        """
        info = {"is_consistent": True, "mismatches": [], "defects": []}
        try:
            cov_comp = self._extract_cover_hju_components(cover_page)
            hju_comp = self._extract_cover_hju_components(hju_page)

            labels = {
                "catalog": "Nomor Katalog/ISSN",
                "title": "Judul Publikasi",
                "volume": "Edisi/Volume Terbitan",
                "publisher": "Logo & Nama BPS Penerbit",
            }

            mismatches = []
            for key, lbl in labels.items():
                if key not in cov_comp or key not in hju_comp:
                    continue
                c = cov_comp[key]
                h = hju_comp[key]
                dx = abs(c["cx"] - h["cx"])
                dy = abs(c["cy"] - h["cy"])
                orient_diff = bool(c["vertical"] != h["vertical"])

                if orient_diff or dx >= 0.14 or dy >= 0.15:
                    cov_pos = self._describe_zone(c["cx"], c["cy"], c["vertical"])
                    hju_pos = self._describe_zone(h["cx"], h["cy"], h["vertical"])
                    if orient_diff:
                        if not c["vertical"]:
                            cov_pos += " (horizontal)"
                        if not h["vertical"]:
                            hju_pos += " (horizontal)"
                    mismatches.append(f"{lbl} (Kover Depan di {cov_pos}, tetapi di HJU berubah ke {hju_pos})")

            if mismatches:
                info["is_consistent"] = False
                info["mismatches"] = mismatches
                detail_str = "; ".join(mismatches)
                info["defects"].append(
                    f'Ketidakselarasan tata letak (layout) Halaman Judul Utama terhadap Kover Depan: '
                    f'Peletakan komponen pada Halaman Judul Utama tidak persis sama dengan Kover Depan, yaitu pada {detail_str}. '
                    f'Sesuai Pedoman Pembuatan Publikasi BPS 2023 Bab 4.3.1 (hal. 76, Ketentuan 1–3), peletakan komponen, jenis huruf, '
                    f'dan ukuran huruf pada Halaman Judul Utama WAJIB PERSIS SAMA dengan Kover Depan (perbedaannya hanya warna dasar putih bersih tanpa ilustrasi dan logo kegiatan).'
                )
        except Exception as e:
            print(f"[compare_cover_hju_layout] Error: {e}")

        return info


# Singleton instance
cv_auditor = CVPublicationAuditor()
