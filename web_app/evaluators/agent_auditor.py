"""
Modul General AI Agent Auditor (Universal LLM & BYOK)
Memungkinkan pengguna menggunakan API Key pribadi dari penyedia AI manapun
(General OpenAI-Compatible, Google Generative AI, Anthropic, Ollama, Local LLM, atau Enterprise Gateway BPS)
untuk mengevaluasi naskah publikasi BPS (KCDA, BRS, DDA, Tematik).
"""
import os
import json
import logging
import requests
import time

logger = logging.getLogger("bps_agent_auditor")

def _detect_provider(provider, api_key, base_url):
    """Mendeteksi protokol AI yang sesuai secara cerdas."""
    prov = (provider or "general").strip().lower()
    key = (api_key or "").strip()
    base = (base_url or "").strip().lower()

    if "google" in prov or "gemini" in prov:
        return "google"
    if "anthropic" in prov or "claude" in prov:
        return "anthropic"
    if "ollama" in prov or "localhost" in base or "127.0.0.1" in base:
        return "openai_compatible"

    # Auto-detect berdasarkan pola kunci API jika provider general
    if prov in ["general", "auto", "byok", ""]:
        if key.startswith("AIza"):
            return "google"
        if key.startswith("sk-ant-"):
            return "anthropic"
        return "openai_compatible"

    return "openai_compatible"

def test_llm_connection(api_key, base_url=None, model=None, provider="general"):
    """
    Uji konektivitas cepat ke API AI Agent pilihan pengguna.
    Mengirim ping ringan untuk memverifikasi autentikasi dan model.
    """
    if not api_key and not base_url:
        return {"status": "error", "message": "Kunci API (API Key) atau Base URL wajib diisi."}

    protocol = _detect_provider(provider, api_key, base_url)
    start_t = time.time()

    try:
        if protocol == "google":
            raw_model = (model or "gemini-2.5-flash").strip().replace("–", "-").replace("—", "-")
            candidates = [raw_model]
            for fb in ["gemini-2.5-flash", "gemini-2.0-flash", "gemini-1.5-flash-latest"]:
                if fb not in candidates:
                    candidates.append(fb)

            for candidate in candidates:
                url = f"https://generativelanguage.googleapis.com/v1beta/models/{candidate}:generateContent?key={api_key.strip()}"
                payload = {
                    "contents": [{"parts": [{"text": "Ketik satu kata: PONG"}]}],
                    "generationConfig": {"maxOutputTokens": 5}
                }
                resp = requests.post(url, json=payload, timeout=15)
                latency = int((time.time() - start_t) * 1000)
                if resp.status_code == 200:
                    msg = f"Koneksi berhasil! Model '{candidate}' merespons dalam {latency}ms."
                    if candidate != raw_model:
                        msg += f" (Model '{raw_model}' tidak tersedia, otomatis dialihkan ke '{candidate}')."
                    return {
                        "status": "ok",
                        "protocol": "Google Generative AI",
                        "model": candidate,
                        "suggested_model": candidate,
                        "latency_ms": latency,
                        "message": msg
                    }
                elif resp.status_code == 404:
                    continue
                else:
                    err_text = resp.text[:200]
                    return {"status": "error", "message": f"HTTP {resp.status_code}: {err_text}"}

            # If all candidates returned 404, query ListModels for active models
            try:
                list_url = f"https://generativelanguage.googleapis.com/v1beta/models?key={api_key.strip()}"
                list_resp = requests.get(list_url, timeout=10)
                if list_resp.status_code == 200:
                    models_list = list_resp.json().get('models', [])
                    avail = [
                        m['name'].replace('models/', '') 
                        for m in models_list 
                        if 'generateContent' in m.get('supportedGenerationMethods', [])
                    ]
                    flash_or_pro = [m for m in avail if 'gemini' in m and not m.endswith('-tuning')]
                    top_models = flash_or_pro[:5] if flash_or_pro else avail[:5]
                    best_pick = top_models[0] if top_models else "gemini-2.5-flash"
                    return {
                        "status": "error",
                        "suggested_model": best_pick,
                        "message": f"Model '{raw_model}' tidak tersedia untuk akun Anda. Model yang aktif: {', '.join(top_models)}. Silakan gunakan ID Model '{best_pick}'."
                    }
            except Exception:
                pass

            return {
                "status": "error",
                "suggested_model": "gemini-2.5-flash",
                "message": f"Model '{raw_model}' tidak ditemukan (HTTP 404). Silakan gunakan ID Model 'gemini-2.5-flash' atau 'gemini-2.0-flash'."
            }

        elif protocol == "anthropic":
            model_name = (model or "claude-3-5-sonnet-20241022").strip()
            url = "https://api.anthropic.com/v1/messages"
            headers = {
                "x-api-key": api_key.strip(),
                "anthropic-version": "2023-06-01",
                "Content-Type": "application/json"
            }
            payload = {
                "model": model_name,
                "max_tokens": 5,
                "messages": [{"role": "user", "content": "ping"}]
            }
            resp = requests.post(url, headers=headers, json=payload, timeout=15)
            latency = int((time.time() - start_t) * 1000)
            if resp.status_code == 200:
                return {
                    "status": "ok",
                    "protocol": "Anthropic Claude API",
                    "model": model_name,
                    "latency_ms": latency,
                    "message": f"Koneksi berhasil! Model '{model_name}' merespons dalam {latency}ms."
                }
            else:
                err_text = resp.text[:200]
                return {"status": "error", "message": f"HTTP {resp.status_code}: {err_text}"}

        else:
            # Standar Universal OpenAI-Compatible (OpenAI, DeepSeek, Groq, Ollama, vLLM, Azure, BPS Gateway)
            model_name = (model or "gpt-4o-mini").strip()
            endpoint = (base_url or "").strip().rstrip("/")
            if not endpoint:
                endpoint = "https://api.openai.com/v1"
            url = f"{endpoint}/chat/completions"
            headers = {
                "Authorization": f"Bearer {api_key.strip()}" if api_key else "",
                "Content-Type": "application/json"
            }
            payload = {
                "model": model_name,
                "messages": [{"role": "user", "content": "ping"}],
                "max_tokens": 5
            }
            resp = requests.post(url, headers=headers, json=payload, timeout=15)
            latency = int((time.time() - start_t) * 1000)
            if resp.status_code == 200:
                return {
                    "status": "ok",
                    "protocol": "Universal REST (OpenAI-Compatible)",
                    "model": model_name,
                    "latency_ms": latency,
                    "message": f"Koneksi berhasil! Endpoint '{endpoint}' merespons dalam {latency}ms."
                }
            else:
                err_text = resp.text[:200]
                return {"status": "error", "message": f"HTTP {resp.status_code}: {err_text}"}

    except requests.exceptions.Timeout:
        return {"status": "error", "message": "Waktu tunggu habis (Timeout 15 detik). Periksa koneksi internet atau status endpoint."}
    except Exception as e:
        return {"status": "error", "message": f"Gagal terhubung: {str(e)}"}

