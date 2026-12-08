"""
Orkestrator Evaluasi Publikasi BPS (Phase 2 & 3)
Mengintegrasikan seluruh evaluator 11 anatomi publikasi, audit lintas halaman,
evaluasi BRS buletin, dan konektor Multi-Agent AI (Universal LLM BYOK).
"""
import logging
from .common import load_variation_cache, deduplicate_all_defects
from .kover_depan import evaluate_kover_depan
from .halaman_judul import evaluate_halaman_judul
from .katalog import evaluate_katalog
from .tim_penyusun import evaluate_tim_penyusun
from .kata_pengantar import evaluate_kata_pengantar
from .daftar_isi import evaluate_daftar_isi, evaluate_daftar_tabel_gambar
from .penjelasan_umum import evaluate_penjelasan_umum
from .batang_tubuh import evaluate_layout_isi
from .daftar_pustaka import evaluate_daftar_pustaka
from .kover_belakang import evaluate_kover_belakang
from .cross_page import apply_cross_page_checks
from .dwibahasa import audit_bilingual_compliance
from .agent_auditor import audit_publication_with_llm_agent
from .brs_auditor import evaluate_brs_document

logger = logging.getLogger("bps_orchestrator")

def analyze_defects(meta, custom_api_key=None, engine_mode="local_fast", pub_type="kcda", llm_model=None, provider="general", base_url=None):
    """
    Evaluasi Kepatuhan Publikasi BPS.
    Mendukung jenis publikasi: 'kcda', 'brs', 'dda', 'tematik'.
    Mendukung engine mode: 'local_fast', 'ai_agent', 'hybrid_consensus'.
    """
    pub_type = (pub_type or "kcda").lower()
    engine_mode = (engine_mode or "local_fast").lower()

    # 1. EVALUASI KHUSUS BRS (Berita Resmi Statistik)
    if pub_type == "brs":
        brs_res = evaluate_brs_document(meta)
        if engine_mode in ["ai_agent", "gemini_agent", "openai_agent", "hybrid_consensus"] and custom_api_key:
            llm_res = audit_publication_with_llm_agent(meta, provider=provider, api_key=custom_api_key, model=llm_model, pub_type="brs", base_url=base_url)
            for k, v in llm_res.items():
                if k in brs_res:
                    brs_res[k].extend(v)
                else:
                    brs_res[k] = v
        return deduplicate_all_defects(brs_res)

    # 2. EVALUASI BUKU KCDA / KDA / DDA / TEMATIK
    # A. Mode Agent Murni (jika dipilih)
    if engine_mode in ["ai_agent", "gemini_agent", "openai_agent"] and custom_api_key:
        agent_findings = audit_publication_with_llm_agent(meta, provider=provider, api_key=custom_api_key, model=llm_model, pub_type=pub_type, base_url=base_url)
        if agent_findings and any(agent_findings.values()):
            return deduplicate_all_defects(agent_findings)

    # B. Mode Mesin Lokal Heuristik & CV
    load_variation_cache()
    region = meta.get("region", "Wilayah")
    year = meta.get("year", 2026)
    
    kabupaten_str = meta.get("kabupaten") or f"Kabupaten {region}"
    kab_upper = kabupaten_str.upper()
    kab_raw = kabupaten_str.replace("Kabupaten ", "").replace("Kota ", "").strip().upper()

    pub_level = meta.get("pub_level", "kecamatan")
    if pub_level == "kota":
        level_id = "Kota"
        level_en = "Municipality"
        level_en_upper = "MUNICIPALITY"
    elif pub_level == "kabupaten":
        level_id = "Kabupaten"
        level_en = "Regency"
        level_en_upper = "REGENCY"
    else:
        level_id = "Kecamatan"
        level_en = "District"
        level_en_upper = "DISTRICT"

    kover_depan = evaluate_kover_depan(meta, kabupaten_str, kab_upper, kab_raw, level_id, level_en, level_en_upper)
    halaman_judul = evaluate_halaman_judul(meta, kabupaten_str, kab_upper, kab_raw, level_id, level_en, level_en_upper)
    halaman_katalog = evaluate_katalog(meta, kabupaten_str, kab_upper, kab_raw, level_id, level_en, level_en_upper)
    tim_penyusun = evaluate_tim_penyusun(meta, kabupaten_str, kab_upper, kab_raw, level_id, level_en, level_en_upper)
    kata_pengantar = evaluate_kata_pengantar(meta, kabupaten_str, kab_upper, kab_raw, level_id, level_en, level_en_upper)
    daftar_isi = evaluate_daftar_isi(meta)
    penjelasan_umum = evaluate_penjelasan_umum(meta)
    daftar_tabel_gambar = evaluate_daftar_tabel_gambar(meta)
    layout_isi = evaluate_layout_isi(meta, kabupaten_str, kab_upper, kab_raw, level_id, level_en, level_en_upper)
    daftar_pustaka = evaluate_daftar_pustaka(meta)
    kover_belakang = evaluate_kover_belakang(meta)

    raw_res = {
        "Kover depan: -": kover_depan,
        "Halaman Judul Utama: -": halaman_judul,
        "Halaman katalog: -": halaman_katalog,
        "Halaman Tim Penyusun: -": tim_penyusun,
        "Kata pengantar: -": kata_pengantar,
        "Daftar Isi: -": daftar_isi,
        "Penjelasan Umum:": penjelasan_umum,
        "Daftar Tabel/Gambar/Grafik/Lampiran:": daftar_tabel_gambar,
        "Layout Isi:": layout_isi,
        "Daftar Pustaka: -": daftar_pustaka,
        "Kover belakang: -": kover_belakang,
    }

    audit_bilingual_compliance(meta, raw_res)
    apply_cross_page_checks(meta, raw_res)

    # C. Mode Hybrid Consensus (Gabungkan Mesin Lokal + LLM Agent)
    if engine_mode == "hybrid_consensus" and custom_api_key:
        try:
            llm_findings = audit_publication_with_llm_agent(meta, provider=provider, api_key=custom_api_key, model=llm_model, pub_type=pub_type, base_url=base_url)
            for sec, items in llm_findings.items():
                if sec in raw_res:
                    for it in items:
                        if it not in raw_res[sec]:
                            raw_res[sec].append(f"[AI AGENT] {it}")
        except Exception as e:
            logger.error(f"Hybrid consensus agent call failed: {e}")

    return deduplicate_all_defects(raw_res)
