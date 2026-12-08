/**
 * Sistem Evaluasi Publikasi BPS (KcDA / KDA 2026)
 * Client-side Controller & Dynamic UI Interactions
 */

document.addEventListener('DOMContentLoaded', () => {
    // ── 0. THEME SWITCHER (DARK / LIGHT PUTIH-OREN) ──
    function escapeHtml(str) {
        if (str === null || str === undefined) return '';
        return String(str)
            .replace(/&/g, '&amp;')
            .replace(/</g, '&lt;')
            .replace(/>/g, '&gt;')
            .replace(/"/g, '&quot;')
            .replace(/'/g, '&#039;');
    }

    const btnThemeToggle = document.getElementById('btn-theme-toggle');
    const themeIcon = document.getElementById('theme-icon');
    const themeText = document.getElementById('theme-text');

    function applyTheme(theme) {
        document.documentElement.setAttribute('data-theme', theme);
        try {
            localStorage.setItem('bps_theme', theme);
        } catch (e) {}

        if (btnThemeToggle && themeIcon && themeText) {
            if (theme === 'light') {
                themeIcon.textContent = '🌙';
                themeText.textContent = 'Mode Gelap';
                btnThemeToggle.setAttribute('title', 'Beralih ke Mode Gelap');
            } else {
                themeIcon.textContent = '☀️';
                themeText.textContent = 'Mode Terang';
                btnThemeToggle.setAttribute('title', 'Beralih ke Mode Terang (Putih-Oren)');
            }
        }
    }

    const currentTheme = document.documentElement.getAttribute('data-theme') || 'dark';
    applyTheme(currentTheme);

    if (btnThemeToggle) {
        btnThemeToggle.addEventListener('click', () => {
            const activeTheme = document.documentElement.getAttribute('data-theme') || 'dark';
            const nextTheme = (activeTheme === 'light') ? 'dark' : 'light';
            applyTheme(nextTheme);
            showToast(nextTheme === 'light' ? 'Mode Terang (Putih-Oren BPS) Aktif ☀️' : 'Mode Gelap Aktif 🌙', 'info', 2000);
        });
    }

    // ── CEGAH BROWSER MEMBUKA PDF SAAT DRAG-DROP DI LUAR KOTAK ──
    ['dragenter', 'dragover', 'dragleave', 'drop'].forEach(name => {
        window.addEventListener(name, (e) => {
            e.preventDefault();
        }, false);
    });

    window.addEventListener('drop', (e) => {
        e.preventDefault();
        if (e.dataTransfer && e.dataTransfer.files && e.dataTransfer.files.length > 0) {
            handlePdfsSelected(e.dataTransfer.files);
        }
    });

    // ── DOM ELEMENTS ──
    const btnOpenGuide = document.getElementById('btn-open-guide');
    const btnCloseGuide = document.getElementById('btn-close-guide');
    const guideModal = document.getElementById('guide-modal');

    const lanUrlCode = document.getElementById('lan-url');
    const lanPill = document.getElementById('lan-pill');

    const dropzone = document.getElementById('dropzone');
    const btnTriggerFile = document.getElementById('btn-trigger-file');
    const pdfInput = document.getElementById('pdf-input');
    const excelInput = document.getElementById('excel-input');
    const apiKeyInput = document.getElementById('api-key-input');
    const btnAnalyze = document.getElementById('btn-analyze-upload');
    const btnInstantAnalyze = document.getElementById('btn-instant-analyze');

    const fileChosen = document.getElementById('file-chosen');
    const chosenFileName = document.getElementById('chosen-file-name');
    const chosenFileSize = document.getElementById('chosen-file-size');
    const btnRemoveFile = document.getElementById('btn-remove-file');
    const btnAddMorePdf = document.getElementById('btn-add-more-pdf');
    const pdfAddInput = document.getElementById('pdf-add-input');
    const chosenFilesList = document.getElementById('chosen-files-list');
    const fileChosenMainIcon = document.getElementById('file-chosen-main-icon');

    const btnToggleSettings = document.getElementById('btn-toggle-settings');
    const settingsContent = document.getElementById('settings-content');
    const settingsArrow = document.getElementById('settings-arrow');

    const progressCard = document.getElementById('progress-card');
    const resultsContainer = document.getElementById('results-container');

    const auditBadgeCard = document.getElementById('audit-badge-card');
    const auditBadgeIcon = document.getElementById('audit-badge-icon');
    const auditBadgeTitle = document.getElementById('audit-badge-title');
    const auditBadgeCaption = document.getElementById('audit-badge-caption');
    const auditBadgeCount = document.getElementById('audit-badge-count');

    const statTotalDefects = document.getElementById('stat-total-defects');
    const statCleanSections = document.getElementById('stat-clean-sections');
    const statDummyImages = document.getElementById('stat-dummy-images');
    const statISSNConsistency = document.getElementById('stat-issn-consistency');
    const statISSNSub = document.getElementById('stat-issn-sub');

    const metaTitle = document.getElementById('meta-title');
    const metaRegion = document.getElementById('meta-region');
    const metaYear = document.getElementById('meta-year');
    const metaCatalog = document.getElementById('meta-catalog');
    const metaIssn = document.getElementById('meta-issn');
    const metaPages = document.getElementById('meta-pages');

    const defectSearch = document.getElementById('defect-search');

    const btnToggleAll = document.getElementById('btn-toggle-all');
    const toggleAllText = document.getElementById('toggle-all-text');
    const btnCopyAll = document.getElementById('btn-copy-all');
    const sectionsWrapper = document.getElementById('sections-wrapper');

    const btnDownloadPdf = document.getElementById('btn-download-pdf');
    const btnDownloadExcel = document.getElementById('btn-download-excel');
    const btnResetAudit = document.getElementById('btn-reset-audit');
    const toast = document.getElementById('toast');

    // ── STATE ──
    let selectedPdfFiles = [];
    let selectedPdfFile = null;
    let currentAnalysisData = null;
    let currentBatchData = null;
    let isAllCollapsed = false;
    let currentLanUrl = 'http://10.72.10.249:8000';

    // ── TOAST NOTIFICATION ──
    let toastTimeout = null;
    function showToast(message, type = 'info', duration = 3000) {
        if (!toast) return;
        clearTimeout(toastTimeout);
        toast.textContent = message;
        toast.className = `toast-notification toast-${type}`;
        toast.style.display = 'block';

        toastTimeout = setTimeout(() => {
            toast.style.display = 'none';
        }, duration);
    }

    // ── 1. SYSTEM INFO & LAN IP & DATASET INFO ──
    fetch('/api/system-info')
        .then(r => r.json())
        .then(data => {
            if (data.lan_url) {
                currentLanUrl = data.lan_url;
                if (lanUrlCode) lanUrlCode.textContent = data.lan_url;
            }
            if (data.dataset_info) {
                const dsPill = document.getElementById('dataset-pill');
                const dsText = document.getElementById('dataset-ver-text');
                const info = data.dataset_info;
                if (dsText) {
                    dsText.textContent = `${info.version || 'v2024.1'} (${info.total_districts ? info.total_districts.toLocaleString('id-ID') : '7.288'} Kec)`;
                }
                if (dsPill) {
                    dsPill.title = `Basis Data: ${info.source || 'Kemendagri & BPS RI 2024'}\nVersi: ${info.version || 'v2024.1'}\nPeriode: ${info.release_date || '2024 / Edisi 2026'}\nCakupan: ${info.total_provinces || 38} Provinsi, ${info.total_regencies || 514} Kab/Kota, ${info.total_districts || 7288} Kecamatan`;
                }
            }
        })
        .catch(err => console.warn('Gagal membaca info jaringan:', err));

    if (lanPill) {
        lanPill.addEventListener('click', () => {
            const url = lanUrlCode ? lanUrlCode.textContent.trim() : window.location.host;
            const fullUrl = url.startsWith('http') ? url : `http://${url}`;
            navigator.clipboard.writeText(fullUrl).then(() => {
                showToast(`✓ Tautan LAN tersalin: ${fullUrl}`, 'success');
            }).catch(() => {
                showToast(`Salin manual: ${fullUrl}`, 'info');
            });
        });
    }

    // ── 2. STANDARDS GUIDE MODAL ──
    if (btnOpenGuide && guideModal) {
        btnOpenGuide.addEventListener('click', () => {
            guideModal.style.display = 'flex';
        });
    }

    if (btnCloseGuide && guideModal) {
        btnCloseGuide.addEventListener('click', () => {
            guideModal.style.display = 'none';
        });
    }

    if (guideModal) {
        guideModal.addEventListener('click', (e) => {
            if (e.target === guideModal) {
                guideModal.style.display = 'none';
            }
        });

        document.addEventListener('keydown', (e) => {
            if (e.key === 'Escape' && guideModal.style.display === 'flex') {
                guideModal.style.display = 'none';
            }
        });
    }

    // ── 3. ADVANCED SETTINGS ACCORDION ──
    if (btnToggleSettings && settingsContent) {
        btnToggleSettings.addEventListener('click', () => {
            const isHidden = settingsContent.style.display === 'none' || !settingsContent.style.display;
            settingsContent.style.display = isHidden ? 'block' : 'none';
            if (settingsArrow) {
                settingsArrow.textContent = isHidden ? '▲' : '▼';
            }
        });
    }

    // ── 4. FILE SELECTION & DROPZONE ──
    if (dropzone) {
        dropzone.addEventListener('click', (e) => {
            // Hindari double click jika target adalah label tombol
            if (e.target !== btnTriggerFile && !btnTriggerFile.contains(e.target)) {
                if (pdfInput) pdfInput.click();
            }
        });

        dropzone.addEventListener('dragover', (e) => {
            e.preventDefault();
            dropzone.classList.add('dragover');
        });

        dropzone.addEventListener('dragleave', () => {
            dropzone.classList.remove('dragover');
        });

        dropzone.addEventListener('drop', (e) => {
            e.preventDefault();
            dropzone.classList.remove('dragover');
            if (e.dataTransfer && e.dataTransfer.files && e.dataTransfer.files.length > 0) {
                handlePdfsSelected(e.dataTransfer.files);
            }
        });
    }

    if (pdfInput) {
        pdfInput.addEventListener('change', (e) => {
            if (e.target.files && e.target.files.length > 0) {
                handlePdfsSelected(e.target.files, false);
            }
        });
    }

    if (btnAddMorePdf && pdfAddInput) {
        btnAddMorePdf.addEventListener('click', (e) => {
            e.preventDefault();
            e.stopPropagation();
            pdfAddInput.click();
        });
        pdfAddInput.addEventListener('change', (e) => {
            if (e.target.files && e.target.files.length > 0) {
                handlePdfsSelected(e.target.files, true);
                e.target.value = '';
            }
        });
    }

    const isArchiveFile = fn => /\.(zip|rar|7z)$/i.test(fn || '');

    function handlePdfsSelected(fileList, isAppend = false) {
        if (!fileList || fileList.length === 0) return;
        const validFiles = Array.from(fileList).filter(f => f.name && (f.name.toLowerCase().endsWith('.pdf') || isArchiveFile(f.name)));
        if (validFiles.length === 0) {
            showToast('Format berkas harus PDF publikasi BPS (.pdf) atau arsip (.zip, .rar, .7z)!', 'warning', 4000);
            return;
        }

        if (isAppend && selectedPdfFiles && selectedPdfFiles.length > 0) {
            let addedCount = 0;
            validFiles.forEach(newF => {
                const exists = selectedPdfFiles.some(cur => cur.name === newF.name && cur.size === newF.size);
                if (!exists) {
                    selectedPdfFiles.push(newF);
                    addedCount++;
                }
            });
            if (addedCount === 0) {
                showToast('Berkas PDF tersebut sudah ada di antrean.', 'info', 2500);
                return;
            }
            showToast(`✓ Ditambahkan ${addedCount} berkas baru ke antrean!`, 'success', 3000);
        } else {
            selectedPdfFiles = validFiles;
            const hasArchive = validFiles.some(f => isArchiveFile(f.name));
            if (hasArchive) {
                showToast(`✓ Berkas arsip dipilih. Sistem akan mengekstrak seluruh PDF di dalamnya!`, 'success', 3500);
            } else {
                showToast(`✓ ${validFiles.length} berkas PDF dipilih. Klik "Mulai Audit" sekarang!`, 'success', 3500);
            }
        }

        selectedPdfFile = selectedPdfFiles[0] || null;
        renderChosenFilesUI();
    }

    function renderChosenFilesUI() {
        if (!selectedPdfFiles || selectedPdfFiles.length === 0) {
            if (fileChosen) fileChosen.style.display = 'none';
            if (btnAnalyze) {
                btnAnalyze.disabled = true;
                btnAnalyze.innerHTML = `<span>🔍 Mulai Audit Kepatuhan & Ekstraksi Kesalahan</span>`;
            }
            if (chosenFilesList) {
                chosenFilesList.innerHTML = '';
                chosenFilesList.style.display = 'none';
            }
            return;
        }

        const count = selectedPdfFiles.length;
        const totalBytes = selectedPdfFiles.reduce((acc, f) => acc + f.size, 0);
        const totalMb = (totalBytes / (1024 * 1024)).toFixed(2);

        const hasArchive = selectedPdfFiles.some(f => isArchiveFile(f.name));

        if (count === 1) {
            const single = selectedPdfFiles[0];
            const isSingleArchive = isArchiveFile(single.name);
            const extName = (single.name.split('.').pop() || 'Arsip').toUpperCase();
            if (fileChosenMainIcon) fileChosenMainIcon.textContent = isSingleArchive ? '📦' : '📄';
            if (chosenFileName) chosenFileName.textContent = single.name;
            if (chosenFileSize) chosenFileSize.textContent = isSingleArchive 
                ? `${totalMb} MB • Arsip ${extName} (Otomatis Ekstrak Seluruh PDF Kecamatan)` 
                : `${totalMb} MB • Berkas Tunggal Siap Diperiksa`;
            if (btnAnalyze) {
                btnAnalyze.innerHTML = isSingleArchive 
                    ? `<span>⚡ Mulai Audit Kolektif (Ekstrak & Periksa Arsip ${extName})</span>`
                    : `<span>🔍 Mulai Audit Kepatuhan & Ekstraksi Kesalahan</span>`;
                btnAnalyze.disabled = false;
            }
            if (btnInstantAnalyze) {
                btnInstantAnalyze.innerHTML = isSingleArchive 
                    ? `<span>⚡ Mulai Audit Arsip ${extName}</span>`
                    : `<span>🚀 Mulai Audit Sekarang</span>`;
            }
            if (chosenFilesList) {
                chosenFilesList.style.display = 'none';
                chosenFilesList.innerHTML = '';
            }
        } else {
            if (fileChosenMainIcon) fileChosenMainIcon.textContent = hasArchive ? '📦' : '📚';
            if (chosenFileName) chosenFileName.textContent = `${count} Berkas Terpilih (Kolektif)`;
            if (chosenFileSize) chosenFileSize.textContent = `Total ${totalMb} MB • Mode Audit Kolektif Multi-Kecamatan`;
            if (btnAnalyze) {
                btnAnalyze.innerHTML = `<span>⚡ Mulai Audit Kolektif (${count} Berkas PDF / Arsip)</span>`;
                btnAnalyze.disabled = false;
            }
            if (btnInstantAnalyze) {
                btnInstantAnalyze.innerHTML = `<span>⚡ Mulai Audit Kolektif (${count} Berkas)</span>`;
            }

            if (chosenFilesList) {
                chosenFilesList.innerHTML = '';
                chosenFilesList.style.display = 'flex';

                selectedPdfFiles.forEach((f, idx) => {
                    const chip = document.createElement('div');
                    chip.className = 'chosen-file-chip';
                    const fMb = (f.size / (1024 * 1024)).toFixed(2);
                    chip.innerHTML = `
                        <div class="chosen-chip-info" title="${escapeHtml(f.name)}">
                            <span>📄</span>
                            <span class="chosen-chip-name">${idx + 1}. ${escapeHtml(f.name)}</span>
                            <span class="chosen-chip-size">${fMb} MB</span>
                        </div>
                        <button type="button" class="btn-chip-del" title="Hapus berkas ini dari antrean">✕</button>
                    `;
                    const delBtn = chip.querySelector('.btn-chip-del');
                    delBtn.addEventListener('click', (e) => {
                        e.stopPropagation();
                        selectedPdfFiles.splice(idx, 1);
                        selectedPdfFile = selectedPdfFiles[0] || null;
                        renderChosenFilesUI();
                        showToast(`Berkas "${f.name}" dihapus dari antrean.`, 'info', 2000);
                    });
                    chosenFilesList.appendChild(chip);
                });
            }
        }

        if (fileChosen) {
            fileChosen.style.display = 'flex';
            fileChosen.scrollIntoView({ behavior: 'smooth', block: 'nearest' });
        }
    }

    if (btnInstantAnalyze) {
        btnInstantAnalyze.addEventListener('click', (e) => {
            e.preventDefault();
            e.stopPropagation();
            if (btnAnalyze && !btnAnalyze.disabled) {
                btnAnalyze.click();
            }
        });
    }

    if (btnRemoveFile) {
        btnRemoveFile.addEventListener('click', (e) => {
            e.stopPropagation();
            selectedPdfFiles = [];
            selectedPdfFile = null;
            if (pdfInput) pdfInput.value = '';
            if (pdfAddInput) pdfAddInput.value = '';
            if (fileChosen) fileChosen.style.display = 'none';
            if (chosenFilesList) {
                chosenFilesList.innerHTML = '';
                chosenFilesList.style.display = 'none';
            }
            if (btnAnalyze) {
                btnAnalyze.disabled = true;
                btnAnalyze.innerHTML = `<span>🔍 Mulai Audit Kepatuhan & Ekstraksi Kesalahan</span>`;
            }
            showToast('Seluruh pilihan berkas PDF dibersihkan.', 'info', 1500);
        });
    }

    // ── 5. PROGRESS ANIMATION ──
    let progressInterval = null;
    function startProgress(title, desc, isBatch = false, totalCount = 0) {
        if (resultsContainer) resultsContainer.style.display = 'none';
        const batchResultsContainer = document.getElementById('batch-results-container');
        if (batchResultsContainer) batchResultsContainer.style.display = 'none';

        const progressTitle = document.getElementById('progress-title');
        const progressDesc = document.getElementById('progress-desc');
        if (progressTitle && title) progressTitle.textContent = title;
        if (progressDesc && desc) progressDesc.textContent = desc;

        const batchBox = document.getElementById('batch-progress-box');
        const pctBadge = document.getElementById('progress-pct-badge');
        const trackFill = document.getElementById('progress-track-fill');
        const statusText = document.getElementById('progress-status-text');
        const subDetail = document.getElementById('progress-sub-detail');

        if (batchBox) {
            batchBox.style.display = 'block';
            if (isBatch) {
                if (pctBadge) pctBadge.textContent = '0%';
                if (trackFill) trackFill.style.width = '0%';
                if (statusText) statusText.innerHTML = `<i class="fas fa-layer-group"></i> Mengunggah & Mempersiapkan ${totalCount} Berkas...`;
                if (subDetail) subDetail.textContent = 'Menyiapkan antrean audit paralel...';
            } else {
                if (pctBadge) pctBadge.textContent = '10%';
                if (trackFill) trackFill.style.width = '10%';
                if (statusText) statusText.innerHTML = `<i class="fas fa-file-pdf"></i> Membaca Struktur Berkas Publikasi...`;
                if (subDetail) subDetail.textContent = 'Ekstraksi metadata & teks anatomi...';
            }
        }

        if (progressCard) progressCard.style.display = 'block';
        if (btnAnalyze) btnAnalyze.disabled = true;

        progressCard.scrollIntoView({ behavior: 'smooth', block: 'center' });

        const steps = [
            document.getElementById('step-1'),
            document.getElementById('step-2'),
            document.getElementById('step-3'),
            document.getElementById('step-4')
        ];

        steps.forEach(s => { if (s) s.className = 'step-pill'; });
        if (steps[0]) steps[0].classList.add('active');

        let stepIndex = 0;
        clearInterval(progressInterval);
        progressInterval = setInterval(() => {
            if (stepIndex < 3) {
                if (steps[stepIndex]) steps[stepIndex].classList.replace('active', 'done');
                stepIndex++;
                if (steps[stepIndex]) steps[stepIndex].classList.add('active');

                if (!isBatch && trackFill && pctBadge) {
                    const singlePct = [10, 35, 70, 92][stepIndex] || 92;
                    pctBadge.textContent = `${singlePct}%`;
                    trackFill.style.width = `${singlePct}%`;
                    if (statusText) {
                        const stepTitles = [
                            '1. Ekstraksi PDF & Metadata',
                            '2. Pindai Visual & Tabel Statistik',
                            '3. Validasi Anatomi 11 Seksi Resmi',
                            '4. Kompilasi Lembar Evaluasi BPS'
                        ];
                        statusText.innerHTML = `<i class="fas fa-spinner fa-spin"></i> ${stepTitles[stepIndex]}...`;
                    }
                }
            }
        }, 1300);
    }

    function stopProgress() {
        clearInterval(progressInterval);
        const steps = [
            document.getElementById('step-1'),
            document.getElementById('step-2'),
            document.getElementById('step-3'),
            document.getElementById('step-4')
        ];
        steps.forEach(s => { if (s) s.className = 'step-pill done'; });
        const batchBox = document.getElementById('batch-progress-box');
        const trackFill = document.getElementById('progress-track-fill');
        const pctBadge = document.getElementById('progress-pct-badge');
        if (trackFill) trackFill.style.width = '100%';
        if (pctBadge) pctBadge.textContent = '100%';
        setTimeout(() => {
            if (batchBox) batchBox.style.display = 'none';
            if (progressCard) progressCard.style.display = 'none';
            if (btnAnalyze) btnAnalyze.disabled = false;
        }, 350);
    }

    // ── 6. SUBMIT ANALYSIS (SINGLE & MULTI BATCH) ──
    if (btnAnalyze) {
        btnAnalyze.addEventListener('click', () => {
            if (!selectedPdfFiles || selectedPdfFiles.length === 0) {
                showToast('Silakan pilih berkas PDF publikasi terlebih dahulu!', 'warning');
                return;
            }

            const isArchiveUpload = selectedPdfFiles.some(f => isArchiveFile(f.name));
            if (selectedPdfFiles.length > 1 || isArchiveUpload) {
                // Batch Upload Mode
                const totalBytes = selectedPdfFiles.reduce((sum, f) => sum + f.size, 0);
                const totalMB = (totalBytes / (1024 * 1024)).toFixed(1);

                if (window.location.hostname.includes('vercel.app') && totalBytes > 4.5 * 1024 * 1024) {
                    alert(`Batas Vercel Serverless Terlampaui:\n\nTotal ukuran ${selectedPdfFiles.length} berkas yang Anda pilih adalah ${totalMB} MB.\nVercel Serverless memiliki batas maksimal payload 4.5 MB per permintaan.\n\nUntuk melakukan Audit Kolektif berkas publikasi BPS secara utuh dan tanpa batasan ukuran, silakan gunakan tautan Cloudflare Tunnel atau server lokal.`);
                    showToast(`Batas Vercel (4.5 MB) terlampaui (${totalMB} MB). Gunakan Cloudflare Tunnel / Server Lokal.`, 'warning', 7000);
                    return;
                }

                const formData = new FormData();
                selectedPdfFiles.forEach(file => {
                    formData.append('pdf_files', file);
                });
                appendBpsEngineParams(formData);

                const progressTitle = isArchiveUpload 
                    ? `Sedang Mengekstrak Arsip & Audit Kolektif Publikasi...`
                    : `Sedang Melakukan Audit Kolektif ${selectedPdfFiles.length} Berkas PDF...`;
                startProgress(
                    progressTitle,
                    'Sistem mengekstrak dan memindai seluruh berkas secara terpadu, mendeteksi ketidaksesuaian wilayah/kasus ganti kover, menyusun 1 Master File Excel Terpadu (.xlsx), dan mengemas seluruh Laporan PDF resmi (.zip).',
                    true,
                    selectedPdfFiles.length
                );

                fetch('/api/analyze-batch-upload', {
                    method: 'POST',
                    body: formData
                })
                .then(async res => {
                    if (!res.ok) {
                        let errMsg = `Gagal memproses audit kolektif (${res.status} ${res.statusText})`;
                        if (res.status === 413) {
                            errMsg = `Batas Payload Serverless Terlampaui (HTTP 413 Request Entity Too Large): Total berkas (${totalMB} MB) melebihi batas 4.5 MB Vercel Serverless. Silakan gunakan Cloudflare Tunnel atau server lokal untuk audit kolektif.`;
                        } else if (res.status === 504) {
                            errMsg = 'Batas Waktu Eksekusi Terlampaui (HTTP 504 Gateway Timeout): Analisis dokumen melebihi batas waktu Vercel Serverless. Silakan gunakan Cloudflare Tunnel atau server lokal.';
                        } else if (res.status === 524) {
                            errMsg = `Batas Waktu Jaringan Internet Terlampaui (Cloudflare HTTP 524 Timeout):\n\nUnggahan berkas berukuran besar terhambat kecepatan internet publik sehingga melewati batas waktu Cloudflare (100 detik).\n\n💡 Rekomendasi Solusi:\nBuka sistem melalui Jaringan Lokal Kantor (LAN/Wi-Fi BPS) di:\n👉 ${currentLanUrl}\n(Proses instan hanya ~4 detik tanpa batasan kuota/waktu).`;
                        } else if (res.status === 530) {
                            errMsg = `Tautan Tunnel Cloudflare Ini Sudah Kedaluwarsa / Terputus (HTTP 530):\n\nSesi tunnel "${window.location.hostname}" ini sudah terputus karena server sempat dimulai ulang.\n\n💡 Solusi Cepat:\n1. Buka tautan Cloudflare Tunnel aktif yang terbaru yang diberikan asisten, ATAU\n2. Jika Anda berada di komputer server / LAN, buka langsung melalui:\n👉 http://localhost:8000\n(Bebas batas waktu dan koneksi langsung tanpa lewat Cloudflare).`;
                        } else {
                            try {
                                const text = await res.text();
                                const errData = JSON.parse(text);
                                errMsg = errData.detail || errData.message || errMsg;
                            } catch (e) {
                                // Not JSON
                            }
                        }
                        throw new Error(errMsg);
                    }
                    return res.json();
                })
                .then(async initialRes => {
                    if (initialRes.status === 'processing' && initialRes.task_id) {
                        const taskId = initialRes.task_id;
                        const totalFiles = initialRes.total || selectedPdfFiles.length;
                        
                        let isBatchPollingActive = true;
                        let pollTimeoutId = null;

                        const pollStatus = async () => {
                            if (!isBatchPollingActive) return;
                            try {
                                const pollRes = await fetch(`/api/batch-status/${taskId}`);
                                if (!isBatchPollingActive) return;
                                if (!pollRes.ok) {
                                    pollTimeoutId = setTimeout(pollStatus, 1500);
                                    return;
                                }
                                const pollData = await pollRes.json();
                                if (!isBatchPollingActive) return;
                                
                                if (pollData.status === 'processing') {
                                    const pCount = pollData.processed || 0;
                                    const cDist = pollData.current_district || '';
                                    const total = pollData.total || totalFiles || 1;
                                    const pct = Math.min(100, Math.round((pCount / total) * 100));

                                    const progressTitleEl = document.getElementById('progress-title');
                                    const progressDescEl = document.getElementById('progress-desc');
                                    if (progressTitleEl) {
                                        progressTitleEl.textContent = `Sedang Memproses Audit Kolektif (${pCount}/${total})...`;
                                    }
                                    if (progressDescEl) {
                                        progressDescEl.textContent = cDist ? `Memeriksa kepatuhan & visual: ${cDist}` : 'Memindai berkas publikasi paralel...';
                                    }

                                    const batchBox = document.getElementById('batch-progress-box');
                                    const pctBadge = document.getElementById('progress-pct-badge');
                                    const trackFill = document.getElementById('progress-track-fill');
                                    const statusText = document.getElementById('progress-status-text');
                                    const subDetail = document.getElementById('progress-sub-detail');

                                    if (batchBox) batchBox.style.display = 'block';
                                    if (pctBadge) pctBadge.textContent = `${pct}%`;
                                    if (trackFill) trackFill.style.width = `${pct}%`;
                                    if (statusText) statusText.innerHTML = `<i class="fas fa-microchip"></i> Memproses berkas ${pCount} dari ${total}...`;
                                    if (subDetail) subDetail.textContent = cDist ? `Dokumen aktif: ${cDist}` : 'Memindai berkas publikasi paralel...';

                                    pollTimeoutId = setTimeout(pollStatus, 1200);
                                } else if (pollData.status === 'completed') {
                                    isBatchPollingActive = false;
                                    if (pollTimeoutId) clearTimeout(pollTimeoutId);
                                    stopProgress();
                                    const batchData = pollData.data;
                                    currentBatchData = batchData;
                                    renderBatchResults(batchData, true);
                                    showToast(`Audit kolektif selesai! ${batchData.total_districts} kecamatan berhasil dievaluasi.`, 'success', 4000);
                                } else if (pollData.status === 'error') {
                                    isBatchPollingActive = false;
                                    if (pollTimeoutId) clearTimeout(pollTimeoutId);
                                    stopProgress();
                                    alert(`Audit Kolektif Gagal:\n\n${pollData.error || 'Terjadi kesalahan pemrosesan'}`);
                                    showToast('Gagal memproses berkas', 'error', 5000);
                                }
                            } catch (pollErr) {
                                console.warn('Polling error:', pollErr);
                                if (isBatchPollingActive) {
                                    pollTimeoutId = setTimeout(pollStatus, 2000);
                                }
                            }
                        };
                        pollTimeoutId = setTimeout(pollStatus, 800);
                        return;
                    }

                    // Fallback jika respons langsung dikembalikan secara synchronous
                    stopProgress();
                    currentBatchData = initialRes;
                    renderBatchResults(initialRes);
                    showToast(`Audit kolektif selesai! ${initialRes.total_districts} kecamatan berhasil dievaluasi.`, 'success', 4000);
                })

                .catch(err => {
                    stopProgress();
                    console.error(err);
                    let displayMsg = err.message || 'Terjadi kesalahan komunikasi jaringan.';
                    if (displayMsg.toLowerCase().includes('failed to fetch')) {
                        displayMsg = `Koneksi ke Server Terputus (Failed to fetch).\n\nServer lokal Python / Uvicorn tidak merespons di ${window.location.host}.\n\nLangkah Penanganan Cepat:\n1. Pastikan server lokal aktif (jalankan run_web.bat jika jendela konsol tertutup).\n2. Cek apakah komputer baru saja keluar dari mode tidur (sleep/standby).\n3. Muat ulang halaman (F5) lalu ulangi proses audit kolektif.`;
                    }
                    alert(`Audit Kolektif Gagal:\n\n${displayMsg}`);
                    showToast(`Koneksi terputus: ${err.message}`, 'warning', 6000);
                });

            } else {
                // Single File Mode
                const singleBytes = selectedPdfFile.size;
                const singleMB = (singleBytes / (1024 * 1024)).toFixed(1);

                if (window.location.hostname.includes('vercel.app') && singleBytes > 4.5 * 1024 * 1024) {
                    alert(`Batas Vercel Serverless Terlampaui:\n\nBerkas "${selectedPdfFile.name}" berukuran ${singleMB} MB, melebihi batas maksimal Vercel Serverless (4.5 MB).\n\nSilakan gunakan tautan Cloudflare Tunnel atau server lokal untuk memproses berkas publikasi besar ini.`);
                    showToast(`Berkas terlalu besar (${singleMB} MB) untuk Vercel. Gunakan Cloudflare Tunnel / Server Lokal.`, 'warning', 7000);
                    return;
                }

                const formData = new FormData();
                formData.append('pdf_file', selectedPdfFile);

                if (excelInput && excelInput.files && excelInput.files[0]) {
                    formData.append('excel_file', excelInput.files[0]);
                }
                appendBpsEngineParams(formData);

                startProgress(
                    'Sedang Menganalisis Dokumen Publikasi...',
                    'Sistem sedang memindai struktur teks, tipografi dwibahasa, visual gambar dummy template, tabel kosong, perataan angka, dan menyusun lembar evaluasi resmi.'
                );

                fetch('/api/analyze-upload', {
                    method: 'POST',
                    body: formData
                })
                .then(async res => {
                    if (!res.ok) {
                        let errMsg = `Gagal memproses berkas (${res.status} ${res.statusText})`;
                        if (res.status === 413) {
                            errMsg = `Batas Payload Serverless Terlampaui (HTTP 413 Request Entity Too Large): Berkas "${selectedPdfFile.name}" (${singleMB} MB) melebihi batas 4.5 MB Vercel Serverless. Silakan gunakan Cloudflare Tunnel atau server lokal.`;
                        } else if (res.status === 504) {
                            errMsg = 'Batas Waktu Eksekusi Terlampaui (HTTP 504 Gateway Timeout): Analisis dokumen melebihi batas waktu Vercel Serverless. Silakan gunakan Cloudflare Tunnel atau server lokal.';
                        } else if (res.status === 524) {
                            errMsg = `Batas Waktu Jaringan Internet Terlampaui (Cloudflare HTTP 524 Timeout):\n\nUnggahan berkas "${selectedPdfFile.name}" (${singleMB} MB) terhambat kecepatan internet publik sehingga melewati batas waktu Cloudflare (100 detik).\n\n💡 Rekomendasi Solusi:\nBuka sistem melalui Jaringan Lokal Kantor (LAN/Wi-Fi BPS) di:\n👉 ${currentLanUrl}\n(Proses instan hanya ~4 detik tanpa batasan kuota/waktu).`;
                        } else if (res.status === 530) {
                            errMsg = `Tautan Tunnel Cloudflare Ini Sudah Kedaluwarsa / Terputus (HTTP 530):\n\nSesi tunnel "${window.location.hostname}" ini sudah terputus karena server sempat dimulai ulang.\n\n💡 Solusi Cepat:\n1. Buka tautan Cloudflare Tunnel aktif yang terbaru yang diberikan asisten, ATAU\n2. Jika Anda berada di komputer server / LAN, buka langsung melalui:\n👉 http://localhost:8000\n(Bebas batas waktu dan koneksi langsung tanpa lewat Cloudflare).`;
                        } else {
                            try {
                                const text = await res.text();
                                const errData = JSON.parse(text);
                                errMsg = errData.detail || errData.message || errMsg;
                            } catch (e) {
                                // Not JSON
                            }
                        }
                        throw new Error(errMsg);
                    }
                    return res.json();
                })
                .then(data => {
                    stopProgress();
                    currentAnalysisData = data;
                    renderResults(data);
                    showToast('Audit selesai! Hasil evaluasi siap ditelaah.', 'success', 4000);
                })
                .catch(err => {
                    stopProgress();
                    console.error(err);
                    let displayMsg = err.message || 'Terjadi kesalahan komunikasi jaringan.';
                    if (displayMsg.toLowerCase().includes('failed to fetch')) {
                        displayMsg = `Koneksi ke Server Terputus (Failed to fetch).\n\nServer lokal Python / Uvicorn tidak merespons di ${window.location.host}.\n\nLangkah Penanganan Cepat:\n1. Pastikan server lokal aktif (jalankan run_web.bat jika jendela konsol tertutup).\n2. Cek apakah komputer baru saja keluar dari mode tidur (sleep/standby).\n3. Muat ulang halaman (F5) lalu ulangi proses audit.`;
                    }
                    alert(`Pemeriksaan Gagal:\n\n${displayMsg}`);
                    showToast(`Koneksi terputus: ${err.message}`, 'warning', 6000);
                });
            }
        });
    }



    // ── 6C. RENDER BATCH RESULTS ──
    function renderBatchResults(batchData) {
        const batchContainer = document.getElementById('batch-results-container');
        if (!batchContainer) return;
        batchContainer.style.display = 'block';

        const statDistricts = document.getElementById('batch-stat-total-districts');
        const statDefects = document.getElementById('batch-stat-total-defects');
        const statClean = document.getElementById('batch-stat-clean-districts');
        const statMismatch = document.getElementById('batch-stat-mismatch-districts');
        const countBadge = document.getElementById('batch-table-count');

        if (statDistricts) statDistricts.textContent = batchData.total_districts || 0;
        if (statDefects) statDefects.textContent = batchData.total_defects || 0;
        if (statClean) statClean.textContent = batchData.clean_districts || 0;
        if (statMismatch) {
            statMismatch.textContent = batchData.mismatch_districts || 0;
            statMismatch.style.color = (batchData.mismatch_districts > 0) ? '#dc2626' : '#16a34a';
        }
        if (countBadge) countBadge.textContent = `${batchData.total_districts || 0} Kecamatan`;

        const btnExcel = document.getElementById('btn-batch-download-excel');
        const btnZip = document.getElementById('btn-batch-download-zip');
        const masterExcelFn = batchData.master_excel_filename || (batchData.master_excel_download_url ? batchData.master_excel_download_url.split('/').pop() : 'Evaluasi_Publikasi_KcDA_MASTER.xlsx');
        const batchZipFn = batchData.zip_filename || (batchData.zip_download_url ? batchData.zip_download_url.split('/').pop() : 'Laporan_Evaluasi_PDF_Kolektif.zip');
        if (btnExcel && batchData.master_excel_download_url) {
            btnExcel.href = batchData.master_excel_download_url;
            btnExcel.setAttribute('download', masterExcelFn);
        }
        if (btnZip && batchData.zip_download_url) {
            btnZip.href = batchData.zip_download_url;
            btnZip.setAttribute('download', batchZipFn);
        }

        const tbody = document.getElementById('batch-table-body');
        if (!tbody) return;
        tbody.innerHTML = '';

        const districts = batchData.districts || [];
        districts.forEach((dist, idx) => {
            const tr = document.createElement('tr');
            const meta = dist.metadata || dist.meta || {};
            const isClean = dist.total_defects === 0;
            const isMismatch = dist.is_mismatch || (meta.district_mismatch_info && meta.district_mismatch_info.is_mismatch);
            const mismatchInfo = dist.mismatch_details || meta.district_mismatch_info || {};
            const rawTpl = dist.raw_template_info || meta.raw_template_info || {};

            let statusPill = '';
            let cloneCell = '';
            if (rawTpl.is_pure_template) {
                statusPill = `<span class="badge-pill-status status-fatal">DITOLAK TOTAL</span>`;
                cloneCell = `<span class="badge-mismatch">🛑 100% Template Mentah (${rawTpl.markers_count || 0} Residu)</span>`;
            } else if (rawTpl.is_raw_template) {
                statusPill = `<span class="badge-pill-status status-fatal">DRAF BELUM TUNTAS</span>`;
                cloneCell = `<span class="badge-mismatch">⚠️ Draf Residu Template (${rawTpl.markers_count || 0} Residu)</span>`;
            } else if (isMismatch) {
                statusPill = `<span class="badge-pill-status status-fatal">REVISI TOTAL</span>`;
                const domInner = mismatchInfo.dominant_inner_district || 'Beda Wilayah';
                cloneCell = `<span class="badge-mismatch">🚨 Beda Wilayah (${domInner})</span>`;
            } else if (isClean) {
                statusPill = `<span class="badge-pill-status status-clean">SESUAI STANDAR</span>`;
                cloneCell = `<span class="badge-normal">✓ Sesuai (Kover & Isi Sinkron)</span>`;
            } else {
                statusPill = `<span class="badge-pill-status status-revision">PERLU REVISI</span>`;
                cloneCell = `<span class="badge-normal">✓ Sesuai (Kover & Isi Sinkron)</span>`;
            }

            tr.innerHTML = `
                <td class="batch-cell-num">${idx + 1}</td>
                <td>
                    <strong class="dist-name">Kecamatan ${escapeHtml(dist.district_name)}</strong>
                    <div class="dist-meta">Publikasi: ${escapeHtml(meta.year || '2026')} • ${escapeHtml(meta.total_pages || '-')} Halaman</div>
                </td>
                <td>
                    <code class="dist-catalog">${escapeHtml(meta.catalog || '-')}</code>
                    <div class="dist-issn">ISSN: ${escapeHtml(meta.issn || '-')}</div>
                </td>
                <td style="text-align: center;">
                    <span class="badge-count ${isClean ? 'clean' : 'red'}">${dist.total_defects} Catatan</span>
                </td>
                <td style="text-align: center;">${statusPill}</td>
                <td>${cloneCell}</td>
                <td style="text-align: center; white-space: nowrap;">
                    <button type="button" class="btn-table-detail" data-idx="${idx}" style="margin-right: 6px;">
                        <span>👁️ Rincian 11 Bagian</span>
                    </button>
                    <button type="button" class="btn-table-view-pdf" data-idx="${idx}" title="Buka dan periksa naskah PDF asli Kecamatan ${escapeHtml(dist.district_name || dist.region)}" style="background: rgba(14, 165, 233, 0.12); color: #0284c7; border: 1px solid rgba(14, 165, 233, 0.35); padding: 6px 12px; border-radius: 6px; font-weight: 600; font-size: 0.85rem; cursor: pointer; transition: all 0.2s ease;">
                        <span>📄 Lihat PDF</span>
                    </button>
                </td>
            `;

            const btnDetail = tr.querySelector('.btn-table-detail');
            if (btnDetail) {
                btnDetail.addEventListener('click', () => {
                    currentAnalysisData = dist;
                    renderResults(dist, true);
                    showToast(`Membuka rincian evaluasi Kecamatan ${dist.district_name}`, 'info', 2000);
                });
            }

            const btnViewPdfRow = tr.querySelector('.btn-table-view-pdf');
            if (btnViewPdfRow) {
                btnViewPdfRow.addEventListener('click', () => {
                    currentAnalysisData = dist;
                    openPdfViewer(dist, 1, 'Kover Depan', `Naskah Publikasi Kecamatan ${dist.district_name || dist.region}`, 1);
                });
            }

            tbody.appendChild(tr);
        });

        if (shouldScroll) {
            batchContainer.scrollIntoView({ behavior: 'smooth', block: 'start' });
        }
    }


    // ── 7. RENDER RESULTS ──
    function renderResults(data, shouldScroll = false) {
        if (!resultsContainer) return;
        currentAnalysisData = data;
        syncSplitPdfDocument(data);
        resultsContainer.style.display = 'block';

        const meta = data.metadata || {};
        const defects = data.defects || {};
        const totalDefects = data.total_defects || 0;
        const totalSections = Object.keys(defects).length || 11;
        const cleanSections = data.clean_sections || 0;
        const defectSections = totalSections - cleanSections;

        // 1. Metadata Banner
        if (metaTitle) metaTitle.textContent = meta.title || 'Publikasi Kecamatan Dalam Angka';
        if (metaRegion) metaRegion.textContent = `📍 Wilayah: ${meta.region || '-'}`;
        if (metaYear) metaYear.textContent = `📅 Tahun: ${meta.year || '2026'}`;
        if (metaCatalog) metaCatalog.textContent = `🏷️ Katalog: ${meta.catalog || '-'}`;
        if (metaIssn) metaIssn.textContent = `🔢 ISSN: ${meta.issn || '-'}`;
        if (metaPages) {
            metaPages.innerHTML = `📄 Fisik: ${meta.total_pages || '-'} Hlm <span style="margin-left: 6px; padding: 2px 8px; border-radius: 4px; background: rgba(14, 165, 233, 0.15); color: #0284c7; font-size: 0.75rem; font-weight: 700; cursor: pointer;">🔍 Buka Naskah PDF</span>`;
            metaPages.style.cursor = 'pointer';
            metaPages.title = 'Klik untuk membuka naskah asli publikasi PDF ini di layar penuh';
            metaPages.onclick = () => {
                openPdfViewer(data, 1, 'Kover Depan', `Naskah Asli Kecamatan ${meta.region || data.district_name || ''}`, 1);
            };
        }

        // 2. Status Kelayakan Publikasi (Baku & Obyektif - Tanpa Persentase Arbitrer)
        const dMismatch = meta.district_mismatch_info || {};
        const fatalBanner = document.getElementById('fatal-mismatch-banner');
        const fatalDesc = document.getElementById('fatal-mismatch-desc');
        const fatalReasons = document.getElementById('fatal-mismatch-reasons');

        const rawTpl = meta.raw_template_info || {};
        const fatalTplBanner = document.getElementById('fatal-template-banner');
        const fatalTplTitle = document.getElementById('fatal-template-title');
        const fatalTplDesc = document.getElementById('fatal-template-desc');
        const fatalTplReasons = document.getElementById('fatal-template-reasons');

        const isCleanAll = totalDefects === 0;

        if (rawTpl.is_pure_template) {
            if (fatalTplBanner) fatalTplBanner.style.display = 'flex';
            if (fatalTplTitle) fatalTplTitle.textContent = 'DITOLAK TOTAL: 100% Master Template BPS Belum Dikerjakan!';
            if (fatalTplDesc) {
                fatalTplDesc.innerHTML = `Dokumen yang diunggah terdeteksi <strong>100% merupakan Template Master BPS Pusat (Template KCDA 2026)</strong> yang belum dikerjakan sama sekali / tidak diisi naskah dan data riil kecamatan. Dokumen <strong>DITOLAK SEPENUHNYA</strong> dan wajib dikerjakan dari awal!`;
            }
            if (fatalTplReasons) {
                fatalTplReasons.innerHTML = (rawTpl.markers || []).map(r => `<div>• ${escapeHtml(r)}</div>`).join('');
            }
            if (fatalBanner) fatalBanner.style.display = 'none';
            if (auditBadgeCard) auditBadgeCard.className = 'audit-badge-card status-fatal';
            if (auditBadgeIcon) auditBadgeIcon.textContent = '🛑';
            if (auditBadgeTitle) auditBadgeTitle.textContent = 'DITOLAK TOTAL (TEMPLATE MENTAH)';
            if (auditBadgeCount) auditBadgeCount.textContent = totalDefects;
            if (auditBadgeCaption) {
                auditBadgeCaption.innerHTML = `<span class="badge-text-danger">DITOLAK</span>: Hanya Unggah Template Master (${rawTpl.markers_count} Residu)`;
            }
        } else if (rawTpl.is_raw_template) {
            if (fatalTplBanner) fatalTplBanner.style.display = 'flex';
            if (fatalTplTitle) fatalTplTitle.textContent = 'PERINGATAN FATAL: Draf Setengah Jadi Memuat Residu Template Masif!';
            if (fatalTplDesc) {
                fatalTplDesc.innerHTML = `Dokumen ini terindikasi <strong>hanya mengubah kover namun isi naskah masih memuat residu template mentah masif</strong> (nama kecamatan YYYYY, tim penyusun belum diisi, ulasan Latin dummy, grafik kosong, dsb). Publikasi <strong>BELUM LAYAK TERBIT</strong>.`;
            }
            if (fatalTplReasons) {
                fatalTplReasons.innerHTML = (rawTpl.markers || []).map(r => `<div>• ${escapeHtml(r)}</div>`).join('');
            }
            if (fatalBanner) fatalBanner.style.display = dMismatch.is_mismatch ? 'flex' : 'none';
            if (auditBadgeCard) auditBadgeCard.className = 'audit-badge-card status-fatal';
            if (auditBadgeIcon) auditBadgeIcon.textContent = '⚠️';
            if (auditBadgeTitle) auditBadgeTitle.textContent = 'REVISI TOTAL (RESIDU TEMPLATE)';
            if (auditBadgeCount) auditBadgeCount.textContent = totalDefects;
            if (auditBadgeCaption) {
                auditBadgeCaption.innerHTML = `<span class="badge-text-warning">BELUM DIKERJAKAN TUNTAS</span>: ${rawTpl.markers_count} Residu Template Master`;
            }
        } else if (dMismatch.is_mismatch) {
            if (fatalTplBanner) fatalTplBanner.style.display = 'none';
            if (fatalBanner) fatalBanner.style.display = 'flex';
            const covD = dMismatch.cover_district || meta.region || 'Wilayah A';
            const inD = dMismatch.dominant_inner_district || dMismatch.catalog_district || 'Wilayah B';
            if (fatalDesc) {
                fatalDesc.innerHTML = `Dokumen ini terdeteksi menggunakan kover <strong>"${escapeHtml(covD)}"</strong>, namun batang tubuh, narasi ulasan, dan data di dalamnya merupakan milik <strong>"${escapeHtml(inD)}"</strong>. Terindikasi kuat ketidaksesuaian identitas wilayah (halaman kover tidak sesuai dengan isi). <strong>PUBLIKASI TIDAK LAYAK TERBIT</strong> sebelum diganti dengan naskah dan data wilayah yang benar.`;
            }
            if (fatalReasons) {
                fatalReasons.innerHTML = (dMismatch.reasons || []).map(r => `<div>• ${escapeHtml(r)}</div>`).join('');
            }
            if (auditBadgeCard) auditBadgeCard.className = 'audit-badge-card status-fatal';
            if (auditBadgeIcon) auditBadgeIcon.textContent = '🚨';
            if (auditBadgeTitle) auditBadgeTitle.textContent = 'REVISI TOTAL (FATAL)';
            if (auditBadgeCount) auditBadgeCount.textContent = totalDefects;
            if (auditBadgeCaption) {
                auditBadgeCaption.innerHTML = `<span class="badge-text-danger">SALAH WILAYAH</span>: Terindikasi Hanya Ubah Kover (${totalDefects} Temuan)`;
            }
        } else {
            if (fatalTplBanner) fatalTplBanner.style.display = 'none';
            if (fatalBanner) fatalBanner.style.display = 'none';
            if (auditBadgeCard) {
                auditBadgeCard.className = `audit-badge-card ${isCleanAll ? 'status-clean' : 'status-revision'}`;
            }
            if (auditBadgeIcon) {
                auditBadgeIcon.textContent = isCleanAll ? '🛡️' : '⚠️';
            }
            if (auditBadgeTitle) {
                auditBadgeTitle.textContent = isCleanAll ? 'SESUAI STANDAR (SIAP RILIS)' : 'PERLU REVISI';
            }
            if (auditBadgeCount) {
                auditBadgeCount.textContent = totalDefects;
            }
            if (auditBadgeCaption) {
                auditBadgeCaption.innerHTML = isCleanAll
                    ? `✓ Seluruh 11 Bagian Bebas Kesalahan & Memenuhi Standar Baku BPS 2026`
                    : `<span id="audit-badge-count">${totalDefects}</span> Catatan Temuan Wajib Diperbaiki Sebelum Rilis`;
            }
        }

        // 3. Stat Cards
        if (statTotalDefects) statTotalDefects.textContent = totalDefects;
        if (statCleanSections) statCleanSections.textContent = `${cleanSections} / ${totalSections}`;

        const dummyCount = (meta.dummy_figures && meta.dummy_figures.length) ||
                           (meta.placeholder_pages && meta.placeholder_pages.length) ||
                           (meta.dummy_camera_detected ? 14 : 0);
        if (statDummyImages) {
            statDummyImages.textContent = dummyCount > 0 ? `${dummyCount} Gambar` : '0 Gambar';
            statDummyImages.style.color = dummyCount > 0 ? 'var(--accent-amber)' : 'var(--accent-success)';
        }

        if (statISSNConsistency) {
            const issnInconsistent = meta.issn_cross_page_inconsistent || false;
            const issnRegistryMismatch = meta.issn_registry_mismatch || null;
            
            if (issnInconsistent) {
                statISSNConsistency.textContent = 'Inkonsisten!';
                statISSNConsistency.style.color = 'var(--accent-danger)';
                if (statISSNSub) {
                    const details = meta.issn_cross_page_details || [];
                    if (details.length >= 2) {
                        statISSNSub.textContent = `${details[0].issn} vs ${details[1].issn}`;
                    } else {
                        statISSNSub.textContent = 'Beda nomor antar-halaman';
                    }
                }
            } else if (issnRegistryMismatch) {
                statISSNConsistency.textContent = 'Salah Registri';
                statISSNConsistency.style.color = 'var(--accent-amber)';
                if (statISSNSub) {
                    statISSNSub.textContent = `Tertulis ${issnRegistryMismatch.found} (Resmi: ${issnRegistryMismatch.correct})`;
                }
            } else {
                statISSNConsistency.textContent = 'Konsisten';
                statISSNConsistency.style.color = 'var(--accent-success)';
                if (statISSNSub) {
                    statISSNSub.textContent = 'Seluruh halaman sinkron';
                }
            }
        }

        // 3B. Computer Vision Advanced Telemetry Panel
        const cvCard = document.getElementById('cv-telemetry-card');
        const cvValCover = document.getElementById('cv-val-cover');
        const cvValHJU = document.getElementById('cv-val-hju');
        const cvValPreface = document.getElementById('cv-val-preface');
        const cvValBody = document.getElementById('cv-val-body');

        const cvAudit = meta.cv_audit || {};
        if (cvCard && (cvAudit.cover_visual || cvAudit.hju_visual || cvAudit.preface_visual)) {
            cvCard.style.display = 'block';

            // Cover
            const covVis = cvAudit.cover_visual || {};
            let covIssues = [];
            if (covVis.has_colon_on_issn) covIssues.push('ISSN : (Titik Dua)');
            if (covVis.has_space_before_colon_catalog) covIssues.push('Katalog : (Spasi)');
            if (covVis.has_template_letter_a) covIssues.push('Residu Huruf A');
            if (cvValCover) {
                cvValCover.textContent = covIssues.length > 0 ? `⚠️ ${covIssues.join(' • ')}` : '✓ Sesuai Kaidah Baku';
                cvValCover.style.color = covIssues.length > 0 ? 'var(--accent-danger)' : 'var(--accent-success)';
            }

            // HJU
            const hjuVis = cvAudit.hju_visual || {};
            let hjuIssues = [];
            if (hjuVis.has_illustration_background) hjuIssues.push('Foto Alam (Duplikasi Kover)');
            if (hjuVis.logo_is_monochrome) hjuIssues.push('Logo Monokrom');
            if (hjuVis.has_colon_on_issn) hjuIssues.push('ISSN : (Titik Dua)');
            if (cvValHJU) {
                cvValHJU.textContent = hjuIssues.length > 0 ? `⚠️ ${hjuIssues.join(' • ')}` : '✓ Latar Putih Bersih';
                cvValHJU.style.color = hjuIssues.length > 0 ? 'var(--accent-danger)' : 'var(--accent-success)';
            }

            // Preface
            const prefVis = cvAudit.preface_visual || {};
            let prefTxt = [];
            if (prefVis.has_face) {
                prefTxt.push(`Wajah BPS (${prefVis.photo_aspect_ratio || '3:4'})`);
            }
            if (prefVis.signature_vertical_gap_cm) {
                const isCramped = prefVis.signature_space_is_cramped;
                prefTxt.push(`Ruang TTD: ${prefVis.signature_vertical_gap_cm} cm ${isCramped ? '(Cramped < 2.5cm)' : '(Cukup)'}`);
            }
            if (cvValPreface) {
                cvValPreface.textContent = prefTxt.length > 0 ? prefTxt.join(' • ') : 'Tidak Terdeteksi Foto/TTD';
                cvValPreface.style.color = prefVis.signature_space_is_cramped ? 'var(--accent-amber)' : 'var(--accent-cyan)';
            }

            // Body
            const bodyVis = cvAudit.tables_figures_visual || {};
            const dummies = bodyVis.dummy_camera_placeholders || [];
            if (cvValBody) {
                if (dummies.length > 0) {
                    cvValBody.textContent = `⚠️ ${dummies.length} Titik Placeholder Kamera (Hal ${dummies.slice(0, 4).join(', ')}...)`;
                    cvValBody.style.color = 'var(--accent-danger)';
                } else {
                    cvValBody.textContent = '✓ Tidak Ada Dummy Kamera';
                    cvValBody.style.color = 'var(--accent-success)';
                }
            }
        } else if (cvCard) {
            cvCard.style.display = 'none';
        }

        // 4. Download Excel & PDF Buttons (Format Baku Resmi BPS)
        const pdfDownloadFn = data.pdf_filename || (data.pdf_download_url ? data.pdf_download_url.split('/').pop() : `Laporan_Evaluasi_KcDA_${distName}_${docYear}.pdf`);
        if (btnDownloadPdf) {
            if (data.pdf_download_url) {
                btnDownloadPdf.href = data.pdf_download_url;
                btnDownloadPdf.setAttribute('download', pdfDownloadFn);
                btnDownloadPdf.style.display = 'inline-flex';
            } else {
                btnDownloadPdf.style.display = 'none';
            }
        }

        const excelUrl = data.excel_download_url || data.download_url || (currentBatchData && currentBatchData.master_excel_download_url);
        const excelDownloadFn = data.excel_filename || (excelUrl ? excelUrl.split('/').pop() : `Evaluasi_Publikasi_KcDA_${distName}_${docYear}.xlsx`);
        if (btnDownloadExcel) {
            if (excelUrl) {
                btnDownloadExcel.href = excelUrl;
                btnDownloadExcel.setAttribute('download', excelDownloadFn);
                btnDownloadExcel.style.display = 'inline-flex';
            } else {
                btnDownloadExcel.style.display = 'none';
            }
        }

        // Reset search
        if (defectSearch) defectSearch.value = '';

        // 5. Aesthetic Tips Banner Logic
        let aestheticCount = 0;
        for (const items of Object.values(defects)) {
            if (Array.isArray(items)) {
                items.forEach(d => {
                    if (d.includes('[SARAN ESTETIKA')) aestheticCount++;
                });
            }
        }
        const aestheticBanner = document.getElementById('aesthetic-tips-banner');
        const aestheticCountPill = document.getElementById('aesthetic-count-pill');
        if (aestheticBanner) {
            if (aestheticCount > 0) {
                aestheticBanner.style.display = 'flex';
                if (aestheticCountPill) aestheticCountPill.textContent = `${aestheticCount} Rekomendasi Desain`;
            } else {
                aestheticBanner.style.display = 'none';
            }
        }

        // 6. Render Section Cards & Apply Filters
        renderSectionCards(defects, meta);
        applyFilters();

        // Smooth scroll to results only if explicitly requested
        if (shouldScroll) {
            resultsContainer.scrollIntoView({ behavior: 'smooth', block: 'start' });
        }
    }

    function renderSectionCards(defects, meta) {
        if (!sectionsWrapper) {
            console.error('sectionsWrapper tidak ditemukan pada DOM!');
            return;
        }
        sectionsWrapper.innerHTML = '';

        for (const [sectionName, rawItemsList] of Object.entries(defects)) {
            // Saring temuan rujukan pembatas bab (karena sesuai konvensi KcDA BPS, lembar pembatas bab dihitung sebagai awal mula bab)
            // Dan selaraskan redaksi Daftar Singkatan secara dinamis
            const items = (rawItemsList || [])
                .filter(d => !d.includes('keliru merujuk ke halaman pembatas bab'))
                .map(d => {
                    let res = d;
                    if (res.includes('tetapi halaman fisik riil adalah DAFTAR SINGKATAN')) {
                        res = res.replace('tetapi halaman fisik riil adalah DAFTAR SINGKATAN/LIST OF ABBREVIATION', 'tetapi nomor halaman buku riil adalah xxi');
                    }
                    res = res.replace(/halaman fisik/gi, 'slide PDF')
                             .replace(/hal fisik/gi, 'slide PDF')
                             .replace(/fisik hal/gi, 'slide PDF');
                    return res;
                });

            const isClean = !items || items.length === 0;
            const cleanTitle = sectionName.replace(':', '').replace('-', '').trim();

            const card = document.createElement('div');
            card.className = `section-card ${isClean ? 'section-clean' : 'section-defect'}`;
            card.dataset.clean = isClean ? 'true' : 'false';
            card.dataset.title = cleanTitle.toLowerCase();
            card.style.display = 'block';

            // Header
            const header = document.createElement('div');
            header.className = 'section-header';
            header.innerHTML = `
                <div class="section-title">
                    <span class="status-icon">${isClean ? '✅' : '⚠️'}</span>
                    <span class="title-text">${cleanTitle}</span>
                </div>
                <div class="header-badges">
                    <span class="badge-count ${isClean ? 'clean' : 'red'}">
                        ${isClean ? 'Bebas Kesalahan' : items.length + ' Temuan'}
                    </span>
                    <span class="card-chevron">▼</span>
                </div>
            `;

            // List
            const list = document.createElement('div');
            list.className = 'defect-list';

            if (isClean) {
                const cleanItem = document.createElement('div');
                cleanItem.className = 'clean-item';
                cleanItem.innerHTML = `
                    <span class="check-icon">✓</span>
                    <div>Bagian ini telah sesuai dengan ketentuan baku BPS (tanpa temuan kesalahan). Sesuai aturan evaluasi resmi, kolom catatan dikosongkan.</div>
                `;
                list.appendChild(cleanItem);
            } else {
                items.forEach((defect, idx) => {
                    const isFatal = defect.includes('[FATAL');
                    const isAesthetic = defect.includes('[SARAN ESTETIKA');
                    const defectItem = document.createElement('div');
                    defectItem.className = `defect-item ${isFatal ? 'defect-item-fatal' : (isAesthetic ? 'defect-item-aesthetic' : '')}`;

                    const itemContent = document.createElement('div');
                    itemContent.className = 'defect-content';
                    itemContent.innerHTML = `<span class="defect-num">[${idx + 1}]</span> <span class="defect-text">${escapeHtml(defect)}</span>`;

                    const actionsWrap = document.createElement('div');
                    actionsWrap.className = 'defect-actions-wrap';

                    // Direct Page Jump Button (Tetap Ada & Terhubung ke Auto-Sync)
                    const targetPage = getPageForDefect(cleanTitle, defect, meta);
                    defectItem.dataset.targetPage = targetPage;
                    defectItem.dataset.sectionTitle = cleanTitle;
                    defectItem.dataset.defectText = defect;
                    defectItem.dataset.defectIdx = idx + 1;

                    const btnViewPdf = document.createElement('button');
                    btnViewPdf.type = 'button';
                    btnViewPdf.className = 'btn-view-pdf';
                    btnViewPdf.title = `Buka naskah PDF ke Slide ${targetPage}`;
                    btnViewPdf.innerHTML = `👁️ Slide ${targetPage}`;
                    btnViewPdf.addEventListener('click', (e) => {
                        e.stopPropagation();
                        const targetDoc = currentAnalysisData || data;
                        const expectedFn = getPdfFilenameFromAnalysisData(targetDoc);
                        if (expectedFn && splitPdfState.pdfFilename !== expectedFn) {
                            syncSplitPdfDocument(targetDoc);
                        }
                        if (isSplitViewActive) {
                            highlightDefectItem(defectItem);
                            defectItem.scrollIntoView({ behavior: 'smooth', block: 'center' });
                            setSplitPdfPage(targetPage, true);
                        } else {
                            openPdfViewer(targetDoc, targetPage, cleanTitle, defect, idx + 1);
                        }
                    });

                    const btnCopySingle = document.createElement('button');
                    btnCopySingle.type = 'button';
                    btnCopySingle.className = 'btn-copy-defect';
                    btnCopySingle.title = 'Salin catatan ini';
                    btnCopySingle.innerHTML = '📋 Salin';
                    btnCopySingle.addEventListener('click', (e) => {
                        e.stopPropagation();
                        navigator.clipboard.writeText(`[${cleanTitle}] ${defect}`).then(() => {
                            showToast(`Catatan [${idx + 1}] tersalin ke clipboard! ✓`, 'success', 2000);
                        });
                    });

                    actionsWrap.appendChild(btnViewPdf);
                    actionsWrap.appendChild(btnCopySingle);

                    defectItem.appendChild(itemContent);
                    defectItem.appendChild(actionsWrap);
                    list.appendChild(defectItem);
                });
            }

            // Accordion Toggle on Header Click
            header.addEventListener('click', () => {
                const isCollapsed = list.classList.toggle('collapsed');
                const chevron = header.querySelector('.card-chevron');
                if (chevron) chevron.textContent = isCollapsed ? '▶' : '▼';
            });

            card.appendChild(header);
            card.appendChild(list);
            sectionsWrapper.appendChild(card);
        }
    }

    // ── 8. REAL-TIME KEYWORD SEARCH ──
    if (defectSearch) {
        defectSearch.addEventListener('input', () => {
            applyFilters();
        });
    }

    function applyFilters() {
        const query = defectSearch ? defectSearch.value.trim().toLowerCase() : '';
        const cards = document.querySelectorAll('.section-card');

        cards.forEach(card => {
            const title = card.dataset.title || '';
            const textContent = card.textContent.toLowerCase();
            const matchesQuery = !query || title.includes(query) || textContent.includes(query);
            card.style.display = matchesQuery ? 'block' : 'none';
        });
    }

    // ── 10. EXPAND / COLLAPSE ALL ──
    if (btnToggleAll && toggleAllText) {
        btnToggleAll.addEventListener('click', () => {
            isAllCollapsed = !isAllCollapsed;
            const lists = document.querySelectorAll('.defect-list');
            const chevrons = document.querySelectorAll('.card-chevron');

            lists.forEach(list => {
                if (isAllCollapsed) {
                    list.classList.add('collapsed');
                } else {
                    list.classList.remove('collapsed');
                }
            });

            chevrons.forEach(ch => {
                ch.textContent = isAllCollapsed ? '▶' : '▼';
            });

            toggleAllText.textContent = isAllCollapsed ? '📂 Buka Semua' : '📁 Ciutkan Semua';
            showToast(isAllCollapsed ? 'Semua seksi diciutkan' : 'Semua seksi dibuka', 'info', 1500);
        });
    }

    // ── 11. BULK COPY ALL DEFECTS ──
    if (btnCopyAll) {
        btnCopyAll.addEventListener('click', () => {
            if (!currentAnalysisData || !currentAnalysisData.defects) {
                showToast('Belum ada data evaluasi untuk disalin.', 'warning');
                return;
            }

            const meta = currentAnalysisData.metadata || {};
            const defects = currentAnalysisData.defects;
            let report = `LAPORAN EVALUASI PUBLIKASI BPS 2026\n`;
            report += `Judul: ${meta.title || '-'}\n`;
            report += `Wilayah: ${meta.region || '-'} | Tahun: ${meta.year || '2026'}\n`;
            report += `Katalog: ${meta.catalog || '-'} | ISSN: ${meta.issn || '-'}\n`;
            report += `Total Temuan: ${currentAnalysisData.total_defects} catatan\n`;
            report += `==================================================\n\n`;

            for (const [sec, items] of Object.entries(defects)) {
                const secClean = sec.replace(':', '').replace('-', '').trim();
                report += `[ ${secClean} ]\n`;
                if (items.length === 0) {
                    report += `  ✓ Sesuai standar baku (Bebas kesalahan)\n\n`;
                } else {
                    items.forEach((item, idx) => {
                        report += `  (${idx + 1}) ${item}\n`;
                    });
                    report += `\n`;
                }
            }

            navigator.clipboard.writeText(report).then(() => {
                showToast(`✓ Seluruh catatan evaluasi (${currentAnalysisData.total_defects} temuan) tersalin ke clipboard!`, 'success', 3500);
            }).catch(() => {
                showToast('Gagal menyalin otomatis, silakan periksa izin peramban.', 'warning');
            });
        });
    }

    // ── 12. RESET AUDIT ──
    if (btnResetAudit) {
        btnResetAudit.addEventListener('click', () => {
            selectedPdfFile = null;
            currentAnalysisData = null;
            if (pdfInput) pdfInput.value = '';
            if (fileChosen) fileChosen.style.display = 'none';
            if (btnAnalyze) btnAnalyze.disabled = true;
            if (resultsContainer) resultsContainer.style.display = 'none';

            const panelUpload = document.getElementById('panel-upload');
            if (panelUpload) {
                panelUpload.scrollIntoView({ behavior: 'smooth', block: 'start' });
            }
            showToast('Siap melakukan evaluasi dokumen baru.', 'info', 2000);
        });
    }

    // ── 13. DIRECT PDF VIEWER MODAL CONTROLLER ──
    const pdfViewerModal = document.getElementById('pdf-viewer-modal');
    const pdfModalDocTitle = document.getElementById('pdf-modal-doc-title');
    const pdfModalSubTitle = document.getElementById('pdf-modal-sub-title');
    const pdfModalCurPage = document.getElementById('pdf-modal-cur-page');
    const pdfModalTotalPage = document.getElementById('pdf-modal-total-page');
    const btnPdfPrevPage = document.getElementById('btn-pdf-prev-page');
    const btnPdfNextPage = document.getElementById('btn-pdf-next-page');
    const btnPdfOpenTab = document.getElementById('btn-pdf-open-tab');
    const btnClosePdfModal = document.getElementById('btn-close-pdf-modal');
    const pdfModalDefectBanner = document.getElementById('pdf-modal-defect-banner');
    const pdfModalDefectIcon = document.getElementById('pdf-modal-defect-icon');
    const pdfModalDefectMsg = document.getElementById('pdf-modal-defect-msg');
    const pdfModalIframe = document.getElementById('pdf-modal-iframe');

    let pdfViewerState = {
        pdfUrl: '',
        currentPage: 1,
        totalPages: 1
    };

    function romanToInt(s) {
        if (!s) return 0;
        const roman = { i: 1, v: 5, x: 10, l: 50, c: 100, d: 500, m: 1000 };
        let num = 0;
        const str = s.toLowerCase();
        for (let i = 0; i < str.length; i++) {
            const curr = roman[str[i]] || 0;
            const next = roman[str[i + 1]] || 0;
            if (curr < next) {
                num -= curr;
            } else {
                num += curr;
            }
        }
        return num;
    }

    function getPageForDefect(sectionName, defectText, meta) {
        const sec = (sectionName || "").toLowerCase();
        const sectionPages = (meta && meta.section_pages) || {};
        const totalPages = parseInt((meta && meta.total_pages) || (meta && meta.totalPages) || 1, 10);

        // 1. Structural Fixed Sections (Cover, Catalog, Front Matter)
        if (sec.includes("kover depan") || sec.includes("cover depan")) return 1;
        if (sec.includes("halaman kosong") && sec.includes("kover")) return 2;
        if (sec.includes("judul utama") || sec.includes("hju")) return sectionPages.hju || 3;
        if (sec.includes("katalog") || sec.includes("catalog")) return sectionPages.katalog || 4;
        if (sec.includes("tim penyusun") || sec.includes("team")) return sectionPages.tim_penyusun || 5;
        if (sec.includes("kata pengantar") || sec.includes("preface")) return sectionPages.kata_pengantar || 7;
        if (sec.includes("daftar isi") || sec.includes("contents")) return sectionPages.daftar_isi || 11;
        if (sec.includes("daftar tabel") || sec.includes("list of tables")) return sectionPages.daftar_tabel || 13;
        if (sec.includes("daftar gambar") || sec.includes("list of figures")) return sectionPages.daftar_gambar || 17;
        if (sec.includes("penjelasan umum") || sec.includes("penjelasan teknis") || sec.includes("singkatan")) return sectionPages.penjelasan_umum || 19;
        if (sec.includes("kover belakang") || sec.includes("cover belakang")) return totalPages > 1 ? totalPages : 1;

        if (!defectText) return 1;

        // 2. Sanitize citations to external guidelines (Pedoman, Template, Juknis, Instrumen, Perka, Kaidah)
        let cleanText = defectText
            .replace(/\((?:pedoman|template|juknis|perka|kaidah|panduan|instrumen)[^)]*?\)/gi, "")
            .replace(/(?:pedoman|template|juknis|perka|kaidah|panduan)\s*(?:\d{4})?\s*(?:hal(?:aman)?\.?|hlm\.?|slide\.?)\s*\d+/gi, "")
            .replace(/instrumen[^;,\)\.\n]*?baris\s*\d+/gi, "");

        // 3. Priority 1: Direct explicit slide PDF / physical sheet keywords with numbers
        // Matches: "slide 9", "slide PDF 9", "halaman fisik (9, 13, 60)", "fisik mulai 28", "hal fisik 28", "slide PDF mulai 28"
        const mSlide = cleanText.match(/(?:halaman\s+(?:fisik|pdf)|slide(?:\s+pdf)?|hal\s+(?:fisik|pdf)|fisik)\s*(?:hal(?:aman)?\.?|mulai)?\s*[:#\(]?\s*(\d+)/i);
        if (mSlide && mSlide[1]) {
            const p = parseInt(mSlide[1], 10);
            if (p > 0 && p <= totalPages) return p;
        }

        // 4. Priority 2: Page or slide inside parentheses: e.g. (9, 13, 60) or (slide 28) or (halaman fisik 33, 40)
        const mParen = cleanText.match(/\((?:[^)]*?(?:fisik|slide|pdf|hal(?:aman)?\.?))?\s*(\d+)(?:[,\s\d]+)?\)/i);
        if (mParen && mParen[1]) {
            const p = parseInt(mParen[1], 10);
            if (p > 0 && p <= totalPages) return p;
        }

        // 5. Priority 3: Multi-page list: e.g. "Hal 24, 30, 42" or "Slide 9, 13, 60"
        const mList = cleanText.match(/(?:slide|hal(?:aman)?\.?)\s+(\d+)(?:\s*,\s*\d+)/i);
        if (mList && mList[1]) {
            const p = parseInt(mList[1], 10);
            if (p > 0 && p <= totalPages) return p;
        }

        // 6. Priority 4: Generic "halaman 18" or "hal. 12" or "slide 9"
        const mGen = cleanText.match(/(?:halaman|hal\.?|slide)\s*[:#]?\s*(\d+)/i);
        if (mGen && mGen[1]) {
            const p = parseInt(mGen[1], 10);
            if (p > 0 && p <= totalPages) return p;
        }

        // 7. Priority 5: Roman numerals in defect text: e.g. "halaman v", "hal iii"
        const mRoman = cleanText.match(/(?:halaman|hal|slide)\s+([ivxlcdm]+)\b/i);
        if (mRoman && mRoman[1]) {
            const rVal = romanToInt(mRoman[1]);
            if (rVal > 0) {
                const basePrelim = sectionPages.kata_pengantar ? (sectionPages.kata_pengantar - 1) : 4;
                return Math.min(totalPages, basePrelim + rVal);
            }
        }

        // 8. Section-based fallback
        if (sec.includes("daftar pustaka") || sec.includes("bibliography")) return sectionPages.daftar_pustaka || Math.max(1, totalPages - 1);
        if (sec.includes("layout isi") || sec.includes("batang tubuh") || sec.includes("tabel") || sec.includes("infografis")) {
            return 25; // Default ke awal mula materi batang tubuh (Bab 1)
        }

        return 1;
    }

    function openPdfViewer(data, targetPage, sectionTitle, defectText, defectIndex) {
        const modal = pdfViewerModal || document.getElementById('pdf-viewer-modal');
        if (!modal) {
            console.error('Modal element #pdf-viewer-modal not found in DOM');
            showToast('Komponen penampil PDF tidak ditemukan di halaman.', 'warning');
            return;
        }

        const meta = (data && data.metadata) || (data && data.meta) || {};
        const totalPages = parseInt(meta.total_pages || (data && data.total_pages) || 100, 10);
        const region = meta.region || (data && data.district_name) || (data && data.region) || 'Kecamatan';
        const year = meta.year || (data && data.year) || '2026';
        const title = meta.title || (data && data.title) || `Publikasi Kecamatan ${region} Dalam Angka ${year}`;

        // Tentukan sumber berkas PDF yang valid
        let pdfSourceUrl = '';

        // Prioritas 1: Jika server menyediakan endpoint berkas naskah PDF (hasil ekstraksi ZIP atau analisis server)
        if (data && data.source_pdf_url) {
            pdfSourceUrl = data.source_pdf_url;
        } else if (data && data.source_pdf_filename) {
            pdfSourceUrl = `/api/view-pdf/${encodeURIComponent(data.source_pdf_filename)}`;
        } else {
            // Prioritas 2: Cari berkas lokal yang BENAR-BENAR berformat .pdf (TIDAK BOLEH .zip!)
            let localPdf = null;
            if (selectedPdfFile && selectedPdfFile.name && selectedPdfFile.name.toLowerCase().endsWith('.pdf')) {
                localPdf = selectedPdfFile;
            } else if (selectedPdfFiles && selectedPdfFiles.length > 0) {
                const regClean = region.toLowerCase().replace(/[^a-z0-9]/g, '');
                for (const f of selectedPdfFiles) {
                    if (f.name && f.name.toLowerCase().endsWith('.pdf')) {
                        const fname = f.name.toLowerCase().replace(/[^a-z0-9]/g, '');
                        if (regClean && fname.includes(regClean)) {
                            localPdf = f;
                            break;
                        }
                    }
                }
                if (!localPdf) {
                    localPdf = selectedPdfFiles.find(f => f.name && f.name.toLowerCase().endsWith('.pdf')) || null;
                }
            }

            if (localPdf) {
                if (!localPdf._blobUrl) {
                    localPdf._blobUrl = URL.createObjectURL(localPdf);
                }
                pdfSourceUrl = localPdf._blobUrl;
            } else if (data && data.pdf_download_url) {
                pdfSourceUrl = data.pdf_download_url;
            }
        }

        if (!pdfSourceUrl) {
            showToast(`Berkas PDF untuk Kecamatan ${region} belum tersedia untuk dipratinjau.`, 'warning');
            return;
        }

        pdfViewerState = {
            pdfUrl: pdfSourceUrl,
            currentPage: Math.max(1, Math.min(totalPages, targetPage || 1)),
            totalPages: totalPages,
            title: title
        };

        if (pdfModalDocTitle) pdfModalDocTitle.textContent = title;
        if (pdfModalSubTitle) pdfModalSubTitle.textContent = `Wilayah: ${region} • ${totalPages} Halaman Dokumen`;

        const isAesthetic = defectText && defectText.includes('[SARAN ESTETIKA');
        if (pdfModalDefectBanner) {
            pdfModalDefectBanner.className = `pdf-modal-defect-banner ${isAesthetic ? 'is-aesthetic' : ''}`;
        }
        if (pdfModalDefectIcon) {
            pdfModalDefectIcon.textContent = isAesthetic ? '💡' : '⚠️';
        }
        if (pdfModalDefectMsg) {
            let cleanDisplayDefect = (defectText || '')
                .replace(/halaman fisik/gi, 'slide PDF')
                .replace(/hal fisik/gi, 'slide PDF')
                .replace(/fisik hal/gi, 'slide PDF');
            if (cleanDisplayDefect.includes('tetapi halaman fisik riil adalah DAFTAR SINGKATAN')) {
                cleanDisplayDefect = cleanDisplayDefect.replace('tetapi halaman fisik riil adalah DAFTAR SINGKATAN/LIST OF ABBREVIATION', 'tetapi nomor halaman buku riil adalah xxi');
            }
            pdfModalDefectMsg.innerHTML = `<strong>[${escapeHtml(sectionTitle)}] Catatan #${defectIndex}:</strong> ${escapeHtml(cleanDisplayDefect)}`;
        }

        updatePdfModalPage(pdfViewerState.currentPage);

        modal.style.display = 'flex';
        document.body.style.overflow = 'hidden';
    }

    function updatePdfModalPage(page) {
        if (!pdfViewerState || !pdfViewerState.pdfUrl) return;

        pdfViewerState.currentPage = Math.max(1, Math.min(pdfViewerState.totalPages, page));
        const curPage = pdfViewerState.currentPage;

        if (pdfModalCurPage) pdfModalCurPage.textContent = curPage;
        if (pdfModalTotalPage) pdfModalTotalPage.textContent = pdfViewerState.totalPages;

        if (btnPdfPrevPage) btnPdfPrevPage.disabled = (curPage <= 1);
        if (btnPdfNextPage) btnPdfNextPage.disabled = (curPage >= pdfViewerState.totalPages);

        const targetUrlWithHash = `${pdfViewerState.pdfUrl}#page=${curPage}&zoom=100`;

        if (btnPdfOpenTab) {
            btnPdfOpenTab.href = targetUrlWithHash;
        }

        if (pdfModalIframe) {
            pdfModalIframe.src = targetUrlWithHash;
        }
    }

    function closePdfViewer() {
        if (!pdfViewerModal) return;
        pdfViewerModal.style.display = 'none';
        document.body.style.overflow = '';
        if (pdfModalIframe) {
            pdfModalIframe.src = '';
        }
    }

    if (btnPdfPrevPage) {
        btnPdfPrevPage.addEventListener('click', () => {
            updatePdfModalPage(pdfViewerState.currentPage - 1);
        });
    }

    if (btnPdfNextPage) {
        btnPdfNextPage.addEventListener('click', () => {
            updatePdfModalPage(pdfViewerState.currentPage + 1);
        });
    }

    if (btnClosePdfModal) {
        btnClosePdfModal.addEventListener('click', closePdfViewer);
    }

    if (pdfViewerModal) {
        pdfViewerModal.addEventListener('click', (e) => {
            if (e.target === pdfViewerModal) {
                closePdfViewer();
            }
        });
    }

    window.addEventListener('keydown', (e) => {
        if (pdfViewerModal && pdfViewerModal.style.display === 'flex') {
            if (e.key === 'Escape') {
                closePdfViewer();
            } else if (e.key === 'ArrowLeft') {
                updatePdfModalPage(pdfViewerState.currentPage - 1);
            } else if (e.key === 'ArrowRight') {
                updatePdfModalPage(pdfViewerState.currentPage + 1);
            }
        }
    });

    // ── 13B. INTERACTIVE SPLIT VIEW & AUTO-SYNC PDF CONTROLLER (HIGH-SPEED NATIVE RENDER) ──
    const btnToggleSyncPdf = document.getElementById('btn-toggle-sync-pdf');
    const resultsViewWrapper = document.getElementById('results-view-wrapper');
    const resultsPdfPane = document.getElementById('results-pdf-pane');
    const splitPdfDocTitle = document.getElementById('split-pdf-doc-title');
    const splitPdfSectionPill = document.getElementById('split-pdf-section-pill');
    const splitPdfTotalPage = document.getElementById('split-pdf-total-page');
    const splitPdfPageInput = document.getElementById('split-pdf-page-input');
    const btnSplitPdfPrev = document.getElementById('btn-split-pdf-prev');
    const btnSplitPdfNext = document.getElementById('btn-split-pdf-next');
    const btnSplitPdfClose = document.getElementById('btn-split-pdf-close');
    const splitPdfSyncBanner = document.getElementById('split-pdf-sync-banner');
    const splitPdfActiveDefectText = document.getElementById('split-pdf-active-defect-text');
    const splitPdfPageImg = document.getElementById('split-pdf-page-img');
    const btnSplitZoomIn = document.getElementById('btn-split-zoom-in');
    const btnSplitZoomOut = document.getElementById('btn-split-zoom-out');
    const btnSplitZoomReset = document.getElementById('btn-split-zoom-reset');
    const btnSplitOpenRaw = document.getElementById('btn-split-open-raw');

    let isSplitViewActive = false;
    let currentActiveDefectItem = null;
    let splitZoomLevel = 1.0;
    let splitPdfState = {
        pdfFilename: '',
        cleanBaseUrl: '',
        currentPage: 1,
        totalPages: 1,
        title: '',
        region: ''
    };
    let scrollSyncTimer = null;

    function getPdfFilenameFromAnalysisData(data) {
        if (!data) return '';
        if (data.source_pdf_filename) return data.source_pdf_filename;
        const meta = data.metadata || data.meta || {};
        if (meta.source_pdf_filename) return meta.source_pdf_filename;
        if (meta.filename) return meta.filename;
        if (data.source_pdf_url) {
            const extracted = data.source_pdf_url.split('/').pop().split('#')[0].split('?')[0];
            if (extracted && extracted.toLowerCase().endsWith('.pdf')) return extracted;
        }
        if (data.pdf_filename && data.pdf_filename.toLowerCase().endsWith('.pdf')) {
            return data.pdf_filename;
        }
        // Fallback cerdas berdasarkan nama wilayah (e.g. Bulagi, Liang, Buko, Tinangkung Selatan)
        const region = meta.region || data.district_name || data.region || '';
        if (region && region !== 'Wilayah' && region !== 'Kecamatan') {
            const cleanSlug = region.toLowerCase().trim().replace(/[^a-z0-9]+/g, '-');
            return `kecamatan-${cleanSlug}-dalam-angka-2026.pdf`;
        }
        return '';
    }

    function syncSplitPdfDocument(data) {
        if (!data) return;
        currentAnalysisData = data;
        const pdfFilename = getPdfFilenameFromAnalysisData(data);
        const meta = (data && data.metadata) || (data && data.meta) || {};
        const totalPages = parseInt(meta.total_pages || (data && data.total_pages) || 100, 10);
        const region = meta.region || (data && data.district_name) || (data && data.region) || 'Kecamatan';
        const year = meta.year || (data && data.year) || '2026';
        const title = meta.title || (data && data.title) || `Kecamatan ${region} Dalam Angka ${year}`;

        splitPdfState.pdfFilename = pdfFilename;
        splitPdfState.cleanBaseUrl = `/api/view-pdf/${encodeURIComponent(pdfFilename)}`;
        splitPdfState.totalPages = totalPages;
        splitPdfState.region = region;
        splitPdfState.title = title;

        if (splitPdfDocTitle) splitPdfDocTitle.textContent = `📄 ${title.length > 34 ? title.slice(0, 32) + '...' : title}`;
        if (splitPdfTotalPage) splitPdfTotalPage.textContent = totalPages;
        if (splitPdfPageInput) {
            splitPdfPageInput.max = totalPages;
        }

        const img = document.getElementById('split-pdf-page-img');
        if (img) {
            img.removeAttribute('data-loaded-page'); // Hapus cache agar render ulang gambar PDF distrik baru
        }

        if (isSplitViewActive && pdfFilename) {
            setSplitPdfPage(splitPdfState.currentPage || 1, true);
        }
    }

    function updateSplitZoom() {
        const img = document.getElementById('split-pdf-page-img');
        if (img) {
            img.style.transform = `scale(${splitZoomLevel})`;
        }
    }

    if (btnSplitZoomIn) {
        btnSplitZoomIn.addEventListener('click', () => {
            splitZoomLevel = Math.min(2.5, Math.round((splitZoomLevel + 0.2) * 10) / 10);
            updateSplitZoom();
        });
    }

    if (btnSplitZoomOut) {
        btnSplitZoomOut.addEventListener('click', () => {
            splitZoomLevel = Math.max(0.6, Math.round((splitZoomLevel - 0.2) * 10) / 10);
            updateSplitZoom();
        });
    }

    if (btnSplitZoomReset) {
        btnSplitZoomReset.addEventListener('click', () => {
            splitZoomLevel = 1.0;
            updateSplitZoom();
        });
    }

    if (splitPdfPageInput) {
        splitPdfPageInput.addEventListener('change', (e) => {
            setSplitPdfPage(e.target.value);
        });
        splitPdfPageInput.addEventListener('keydown', (e) => {
            if (e.key === 'Enter') {
                e.preventDefault();
                setSplitPdfPage(e.target.value);
            }
        });
    }

    function toggleSplitView(forceState) {
        if (typeof forceState === 'boolean') {
            isSplitViewActive = forceState;
        } else {
            isSplitViewActive = !isSplitViewActive;
        }

        if (!resultsViewWrapper || !resultsPdfPane) return;

        if (isSplitViewActive) {
            syncSplitPdfDocument(currentAnalysisData);
            if (!splitPdfState.pdfFilename) {
                showToast('Berkas PDF belum tersedia untuk dipratinjau berdampingan.', 'warning');
                isSplitViewActive = false;
                return;
            }

            resultsViewWrapper.classList.add('split-active');
            resultsPdfPane.style.display = 'block';

            if (btnToggleSyncPdf) {
                btnToggleSyncPdf.classList.add('active');
                const lbl = document.getElementById('sync-btn-label');
                if (lbl) lbl.textContent = 'Mode Berdampingan (Aktif)';
            }

            // Temukan butir temuan pertama untuk inisialisasi halaman
            const firstDefect = document.querySelector('.defect-item');
            const initialPage = firstDefect ? parseInt(firstDefect.dataset.targetPage || '1', 10) : 1;
            setSplitPdfPage(initialPage, true);
            if (firstDefect) {
                highlightDefectItem(firstDefect);
            }

            window.addEventListener('scroll', handleAutoScrollSync, { passive: true });
            showToast('Mode Berdampingan aktif! Halaman naskah PDF otomatis berpindah saat Anda menggulir temuan.', 'success', 3500);
        } else {
            resultsViewWrapper.classList.remove('split-active');
            resultsPdfPane.style.display = 'none';

            if (btnToggleSyncPdf) {
                btnToggleSyncPdf.classList.remove('active');
                const lbl = document.getElementById('sync-btn-label');
                if (lbl) lbl.textContent = 'Mode PDF Berdampingan (Auto-Scroll)';
            }

            if (currentActiveDefectItem) {
                currentActiveDefectItem.classList.remove('sync-focused');
                currentActiveDefectItem = null;
            }

            window.removeEventListener('scroll', handleAutoScrollSync);
        }
    }

    function setSplitPdfPage(page, forceReload = false) {
        const validPage = Math.max(1, Math.min(splitPdfState.totalPages, parseInt(page || '1', 10)));
        splitPdfState.currentPage = validPage;

        const pageInput = document.getElementById('split-pdf-page-input');
        if (pageInput) pageInput.value = validPage;

        if (btnSplitPdfPrev) btnSplitPdfPrev.disabled = (validPage <= 1);
        if (btnSplitPdfNext) btnSplitPdfNext.disabled = (validPage >= splitPdfState.totalPages);

        const btnRaw = document.getElementById('btn-split-open-raw');
        if (btnRaw && splitPdfState.cleanBaseUrl) {
            btnRaw.href = `${splitPdfState.cleanBaseUrl}#page=${validPage}`;
        }

        // Render Halaman Instan dengan PyMuPDF Image Renderer
        const img = document.getElementById('split-pdf-page-img');
        if (img && splitPdfState.pdfFilename) {
            const targetSrc = `/api/pdf-page-image/${encodeURIComponent(splitPdfState.pdfFilename)}/${validPage}`;
            if (img.getAttribute('data-loaded-page') !== String(validPage) || forceReload) {
                img.setAttribute('data-loaded-page', String(validPage));
                img.src = targetSrc;
            }

            // Preload halaman berikutnya & sebelumnya di background browser
            if (validPage + 1 <= splitPdfState.totalPages) {
                const nextCache = new Image();
                nextCache.src = `/api/pdf-page-image/${encodeURIComponent(splitPdfState.pdfFilename)}/${validPage + 1}`;
            }
            if (validPage - 1 >= 1) {
                const prevCache = new Image();
                prevCache.src = `/api/pdf-page-image/${encodeURIComponent(splitPdfState.pdfFilename)}/${validPage - 1}`;
            }
        }
    }

    function highlightDefectItem(item) {
        if (currentActiveDefectItem === item) return;

        if (currentActiveDefectItem) {
            currentActiveDefectItem.classList.remove('sync-focused');
        }

        currentActiveDefectItem = item;
        if (item) {
            item.classList.add('sync-focused');

            const targetPage = parseInt(item.dataset.targetPage || '1', 10);
            const secTitle = item.dataset.sectionTitle || 'Publikasi';
            const defectTxt = item.dataset.defectText || '';
            const isAesthetic = defectTxt.includes('[SARAN ESTETIKA');

            if (splitPdfSectionPill) splitPdfSectionPill.textContent = secTitle;
            if (splitPdfActiveDefectText) splitPdfActiveDefectText.textContent = defectTxt;
            if (splitPdfSyncBanner) {
                splitPdfSyncBanner.classList.toggle('is-aesthetic', isAesthetic);
            }

            setSplitPdfPage(targetPage);
        }
    }

    function handleAutoScrollSync() {
        if (!isSplitViewActive) return;

        if (scrollSyncTimer) {
            cancelAnimationFrame(scrollSyncTimer);
        }

        scrollSyncTimer = requestAnimationFrame(() => {
            const items = document.querySelectorAll('.defect-item');
            if (!items || items.length === 0) return;

            const focusY = window.innerHeight * 0.35;
            let closestItem = null;
            let minDistance = Infinity;

            items.forEach(it => {
                const rect = it.getBoundingClientRect();
                if (rect.bottom > 80 && rect.top < window.innerHeight - 80) {
                    const itemCenter = (rect.top + rect.bottom) / 2;
                    const dist = Math.abs(itemCenter - focusY);
                    if (dist < minDistance) {
                        minDistance = dist;
                        closestItem = it;
                    }
                }
            });

            if (closestItem && closestItem !== currentActiveDefectItem) {
                highlightDefectItem(closestItem);
            }
        });
    }

    if (btnToggleSyncPdf) {
        btnToggleSyncPdf.addEventListener('click', () => {
            toggleSplitView();
        });
    }

    if (btnSplitPdfPrev) {
        btnSplitPdfPrev.addEventListener('click', () => {
            setSplitPdfPage(splitPdfState.currentPage - 1);
        });
    }

    if (btnSplitPdfNext) {
        btnSplitPdfNext.addEventListener('click', () => {
            setSplitPdfPage(splitPdfState.currentPage + 1);
        });
    }

    if (btnSplitPdfClose) {
        btnSplitPdfClose.addEventListener('click', () => {
            toggleSplitView(false);
        });
    }

    // =========================================================================
    // BPS MULTI-PUBLICATION TABS & UNIVERSAL AI AGENT CONTROLLER (BYOK)
    // =========================================================================
    function appendBpsEngineParams(formData) {
        const pubTab = document.querySelector('.pub-tab-btn.active');
        const pubType = pubTab ? pubTab.getAttribute('data-pub') : 'kcda';
        
        const engineOpt = document.querySelector('input[name="engine_choice"]:checked');
        const engineMode = engineOpt ? engineOpt.value : 'local_fast';
        
        const userApiKeyInput = document.getElementById('user-custom-api-key');
        let userApiKey = userApiKeyInput ? userApiKeyInput.value.trim() : '';
        if (!userApiKey) {
            userApiKey = localStorage.getItem('bps_user_custom_api_key') || '';
        }
        
        const providerChoice = document.getElementById('user-provider-choice');
        const provider = providerChoice ? providerChoice.value : (localStorage.getItem('bps_user_provider') || 'general');
        
        const modelInput = document.getElementById('user-llm-model');
        const llmModel = modelInput ? modelInput.value.trim() : (localStorage.getItem('bps_user_llm_model') || 'gpt-4o-mini');

        const baseUrlInput = document.getElementById('user-base-url');
        const baseUrl = baseUrlInput ? baseUrlInput.value.trim() : (localStorage.getItem('bps_user_base_url') || '');
        
        formData.append('pub_type', pubType);
        formData.append('engine_mode', engineMode);
        formData.append('provider', provider);
        if (userApiKey) {
            formData.append('custom_api_key', userApiKey);
        }
        if (llmModel) {
            formData.append('llm_model', llmModel);
        }
        if (baseUrl) {
            formData.append('base_url', baseUrl);
        }
    }

    const pubTabs = document.querySelectorAll('.pub-tab-btn');
    pubTabs.forEach(tab => {
        tab.addEventListener('click', () => {
            pubTabs.forEach(t => t.classList.remove('active'));
            tab.classList.add('active');
            const pubType = tab.getAttribute('data-pub');
            const headlineTag = document.querySelector('.headline-tag');
            const uploadSubDesc = document.getElementById('upload-sub-desc');
            if (headlineTag) {
                if (pubType === 'brs') {
                    headlineTag.textContent = 'Audit Buletin BRS (Berita Resmi Statistik)';
                    if (uploadSubDesc) uploadSubDesc.textContent = 'Mendukung berkas PDF BRS Inflasi, Pertumbuhan Ekonomi, Ekspor-Impor, Kemiskinan, Ketenagakerjaan, dan Pariwisata.';
                } else if (pubType === 'dda') {
                    headlineTag.textContent = 'Audit Publikasi Induk DDA (Daerah Dalam Angka)';
                    if (uploadSubDesc) uploadSubDesc.textContent = 'Mendukung berkas PDF publikasi induk makro Kabupaten Dalam Angka dan Provinsi Dalam Angka.';
                } else if (pubType === 'tematik') {
                    headlineTag.textContent = 'Audit Publikasi Tematik / Statda';
                    if (uploadSubDesc) uploadSubDesc.textContent = 'Mendukung publikasi analisis sektoral: Statistik Daerah, Inkesra, PDRB, Analisis Gender, dan IPM.';
                } else {
                    headlineTag.textContent = 'Pemeriksaan Cepat & Akurat';
                    if (uploadSubDesc) uploadSubDesc.textContent = 'Mendukung berkas PDF publikasi Kecamatan Dalam Angka (KcDA) dan Kabupaten Dalam Angka (KDA) se-Indonesia.';
                }
            }
        });
    });

    const engineRadioOptions = document.querySelectorAll('input[name="engine_choice"]');
    const userApiBox = document.getElementById('user-api-box');
    const apiProviderTitle = document.getElementById('api-provider-title');
    const userCustomApiKey = document.getElementById('user-custom-api-key');
    const userProviderChoice = document.getElementById('user-provider-choice');
    const userLlmModel = document.getElementById('user-llm-model');
    const userBaseUrl = document.getElementById('user-base-url');
    const btnToggleEye = document.getElementById('btn-toggle-eye');
    const btnSaveKey = document.getElementById('btn-save-key');
    const btnTestConn = document.getElementById('btn-test-conn');
    const apiFeedbackMsg = document.getElementById('api-feedback-msg');

    // Restore saved settings from localStorage
    if (userCustomApiKey) {
        userCustomApiKey.value = localStorage.getItem('bps_user_custom_api_key') || '';
    }
    if (userProviderChoice) {
        userProviderChoice.value = localStorage.getItem('bps_user_provider') || 'general';
    }
    if (userLlmModel) {
        userLlmModel.value = localStorage.getItem('bps_user_llm_model') || 'gpt-4o-mini';
    }
    if (userBaseUrl) {
        userBaseUrl.value = localStorage.getItem('bps_user_base_url') || '';
    }

    engineRadioOptions.forEach(radio => {
        radio.addEventListener('change', () => {
            document.querySelectorAll('.engine-card-option').forEach(card => card.classList.remove('active'));
            const parentLabel = radio.closest('.engine-card-option');
            if (parentLabel) parentLabel.classList.add('active');

            if (userApiBox) {
                if (radio.value === 'local_fast') {
                    userApiBox.style.display = 'none';
                } else {
                    userApiBox.style.display = 'block';
                    if (apiProviderTitle) {
                        apiProviderTitle.textContent = radio.value === 'hybrid_consensus'
                            ? 'Konsensus Hibrida: Konfigurasi AI Agent Mandiri'
                            : 'Konfigurasi AI Agent Mandiri (BYOK - Bring Your Own Key)';
                    }
                }
            }
        });
    });

    if (userProviderChoice && userLlmModel) {
        userProviderChoice.addEventListener('change', () => {
            const prov = userProviderChoice.value;
            localStorage.setItem('bps_user_provider', prov);
            if (prov === 'google') {
                userLlmModel.value = 'gemini-2.5-flash';
                if (userBaseUrl) userBaseUrl.placeholder = 'https://generativelanguage.googleapis.com/v1beta (Otomatis)';
            } else if (prov === 'anthropic') {
                userLlmModel.value = 'claude-3-5-sonnet-20241022';
                if (userBaseUrl) userBaseUrl.placeholder = 'https://api.anthropic.com/v1 (Otomatis)';
            } else if (prov === 'ollama') {
                userLlmModel.value = 'llama3.2';
                if (userBaseUrl) {
                    userBaseUrl.value = 'http://localhost:11434/v1';
                    userBaseUrl.placeholder = 'http://localhost:11434/v1';
                }
            } else {
                userLlmModel.value = 'gpt-4o-mini';
                if (userBaseUrl) userBaseUrl.placeholder = 'https://api.openai.com/v1 (atau endpoint proxy/gateway)';
            }
            localStorage.setItem('bps_user_llm_model', userLlmModel.value);
            if (userBaseUrl) localStorage.setItem('bps_user_base_url', userBaseUrl.value.trim());
        });
    }

    if (btnToggleEye && userCustomApiKey) {
        btnToggleEye.addEventListener('click', () => {
            if (userCustomApiKey.type === 'password') {
                userCustomApiKey.type = 'text';
                btnToggleEye.textContent = '🔒';
            } else {
                userCustomApiKey.type = 'password';
                btnToggleEye.textContent = '👁️';
            }
        });
    }

    if (btnSaveKey) {
        btnSaveKey.addEventListener('click', () => {
            const keyVal = userCustomApiKey ? userCustomApiKey.value.trim() : '';
            const provVal = userProviderChoice ? userProviderChoice.value : 'general';
            const modelVal = userLlmModel ? userLlmModel.value.trim() : '';
            const baseVal = userBaseUrl ? userBaseUrl.value.trim() : '';

            localStorage.setItem('bps_user_custom_api_key', keyVal);
            localStorage.setItem('bps_user_provider', provVal);
            localStorage.setItem('bps_user_llm_model', modelVal);
            localStorage.setItem('bps_user_base_url', baseVal);

            showToast('✓ Konfigurasi AI Agent berhasil disimpan di browser lokal Anda!', 'success', 3000);
            if (apiFeedbackMsg) {
                apiFeedbackMsg.style.display = 'block';
                apiFeedbackMsg.className = 'api-feedback-msg success';
                apiFeedbackMsg.textContent = '✓ Pengaturan disimpan di browser lokal (LocalStorage).';
                setTimeout(() => {
                    apiFeedbackMsg.style.display = 'none';
                }, 3500);
            }
        });
    }

    if (btnTestConn) {
        btnTestConn.addEventListener('click', async () => {
            const keyVal = userCustomApiKey ? userCustomApiKey.value.trim() : '';
            const provVal = userProviderChoice ? userProviderChoice.value : 'general';
            const modelVal = userLlmModel ? userLlmModel.value.trim() : '';
            const baseVal = userBaseUrl ? userBaseUrl.value.trim() : '';

            if (!keyVal && !baseVal) {
                showToast('Kunci API atau Base URL wajib diisi untuk menguji koneksi.', 'warning', 3000);
                return;
            }

            btnTestConn.disabled = true;
            btnTestConn.innerHTML = '<span>⏳ Menguji Koneksi...</span>';

            const formData = new FormData();
            formData.append('custom_api_key', keyVal);
            formData.append('provider', provVal);
            formData.append('llm_model', modelVal);
            formData.append('base_url', baseVal);

            try {
                const resp = await fetch('/api/test-llm-connection', {
                    method: 'POST',
                    body: formData
                });
                const data = await resp.json();
                if (data.status === 'ok') {
                    if (data.suggested_model && userLlmModel) {
                        userLlmModel.value = data.suggested_model;
                        localStorage.setItem('bps_user_llm_model', data.suggested_model);
                    }
                    showToast(`✅ ${data.message}`, 'success', 4500);
                    if (apiFeedbackMsg) {
                        apiFeedbackMsg.style.display = 'block';
                        apiFeedbackMsg.className = 'api-feedback-msg success';
                        apiFeedbackMsg.textContent = `✓ ${data.message}`;
                    }
                } else {
                    showToast(`❌ ${data.message}`, 'error', 5500);
                    if (apiFeedbackMsg) {
                        apiFeedbackMsg.style.display = 'block';
                        apiFeedbackMsg.className = 'api-feedback-msg error';
                        apiFeedbackMsg.textContent = `✕ ${data.message}`;
                    }
                }
            } catch (err) {
                showToast(`❌ Gagal menghubungi server: ${err.message}`, 'error', 4500);
            } finally {
                btnTestConn.disabled = false;
                btnTestConn.innerHTML = '<span>⚡ Uji Koneksi API</span>';
            }
        });
    }
});