def audit_publication_with_llm_agent(meta, provider="general", api_key=None, model=None, pub_type="kcda", base_url=None):
    """
    Melakukan audit kepatuhan publikasi menggunakan LLM Agent Universal (BYOK).
    """
    if not api_key or not api_key.strip():
        logger.warning("API key tidak disediakan untuk LLM agent. Melewatkan audit LLM.")
        return {}

    api_key = api_key.strip()
    region = meta.get("region", "Wilayah")
    year = meta.get("year", 2026)
    kabupaten = meta.get("kabupaten", f"Kabupaten {region}")
    
    # Ambil intisari teks naskah publikasi untuk dikirim ke LLM
    text_samples = []
    pages_text = meta.get("pages_text", {})
    for p in sorted(pages_text.keys())[:15]:  # Halaman preliminaries
        t = pages_text.get(p, "").strip()
        if t:
            text_samples.append(f"--- HALAMAN FISIK {p+1} ---\n{t[:1200]}")
            
    # Sampel beberapa halaman isi & tabel
    for p in sorted(pages_text.keys())[15:25]:
        t = pages_text.get(p, "").strip()
        if t:
            text_samples.append(f"--- HALAMAN FISIK {p+1} (ISI) ---\n{t[:1000]}")

    doc_sample_text = "\n\n".join(text_samples)

    system_instruction = f"""Anda adalah Auditor Ahli Tata Kelola dan Kepatuhan Publikasi BPS (Badan Pusat Statistik RI).
Tugas Anda adalah memeriksa dokumen publikasi BPS "{pub_type.upper()}: {region} {year}" berdasarkan Pedoman Pembuatan Publikasi BPS 2023 & Perka BPS.

Evaluasi kepatuhan pada 10 komponen anatomi resmi:
1. Kover depan (Nomor katalog, ISSN, judul dwibahasa, edisi terbitan)
2. Halaman Judul Utama (Tanpa foto pemandangan, kesatuan logo BPS berwarna)
3. Halaman Katalog (Ukuran buku 14,8 cm x 21 cm, jumlah halaman sinkron, nama instansi tidak disingkat)
4. Tim Penyusun (Jabatan bahasa Inggris tunggal/jamak, edisi terbitan)
5. Kata Pengantar (Foto pejabat di kiri, teks dwibahasa sinkron, tahun)
6. Daftar Isi (Penulisan judul, rujukan nomor halaman)
7. Daftar Tabel/Gambar/Grafik (Konsistensi penamaan)
8. Layout Batang Tubuh & Tabel Statistik (Catatan sebelum Sumber, notasi nol mutlak En Dash '–', rentang tahun En Dash '–', perataan angka rata kanan)
9. Daftar Pustaka (Standar penulisan APA)
10. Kover Belakang (Klaster logo resmi BPS, barcode ISSN)

ATURAN OUTPUT:
Kembalikan HANYA format JSON valid berikut (tanpa markdown backtick):
{{
  "Kover depan: -": ["temuan 1", "temuan 2"],
  "Halaman Judul Utama: -": ["temuan 1"],
  "Halaman katalog: -": ["temuan 1"],
  "Halaman Tim Penyusun: -": [],
  "Kata pengantar: -": [],
  "Daftar Isi: -": [],
  "Daftar Tabel/Gambar/Grafik/Lampiran:": [],
  "Layout Isi:": ["temuan 1"],
  "Daftar Pustaka: -": [],
  "Kover belakang: -": []
}}
"""

    user_prompt = f"""Wilayah: {region} ({kabupaten})
Tahun: {year}
Jenis Publikasi: {pub_type.upper()}

Kutipan Ekstraksi Halaman Naskah:
{doc_sample_text}

Lakukan audit dan berikan daftar temuan format & tipografi resmi BPS:"""

    protocol = _detect_provider(provider, api_key, base_url)

    if protocol == "google":
        model_name = (model or "gemini-2.5-flash").strip().replace("–", "-").replace("—", "-")
        return _call_google_rest(api_key, model_name, system_instruction, user_prompt)
    elif protocol == "anthropic":
        model_name = model or "claude-3-5-sonnet-20241022"
        return _call_anthropic_rest(api_key, model_name, system_instruction, user_prompt)
    else:
        model_name = model or "gpt-4o-mini"
        endpoint = (base_url or "https://api.openai.com/v1").rstrip("/")
        return _call_openai_compatible_rest(api_key, endpoint, model_name, system_instruction, user_prompt)

def _call_google_rest(api_key, model_name, system_instruction, user_prompt):
    model_name = (model_name or "gemini-2.5-flash").strip().replace("–", "-").replace("—", "-")
    models_to_try = [model_name]
    for fb in ["gemini-2.5-flash", "gemini-2.0-flash"]:
        if fb not in models_to_try:
            models_to_try.append(fb)

    for cur_model in models_to_try:
        url = f"https://generativelanguage.googleapis.com/v1beta/models/{cur_model}:generateContent?key={api_key}"
        payload = {
            "contents": [
                {
                    "parts": [
                        {"text": f"{system_instruction}\n\n{user_prompt}"}
                    ]
                }
            ],
            "generationConfig": {
                "temperature": 0.1,
                "responseMimeType": "application/json"
            }
        }
        try:
            resp = requests.post(url, json=payload, timeout=45)
            if resp.status_code == 200:
                res_data = resp.json()
                text_out = res_data["candidates"][0]["content"]["parts"][0]["text"]
                return json.loads(text_out)
            elif resp.status_code == 404:
                logger.warning(f"Google model '{cur_model}' 404, mencoba model fallback...")
                continue
            else:
                logger.error(f"Google REST API error ({resp.status_code}): {resp.text}")
                return {}
        except Exception as e:
            logger.error(f"Exception calling Google REST API ({cur_model}): {e}")
            continue
    return {}

def _call_anthropic_rest(api_key, model_name, system_instruction, user_prompt):
    url = "https://api.anthropic.com/v1/messages"
    headers = {
        "x-api-key": api_key,
        "anthropic-version": "2023-06-01",
        "Content-Type": "application/json"
    }
    payload = {
        "model": model_name,
        "system": system_instruction,
        "messages": [
            {"role": "user", "content": user_prompt}
        ],
        "max_tokens": 4096,
        "temperature": 0.1
    }
    try:
        resp = requests.post(url, headers=headers, json=payload, timeout=45)
        if resp.status_code == 200:
            res_data = resp.json()
            text_out = res_data["content"][0]["text"].strip()
            if text_out.startswith("```"):
                text_out = text_out.split("```")[1]
                if text_out.startswith("json"):
                    text_out = text_out[4:]
            return json.loads(text_out.strip())
        else:
            logger.error(f"Anthropic REST API error ({resp.status_code}): {resp.text}")
            return {}
    except Exception as e:
        logger.error(f"Exception calling Anthropic: {e}")
        return {}

def _call_openai_compatible_rest(api_key, base_url, model_name, system_instruction, user_prompt):
    url = f"{base_url}/chat/completions"
    headers = {
        "Authorization": f"Bearer {api_key}" if api_key else "",
        "Content-Type": "application/json"
    }
    payload = {
        "model": model_name,
        "messages": [
            {"role": "system", "content": system_instruction},
            {"role": "user", "content": user_prompt}
        ],
        "temperature": 0.1,
        "response_format": {"type": "json_object"}
    }
    try:
        resp = requests.post(url, headers=headers, json=payload, timeout=45)
        if resp.status_code == 200:
            res_data = resp.json()
            text_out = res_data["choices"][0]["message"]["content"]
            return json.loads(text_out)
        else:
            logger.error(f"OpenAI-Compatible REST API error ({resp.status_code}): {resp.text}")
            return {}
    except Exception as e:
        logger.error(f"Exception calling OpenAI-Compatible API: {e}")
        return {}
