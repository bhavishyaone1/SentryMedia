/* SentryMedia - Frontend Controller */

document.addEventListener("DOMContentLoaded", () => {
    // API CONFIGURATION (Set this URL when hosting static frontend on Netlify)
    const API_BASE_URL = ""; // E.g. "https://sentry-media-backend.onrender.com"

    // STATE VARIABLES
    let activeTab = "text"; // "text", "image", or "video"
    let currentRecordId = null;
    let cachedStats = null;
    let activeTextSubMode = "text"; // "text" or "url"
    let selectedImageFile = null;
    let selectedVideoFile = null;
    
    // DOM ELEMENTS
    // Text Sub-mode Switcher Elements
    const modeDirectText = document.getElementById("mode-direct-text");
    const modeUrlText = document.getElementById("mode-url-text");
    const presetsSectionContainer = document.getElementById("presets-section-container");
    const textInputGroup = document.getElementById("text-input-group");
    const urlInputGroup = document.getElementById("url-input-group");
    const websiteUrlInput = document.getElementById("website-url-input");
    const scanBtnLabel = document.getElementById("scan-btn-label");
    // Tabs
    const tabButtons = document.querySelectorAll(".tab-btn");
    const tabContents = document.querySelectorAll(".tab-content");
    const modalityMetricsPanels = document.querySelectorAll(".modality-metrics-panel");
    const historyTitleLabel = document.getElementById("history-title-label");
    
    // Text Modality Elements
    const messageInput = document.getElementById("message-input");
    const charCount = document.getElementById("char-count");
    const scanTextBtn = document.getElementById("scan-text-btn");
    const resultsCardText = document.getElementById("results-card-text");
    
    // Image Modality Elements
    const imageDropzone = document.getElementById("image-dropzone");
    const imageFileInput = document.getElementById("image-file-input");
    const imagePreviewContainer = document.getElementById("image-preview-container");
    const imagePreview = document.getElementById("image-preview");
    const imageFileName = document.getElementById("image-file-name");
    const imageFileSize = document.getElementById("image-file-size");
    const removeImageBtn = document.getElementById("remove-image-btn");
    const scanImageBtn = document.getElementById("scan-image-btn");
    const resultsCardImage = document.getElementById("results-card-image");
    
    // Video Modality Elements
    const videoDropzone = document.getElementById("video-dropzone");
    const videoFileInput = document.getElementById("video-file-input");
    const videoPreviewContainer = document.getElementById("video-preview-container");
    const videoFileName = document.getElementById("video-file-name");
    const videoFileSize = document.getElementById("video-file-size");
    const removeVideoBtn = document.getElementById("remove-video-btn");
    const scanVideoBtn = document.getElementById("scan-video-btn");
    const resultsCardVideo = document.getElementById("results-card-video");
    
    // General Elements
    const scanLoader = document.getElementById("scan-loader");
    const loaderStatusText = document.getElementById("loader-status-text");
    const activeModelName = document.getElementById("active-model-name");
    
    // Dashboard Stats
    const valTotalScans = document.getElementById("val-total-scans");
    const lblTotalScans = document.getElementById("lbl-total-scans");
    const valSystemAccuracy = document.getElementById("val-system-accuracy");
    const lblSystemAccuracy = document.getElementById("lbl-system-accuracy");
    const valUserFeedbackAcc = document.getElementById("val-user-feedback-acc");
    
    // Text Results Elements
    const textResultBanner = document.getElementById("text-result-banner");
    const textResultBadgeIcon = document.getElementById("text-result-badge-icon");
    const textResultClassification = document.getElementById("text-result-classification");
    const textResultConfidence = document.getElementById("text-result-confidence");
    const textResultCircle = document.getElementById("text-result-circle");
    const textResultGaugeText = document.getElementById("text-result-gauge-text");
    const highlightedTextContainer = document.getElementById("highlighted-text-container");
    
    // Image Results Elements
    const imageResultBanner = document.getElementById("image-result-banner");
    const imageResultBadgeIcon = document.getElementById("image-result-badge-icon");
    const imageResultClassification = document.getElementById("image-result-classification");
    const imageResultConfidence = document.getElementById("image-result-confidence");
    const imageResultCircle = document.getElementById("image-result-circle");
    const imageResultGaugeText = document.getElementById("image-result-gauge-text");
    const imgOriginalResult = document.getElementById("img-original-result");
    const imgElaResult = document.getElementById("img-ela-result");
    const imageMetadataGrid = document.getElementById("image-metadata-grid");
    
    // Video Results Elements
    const videoResultBanner = document.getElementById("video-result-banner");
    const videoResultBadgeIcon = document.getElementById("video-result-badge-icon");
    const videoResultClassification = document.getElementById("video-result-classification");
    const videoResultConfidence = document.getElementById("video-result-confidence");
    const videoResultCircle = document.getElementById("video-result-circle");
    const videoResultGaugeText = document.getElementById("video-result-gauge-text");
    const videoMetadataGrid = document.getElementById("video-metadata-grid");
    
    // Confusion Matrix (Text)
    const cmTN = document.getElementById("cm-tn");
    const cmFP = document.getElementById("cm-fp");
    const cmFN = document.getElementById("cm-fn");
    const cmTP = document.getElementById("cm-tp");
    
    // History logs
    const historyTableHead = document.getElementById("history-table-head");
    const historyRows = document.getElementById("history-rows");
    const clearHistoryBtn = document.getElementById("clear-history-btn");

    // INITIALIZATION
    init();

    function init() {
        bindTabEvents();
        bindTextEvents();
        bindImageUploadEvents();
        bindVideoUploadEvents();
        bindFeedbackEvents();
        
        // Load initial app data
        refreshDashboard();
        
        // Clear all history
        clearHistoryBtn.addEventListener("click", clearModalityHistory);
    }

    // =====================================================================
    // TAB MANAGEMENT
    // =====================================================================
    function switchTab(targetTab, shouldScroll = false) {
        if (targetTab === activeTab) return;
        
        activeTab = targetTab;
        currentRecordId = null;
        
        // Toggle active classes on tab buttons
        tabButtons.forEach(b => {
            if (b.getAttribute("data-tab") === targetTab) {
                b.classList.add("active");
            } else {
                b.classList.remove("active");
            }
        });
        
        // Toggle active classes on modality selector cards
        document.querySelectorAll(".modality-card").forEach(card => {
            if (card.getAttribute("data-tab-link") === targetTab) {
                card.classList.add("active");
            } else {
                card.classList.remove("active");
            }
        });
        
        // Toggle visibility of input forms
        tabContents.forEach(content => {
            if (content.id === `input-card-${activeTab}`) {
                content.classList.remove("hidden");
            } else {
                content.classList.add("hidden");
            }
        });
        
        // Toggle metrics panels in dashboard
        modalityMetricsPanels.forEach(panel => {
            if (panel.id === `metrics-panel-${activeTab}`) {
                panel.classList.remove("hidden");
            } else {
                panel.classList.add("hidden");
            }
        });
        
        // Hide loaders & all results cards when switching tabs
        scanLoader.classList.add("hidden");
        resultsCardText.classList.add("hidden");
        resultsCardImage.classList.add("hidden");
        resultsCardVideo.classList.add("hidden");
        
        // Update history table headers and load history
        updateHistoryHeaders();
        loadModalityHistory();
        
        // Update dashboard counts based on selected tab
        renderDashboardStats();

        // Smooth scroll to console anchor with custom offset to clear sticky header
        if (shouldScroll) {
            const anchor = document.getElementById("console-anchor");
            if (anchor) {
                const offset = 110; // Clearance for the floating sticky header
                const bodyRect = document.body.getBoundingClientRect().top;
                const elementRect = anchor.getBoundingClientRect().top;
                const elementPosition = elementRect - bodyRect;
                const offsetPosition = elementPosition - offset;
                
                window.scrollTo({
                    top: offsetPosition,
                    behavior: "smooth"
                });
            }
        }
    }

    function bindTabEvents() {
        tabButtons.forEach(btn => {
            btn.addEventListener("click", () => {
                const targetTab = btn.getAttribute("data-tab");
                switchTab(targetTab, true);
            });
        });

        // Bind modality selector cards directly
        document.querySelectorAll(".modality-card").forEach(card => {
            card.addEventListener("click", () => {
                const targetTab = card.getAttribute("data-tab-link");
                switchTab(targetTab, false);
            });
        });
        
        // Set initial headers
        updateHistoryHeaders();
    }

    // =====================================================================
    // TEXT MODE EVENT BINDING
    // =====================================================================
    function bindTextEvents() {
        // Mode Switchers
        modeDirectText.addEventListener("click", () => {
            if (activeTextSubMode === "text") return;
            activeTextSubMode = "text";
            modeDirectText.classList.add("active");
            modeUrlText.classList.remove("active");
            modeDirectText.style.background = "#ffffff";
            modeDirectText.style.color = "var(--text-primary)";
            modeUrlText.style.background = "transparent";
            modeUrlText.style.color = "var(--text-secondary)";
            
            presetsSectionContainer.classList.remove("hidden");
            textInputGroup.classList.remove("hidden");
            urlInputGroup.classList.add("hidden");
            scanBtnLabel.textContent = "Scan Text";
            resultsCardText.classList.add("hidden");
        });

        modeUrlText.addEventListener("click", () => {
            if (activeTextSubMode === "url") return;
            activeTextSubMode = "url";
            modeUrlText.classList.add("active");
            modeDirectText.classList.remove("active");
            modeUrlText.style.background = "#ffffff";
            modeUrlText.style.color = "var(--text-primary)";
            modeDirectText.style.background = "transparent";
            modeDirectText.style.color = "var(--text-secondary)";
            
            presetsSectionContainer.classList.add("hidden");
            textInputGroup.classList.add("hidden");
            urlInputGroup.classList.remove("hidden");
            scanBtnLabel.textContent = "Scan URL";
            resultsCardText.classList.add("hidden");
        });

        // Char counter
        messageInput.addEventListener("input", () => {
            charCount.textContent = messageInput.value.length;
        });

        // Presets quick-fill
        document.querySelectorAll(".btn-preset").forEach(btn => {
            btn.addEventListener("click", () => {
                const text = btn.getAttribute("data-text");
                messageInput.value = text;
                charCount.textContent = text.length;
                btn.style.transform = "scale(0.96)";
                setTimeout(() => btn.style.transform = "none", 100);
            });
        });

        // Clear buttons
        document.querySelectorAll(".clear-btn").forEach(btn => {
            btn.addEventListener("click", resetActiveModalityForm);
        });

        // Scan button
        scanTextBtn.addEventListener("click", () => {
            if (activeTextSubMode === "url") {
                analyzeWebpageUrl();
            } else {
                analyzeTextMsg();
            }
        });
    }

    // =====================================================================
    // IMAGE MODE EVENT BINDING
    // =====================================================================
    function bindImageUploadEvents() {
        // Drag over / leave styling
        ['dragenter', 'dragover'].forEach(eventName => {
            imageDropzone.addEventListener(eventName, (e) => {
                e.preventDefault();
                imageDropzone.classList.add('dragover');
            }, false);
        });

        ['dragleave', 'drop'].forEach(eventName => {
            imageDropzone.addEventListener(eventName, (e) => {
                e.preventDefault();
                imageDropzone.classList.remove('dragover');
            }, false);
        });

        // Drop handler
        imageDropzone.addEventListener('drop', (e) => {
            const dt = e.dataTransfer;
            const files = dt.files;
            if (files.length > 0 && files[0].type.startsWith("image/")) {
                handleSelectedImage(files[0]);
            } else {
                alert("Please drop a valid image file.");
            }
        });

        // Click browse files
        imageDropzone.addEventListener('click', (e) => {
            if (e.target === imageFileInput) return;
            // Only trigger if click wasn't on preview buttons
            if (!e.target.closest('#remove-image-btn') && !imagePreviewContainer.classList.contains('hidden')) return;
            imageFileInput.click();
        });

        imageFileInput.addEventListener('click', (e) => {
            e.stopPropagation();
        });

        imageFileInput.addEventListener('change', () => {
            if (imageFileInput.files.length > 0) {
                handleSelectedImage(imageFileInput.files[0]);
            }
        });

        // Remove button
        removeImageBtn.addEventListener('click', (e) => {
            e.stopPropagation();
            clearImageUpload();
        });

        // Scan button
        scanImageBtn.addEventListener('click', analyzeImageFile);
    }

    function handleSelectedImage(file) {
        // Max 100MB check
        if (file.size > 100 * 1024 * 1024) {
            alert("Image file is too large! Maximum limit is 100MB.");
            return;
        }

        selectedImageFile = file;

        imageFileName.textContent = file.name;
        imageFileSize.textContent = formatBytes(file.size);
        
        // Render thumbnail preview
        const reader = new FileReader();
        reader.onload = (e) => {
            imagePreview.src = e.target.result;
            imagePreviewContainer.classList.remove("hidden");
            imageDropzone.querySelector(".dropzone-prompt").classList.add("hidden");
            scanImageBtn.disabled = false;
        };
        reader.readAsDataURL(file);
    }

    function clearImageUpload() {
        selectedImageFile = null;
        imageFileInput.value = "";
        imagePreview.src = "";
        imagePreviewContainer.classList.add("hidden");
        imageDropzone.querySelector(".dropzone-prompt").classList.remove("hidden");
        scanImageBtn.disabled = true;
        resultsCardImage.classList.add("hidden");
    }

    // =====================================================================
    // VIDEO MODE EVENT BINDING
    // =====================================================================
    function bindVideoUploadEvents() {
        ['dragenter', 'dragover'].forEach(eventName => {
            videoDropzone.addEventListener(eventName, (e) => {
                e.preventDefault();
                videoDropzone.classList.add('dragover');
            }, false);
        });

        ['dragleave', 'drop'].forEach(eventName => {
            videoDropzone.addEventListener(eventName, (e) => {
                e.preventDefault();
                videoDropzone.classList.remove('dragover');
            }, false);
        });

        // Drop handler
        videoDropzone.addEventListener('drop', (e) => {
            const dt = e.dataTransfer;
            const files = dt.files;
            if (files.length > 0 && files[0].type.startsWith("video/")) {
                handleSelectedVideo(files[0]);
            } else {
                alert("Please drop a valid video file.");
            }
        });

        // Click browse files
        videoDropzone.addEventListener('click', (e) => {
            if (e.target === videoFileInput) return;
            if (!e.target.closest('#remove-video-btn') && !videoPreviewContainer.classList.contains('hidden')) return;
            videoFileInput.click();
        });

        videoFileInput.addEventListener('click', (e) => {
            e.stopPropagation();
        });

        videoFileInput.addEventListener('change', () => {
            if (videoFileInput.files.length > 0) {
                handleSelectedVideo(videoFileInput.files[0]);
            }
        });

        // Remove button
        removeVideoBtn.addEventListener('click', (e) => {
            e.stopPropagation();
            clearVideoUpload();
        });

        // Scan button
        scanVideoBtn.addEventListener('click', analyzeVideoFile);
    }

    function handleSelectedVideo(file) {
        // Max 100MB check
        if (file.size > 100 * 1024 * 1024) {
            alert("Video file is too large! Maximum limit is 100MB.");
            return;
        }

        selectedVideoFile = file;

        videoFileName.textContent = file.name;
        videoFileSize.textContent = formatBytes(file.size);
        
        videoPreviewContainer.classList.remove("hidden");
        videoDropzone.querySelector(".dropzone-prompt").classList.add("hidden");
        scanVideoBtn.disabled = false;
    }

    function clearVideoUpload() {
        selectedVideoFile = null;
        videoFileInput.value = "";
        videoPreviewContainer.classList.add("hidden");
        videoDropzone.querySelector(".dropzone-prompt").classList.remove("hidden");
        scanVideoBtn.disabled = true;
        resultsCardVideo.classList.add("hidden");
    }

    // =====================================================================
    // FEEDBACK EVENT BINDINGS
    // =====================================================================
    function bindFeedbackEvents() {
        document.querySelectorAll(".btn-feedback").forEach(btn => {
            btn.addEventListener("click", () => {
                const type = btn.getAttribute("data-type");
                const correct = btn.getAttribute("data-correct") === "true";
                submitFeedback(type, correct, btn);
            });
        });
    }

    // =====================================================================
    // CORE FUNCTIONALITY: SCANS & FORENSICS
    // =====================================================================
    
    // 1. TEXT MSG ANALYSIS
    async function analyzeTextMsg() {
        const text = messageInput.value.trim();
        if (!text) {
            alert("Please enter text message content.");
            return;
        }

        loaderStatusText.innerHTML = `<i class="fa-solid fa-circle-notch fa-spin"></i> Vectorizing text & running classification...`;
        scanLoader.classList.remove("hidden");
        resultsCardText.classList.add("hidden");
        scanTextBtn.disabled = true;

        const startTime = Date.now();

        try {
            const response = await fetch(`${API_BASE_URL}/predict`, {
                method: "POST",
                headers: { "Content-Type": "application/json" },
                body: JSON.stringify({ text })
            });

            if (!response.ok) {
                const err = await response.json();
                throw new Error(err.detail || "Prediction error");
            }

            const data = await response.json();
            
            const delay = Math.max(0, 750 - (Date.now() - startTime));
            setTimeout(() => {
                renderTextResults(data);
                scanLoader.classList.add("hidden");
                scanTextBtn.disabled = false;
            }, delay);

        } catch (error) {
            alert(`Error: ${error.message}`);
            scanLoader.classList.add("hidden");
            scanTextBtn.disabled = false;
        }
    }

    // 1b. WEBPAGE URL ANALYSIS
    async function analyzeWebpageUrl() {
        const url = websiteUrlInput.value.trim();
        if (!url) {
            alert("Please enter a webpage URL to analyze.");
            return;
        }

        loaderStatusText.innerHTML = `<i class="fa-solid fa-circle-notch fa-spin"></i> Fetching webpage HTML & extracting text...`;
        scanLoader.classList.remove("hidden");
        resultsCardText.classList.add("hidden");
        scanTextBtn.disabled = true;

        const startTime = Date.now();

        try {
            const response = await fetch(`${API_BASE_URL}/predict/url`, {
                method: "POST",
                headers: { "Content-Type": "application/json" },
                body: JSON.stringify({ url })
            });

            if (!response.ok) {
                const err = await response.json();
                throw new Error(err.detail || "URL analysis error");
            }

            const data = await response.json();
            
            const delay = Math.max(0, 900 - (Date.now() - startTime));
            setTimeout(() => {
                renderTextResults(data);
                
                // Show URL extra details if available
                if (data.page_title) {
                    textResultClassification.innerHTML = `${data.prediction === "spam" ? "SPAM / FRAUDULENT DETAILS DETECTED" : "SAFE WEBPAGE CONTENT"}<br><span style="font-size:0.75rem; text-transform:none; font-weight:normal; opacity:0.8;">Title: ${escapeHtml(data.page_title)}</span>`;
                }
                
                scanLoader.classList.add("hidden");
                scanTextBtn.disabled = false;
            }, delay);

        } catch (error) {
            alert(`Error: ${error.message}`);
            scanLoader.classList.add("hidden");
            scanTextBtn.disabled = false;
        }
    }

    function renderTextResults(data) {
        currentRecordId = data.record_id;
        resultsCardText.classList.remove("hidden");
        
        // Reset feedback
        resetFeedbackUI("text");
        
        const isSpam = data.prediction === "spam";
        const percent = (data.confidence * 100).toFixed(1);
        
        textResultClassification.textContent = isSpam ? "SPAM DETECTED" : "SAFE / HAM MESSAGE";
        textResultConfidence.textContent = `${percent}%`;
        textResultGaugeText.textContent = `${Math.round(data.confidence * 100)}%`;
        
        textResultBanner.className = `result-banner ${data.prediction}`;
        textResultBadgeIcon.innerHTML = isSpam ? `<i class="fa-solid fa-triangle-exclamation"></i>` : `<i class="fa-solid fa-circle-check"></i>`;
        textResultCircle.style.strokeDasharray = `${percent}, 100`;
        
        // Word highlight mapping
        highlightedTextContainer.innerHTML = "";
        data.explanation.forEach(tok => {
            const span = document.createElement("span");
            span.className = "word-span";
            span.textContent = tok.original + " ";
            
            const contrib = tok.contribution;
            if (contrib > 0.05) span.classList.add("spam-high");
            else if (contrib >= 0.001) span.classList.add("spam-low");
            else if (contrib < -0.05) span.classList.add("ham-high");
            else if (contrib <= -0.001) span.classList.add("ham-low");
            else span.classList.add("neutral");
            
            const tooltip = document.createElement("span");
            tooltip.className = "tooltip-val";
            if (contrib !== 0) {
                const sign = contrib > 0 ? "+" : "";
                tooltip.textContent = `${contrib > 0 ? 'Spam' : 'Ham'} tag: ${sign}${contrib.toFixed(4)}`;
            } else {
                tooltip.textContent = "Neutral / Removed";
            }
            span.appendChild(tooltip);
            highlightedTextContainer.appendChild(span);
        });

        refreshDashboard();
        loadModalityHistory();
    }

    // 2. IMAGE FILE ANALYSIS (ELA)
    async function analyzeImageFile() {
        const file = selectedImageFile;
        if (!file) return;

        loaderStatusText.innerHTML = `<i class="fa-solid fa-circle-notch fa-spin"></i> Re-saving at 90% & generating ELA difference map...`;
        scanLoader.classList.remove("hidden");
        resultsCardImage.classList.add("hidden");
        scanImageBtn.disabled = true;

        const startTime = Date.now();
        const formData = new FormData();
        formData.append("file", file);

        try {
            const response = await fetch(`${API_BASE_URL}/predict/image`, {
                method: "POST",
                body: formData
            });

            if (!response.ok) {
                const err = await response.json();
                throw new Error(err.detail || "Image upload analysis error");
            }

            const data = await response.json();
            
            const delay = Math.max(0, 900 - (Date.now() - startTime));
            setTimeout(() => {
                renderImageResults(data, file);
                scanLoader.classList.add("hidden");
                scanImageBtn.disabled = false;
            }, delay);

        } catch (error) {
            alert(`Error: ${error.message}`);
            scanLoader.classList.add("hidden");
            scanImageBtn.disabled = false;
        }
    }

    function renderImageResults(data, file) {
        currentRecordId = data.record_id;
        resultsCardImage.classList.remove("hidden");
        resetFeedbackUI("image");
        
        const isEdited = data.prediction === "Tampered / Edited";
        const percent = (data.confidence * 100).toFixed(1);
        
        imageResultClassification.textContent = data.prediction;
        imageResultConfidence.textContent = `${percent}%`;
        imageResultGaugeText.textContent = `${Math.round(data.confidence * 100)}%`;
        
        imageResultBanner.className = `result-banner ${isEdited ? 'spam' : 'ham'}`;
        imageResultBadgeIcon.innerHTML = isEdited ? `<i class="fa-solid fa-scissors"></i>` : `<i class="fa-solid fa-camera"></i>`;
        imageResultCircle.style.strokeDasharray = `${percent}, 100`;
        
        // Show uploaded image thumbnail + ELA output
        imgOriginalResult.src = imagePreview.src;
        // Append random parameter to bypass caching in case image filenames repeat
        imgElaResult.src = `${data.ela_path}?t=${Date.now()}`;
        
        // Build metadata details grid
        imageMetadataGrid.innerHTML = "";
        const m = data.metadata;
        const metadataToShow = [
            { label: "Original Resolution", val: m.dimensions },
            { label: "Total Pixels", val: `${(m.pixels/1000000).toFixed(2)} Megapixels` },
            { label: "Image Format", val: m.format },
            { label: "Metadata Date", val: m.date_taken || "No timestamp embedded" },
            { label: "Camera Make/Model", val: (m.camera_make || m.camera_model) ? `${m.camera_make || ''} ${m.camera_model || ''}`.trim() : "None detected" },
            { 
                label: "Editor Signature", 
                val: m.software_signature || "None found", 
                cls: m.software_signature ? "highlight-alert" : "highlight-ok" 
            },
            { label: "Max ELA Variance", val: m.max_ela_difference },
            { 
                label: "Avg ELA Pixel Error", 
                val: m.avg_ela_difference.toFixed(4),
                cls: m.avg_ela_difference > 12.0 ? "highlight-alert" : "highlight-ok"
            }
        ];
        
        metadataToShow.forEach(item => {
            const div = document.createElement("div");
            div.className = "meta-item";
            div.innerHTML = `
                <span class="meta-label">${item.label}</span>
                <span class="meta-value ${item.cls || ''}">${item.val}</span>
            `;
            imageMetadataGrid.appendChild(div);
        });

        refreshDashboard();
        loadModalityHistory();
    }

    // 3. VIDEO FORENSICS ANALYSIS
    async function analyzeVideoFile() {
        const file = selectedVideoFile;
        if (!file) return;

        loaderStatusText.innerHTML = `<i class="fa-solid fa-circle-notch fa-spin"></i> Inspecting binary atom structures & scanning editor signatures...`;
        scanLoader.classList.remove("hidden");
        resultsCardVideo.classList.add("hidden");
        scanVideoBtn.disabled = true;

        const startTime = Date.now();
        const formData = new FormData();
        formData.append("file", file);

        try {
            const response = await fetch(`${API_BASE_URL}/predict/video`, {
                method: "POST",
                body: formData
            });

            if (!response.ok) {
                const err = await response.json();
                throw new Error(err.detail || "Video forensical error");
            }

            const data = await response.json();
            
            const delay = Math.max(0, 900 - (Date.now() - startTime));
            setTimeout(() => {
                renderVideoResults(data, file);
                scanLoader.classList.add("hidden");
                scanVideoBtn.disabled = false;
            }, delay);

        } catch (error) {
            alert(`Error: ${error.message}`);
            scanLoader.classList.add("hidden");
            scanVideoBtn.disabled = false;
        }
    }

    function renderVideoResults(data, file) {
        currentRecordId = data.record_id;
        resultsCardVideo.classList.remove("hidden");
        resetFeedbackUI("video");
        
        const isEdited = data.prediction === "Edited / Digitally Exported";
        const percent = (data.confidence * 100).toFixed(1);
        
        videoResultClassification.textContent = data.prediction;
        videoResultConfidence.textContent = `${percent}%`;
        videoResultGaugeText.textContent = `${Math.round(data.confidence * 100)}%`;
        
        videoResultBanner.className = `result-banner ${isEdited ? 'spam' : 'ham'}`;
        videoResultBadgeIcon.innerHTML = isEdited ? `<i class="fa-solid fa-film"></i>` : `<i class="fa-solid fa-circle-play"></i>`;
        videoResultCircle.style.strokeDasharray = `${percent}, 100`;
        
        // Metadata grid
        videoMetadataGrid.innerHTML = "";
        const m = data.metadata;
        
        let softwareList = "None detected";
        if (m.editor_signatures && m.editor_signatures.length > 0) {
            softwareList = m.editor_signatures.join(", ");
        }
        
        const metadataToShow = [
            { label: "File Name", val: file.name },
            { label: "File Size", val: `${m.file_size_mb} MB` },
            { label: "Container Format", val: m.format },
            { label: "Atom Timestamp", val: m.creation_timestamp || "No embedded ISO atom dates" },
            { 
                label: "Editor Signature", 
                val: softwareList, 
                cls: m.is_edited ? "highlight-alert" : "highlight-ok" 
            },
            { 
                label: "Digital Integrity", 
                val: m.is_edited ? "TAMPERED / EXPORTED" : "PASSED (NO SIGNATURES FOUND)",
                cls: m.is_edited ? "highlight-alert" : "highlight-ok" 
            }
        ];
        
        metadataToShow.forEach(item => {
            const div = document.createElement("div");
            div.className = "meta-item";
            div.innerHTML = `
                <span class="meta-label">${item.label}</span>
                <span class="meta-value ${item.cls || ''}">${item.val}</span>
            `;
            videoMetadataGrid.appendChild(div);
        });

        refreshDashboard();
        loadModalityHistory();
    }

    // =====================================================================
    // FEEDBACK & HISTORY OPERATIONS
    // =====================================================================
    async function submitFeedback(type, isCorrect, clickedBtn) {
        if (!currentRecordId) return;
        
        // Resolve URL depending on active tab
        let endpoint = `${API_BASE_URL}/feedback`;
        if (type === "image") endpoint = `${API_BASE_URL}/feedback/image`;
        else if (type === "video") endpoint = `${API_BASE_URL}/feedback/video`;
        
        try {
            const response = await fetch(endpoint, {
                method: "POST",
                headers: { "Content-Type": "application/json" },
                body: JSON.stringify({
                    record_id: currentRecordId,
                    is_correct: isCorrect
                })
            });

            if (response.ok) {
                const container = document.getElementById(`${type}-feedback-container`);
                const yesBtn = container.querySelector(".btn-feedback-yes");
                const noBtn = container.querySelector(".btn-feedback-no");
                const thanks = container.querySelector(".feedback-thanks");
                const prompt = container.querySelector(".feedback-prompt");
                
                prompt.classList.add("hidden");
                if (isCorrect) {
                    yesBtn.classList.add("active");
                    noBtn.classList.add("hidden");
                } else {
                    noBtn.classList.add("active");
                    yesBtn.classList.add("hidden");
                }
                
                thanks.classList.remove("hidden");
                
                refreshDashboard();
                loadModalityHistory();
            }
        } catch (error) {
            console.error("Error submitting feedback:", error);
        }
    }

    function resetFeedbackUI(type) {
        const container = document.getElementById(`${type}-feedback-container`);
        const yesBtn = container.querySelector(".btn-feedback-yes");
        const noBtn = container.querySelector(".btn-feedback-no");
        const thanks = container.querySelector(".feedback-thanks");
        const prompt = container.querySelector(".feedback-prompt");
        
        prompt.classList.remove("hidden");
        yesBtn.classList.remove("active", "hidden");
        noBtn.classList.remove("active", "hidden");
        thanks.classList.add("hidden");
    }

    // Update history table header labels
    function updateHistoryHeaders() {
        historyTitleLabel.textContent = capitalizeFirstLetter(activeTab);
        
        if (activeTab === "text") {
            historyTableHead.innerHTML = `
                <tr>
                    <th>Timestamp</th>
                    <th>Message Snippet</th>
                    <th>Result</th>
                    <th>Feedback</th>
                    <th></th>
                </tr>
            `;
        } else if (activeTab === "image") {
            historyTableHead.innerHTML = `
                <tr>
                    <th>Timestamp</th>
                    <th>Image Name</th>
                    <th>Forensic Check</th>
                    <th>Feedback</th>
                    <th></th>
                </tr>
            `;
        } else if (activeTab === "video") {
            historyTableHead.innerHTML = `
                <tr>
                    <th>Timestamp</th>
                    <th>Video Name</th>
                    <th>Forensic Check</th>
                    <th>Feedback</th>
                    <th></th>
                </tr>
            `;
        }
    }

    // Load history matching active tab
    async function loadModalityHistory() {
        let endpoint = `${API_BASE_URL}/history?limit=15`;
        if (activeTab === "image") endpoint = `${API_BASE_URL}/history/image?limit=15`;
        else if (activeTab === "video") endpoint = `${API_BASE_URL}/history/video?limit=15`;
        
        try {
            const response = await fetch(endpoint);
            if (!response.ok) throw new Error("History fetch error");
            
            const data = await response.json();
            historyRows.innerHTML = "";
            
            if (data.length === 0) {
                historyRows.innerHTML = `
                    <tr>
                        <td colspan="5" class="empty-message-cell" style="padding: 2.5rem 1rem;">
                            <i class="fa-solid fa-shield-halved" style="font-size: 1.8rem; color: var(--primary); margin-bottom: 0.5rem; opacity: 0.8;"></i>
                            <div style="font-weight: 500; color: var(--text-primary);">Privacy Mode Active</div>
                            <div style="font-size: 0.72rem; color: var(--text-secondary); margin-top: 0.2rem; max-width: 280px; margin-left: auto; margin-right: auto; line-height: 1.4;">
                                Uploaded media and text patterns are processed entirely in-memory and discarded immediately after rendering. No logs or records are saved.
                            </div>
                        </td>
                    </tr>
                `;
                return;
            }
            
            data.forEach(item => {
                const tr = document.createElement("tr");
                tr.setAttribute("data-id", item.id);
                
                const dateObj = new Date(item.timestamp);
                const timeStr = dateObj.toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' });
                const dateStr = dateObj.toLocaleDateString([], { month: 'short', day: 'numeric' });
                
                // Content columns
                let contentSnippet = "";
                let badgeClass = "";
                
                if (activeTab === "text") {
                    contentSnippet = item.text.length > 30 ? item.text.substring(0, 30) + "..." : item.text;
                    badgeClass = item.prediction === "spam" ? "spam" : "ham";
                } else {
                    // Image or Video
                    const filename = item.filename;
                    contentSnippet = filename.length > 22 ? filename.substring(0, 22) + "..." : filename;
                    
                    const isEdited = item.prediction.includes("Edited") || item.prediction.includes("Tampered");
                    badgeClass = isEdited ? "spam" : "ham";
                }
                
                let feedbackHtml = `<i class="fa-solid fa-circle-question status-none" title="No user feedback provided"></i>`;
                if (item.feedback === 1) {
                    feedbackHtml = `<i class="fa-solid fa-circle-check status-correct" title="User marked: Correct"></i>`;
                } else if (item.feedback === 0) {
                    feedbackHtml = `<i class="fa-solid fa-circle-xmark status-incorrect" title="User marked: Incorrect"></i>`;
                }
                
                tr.innerHTML = `
                    <td class="history-timestamp">
                        <div>${timeStr}</div>
                        <div style="font-size: 0.68rem; opacity: 0.7;">${dateStr}</div>
                    </td>
                    <td class="history-snippet" title="${escapeHtml(activeTab === 'text' ? item.text : item.filename)}">
                        ${escapeHtml(contentSnippet)}
                    </td>
                    <td>
                        <span class="history-badge ${badgeClass}">${item.prediction}</span>
                        <span style="font-size: 0.72rem; color: var(--text-secondary); margin-left: 0.2rem;">
                            ${(item.confidence * 100).toFixed(0)}%
                        </span>
                    </td>
                    <td class="feedback-status-cell">${feedbackHtml}</td>
                    <td>
                        <button class="btn-delete-log" title="Delete log entry">
                            <i class="fa-solid fa-trash-can"></i>
                        </button>
                    </td>
                `;
                
                tr.querySelector(".btn-delete-log").addEventListener("click", () => deleteModalityLog(item.id));
                historyRows.appendChild(tr);
            });
            
        } catch (error) {
            console.error("Error loading history logs:", error);
        }
    }

    // Delete log item
    async function deleteModalityLog(id) {
        if (!confirm(`Delete this ${activeTab} log entry?`)) return;
        
        let endpoint = `${API_BASE_URL}/history/${id}`;
        if (activeTab === "image") endpoint = `${API_BASE_URL}/history/image/${id}`;
        else if (activeTab === "video") endpoint = `${API_BASE_URL}/history/video/${id}`;
        
        try {
            const response = await fetch(endpoint, { method: "DELETE" });
            if (response.ok) {
                loadModalityHistory();
                refreshDashboard();
            }
        } catch (error) {
            console.error("Error deleting log:", error);
        }
    }

    // Clear all history for active tab
    async function clearModalityHistory() {
        if (!confirm(`Warning: This will permanently delete all logged history for the ${activeTab.toUpperCase()} analyzer. Continue?`)) return;
        
        let endpoint = `${API_BASE_URL}/history/clear`;
        if (activeTab === "image") endpoint = `${API_BASE_URL}/history/image/clear`;
        else if (activeTab === "video") endpoint = `${API_BASE_URL}/history/video/clear`;
        
        try {
            const response = await fetch(endpoint, { method: "POST" });
            if (response.ok) {
                loadModalityHistory();
                refreshDashboard();
            }
        } catch (error) {
            console.error("Error clearing logs:", error);
        }
    }

    // =====================================================================
    // METRICS & DASHBOARD UPDATES
    // =====================================================================
    async function refreshDashboard() {
        try {
            const response = await fetch(`${API_BASE_URL}/metrics`);
            if (!response.ok) throw new Error("Could not load metrics.");
            
            const data = await response.json();
            cachedStats = data;
            
            // Render active model name (for Text)
            if (data.model_metadata) {
                activeModelName.innerHTML = `<i class="fa-solid fa-brain"></i> Active Model: ${data.model_metadata.model_name}`;
                
                // Populate Confusion Matrix (Text partition)
                const cm = data.model_metadata.metrics.confusion_matrix;
                if (cm && cm.length === 2) {
                    document.querySelector("#cm-tn .cm-cell-val").textContent = cm[0][0];
                    document.querySelector("#cm-fp .cm-cell-val").textContent = cm[0][1];
                    document.querySelector("#cm-fn .cm-cell-val").textContent = cm[1][0];
                    document.querySelector("#cm-tp .cm-cell-val").textContent = cm[1][1];
                }
            } else {
                activeModelName.innerHTML = `<i class="fa-solid fa-triangle-exclamation"></i> Model: Untrained`;
            }
            
            renderDashboardStats();
            
        } catch (error) {
            console.error("Error refreshing dashboard:", error);
        }
    }

    // Render stats grid values based on selected tab
    function renderDashboardStats() {
        if (!cachedStats) return;
        
        const db = cachedStats.database_stats;
        
        if (activeTab === "text") {
            const textStats = db.text;
            valTotalScans.textContent = textStats.total_analyzed;
            lblTotalScans.textContent = "Texts Analyzed";
            
            // Model F1 Score
            if (cachedStats.model_metadata) {
                const f1 = cachedStats.model_metadata.metrics.f1_score;
                valSystemAccuracy.textContent = `${(f1 * 100).toFixed(1)}%`;
                lblSystemAccuracy.textContent = "Model F1-Score";
            }
            
            // User Review Accuracy
            const userAcc = textStats.user_feedback_accuracy;
            valUserFeedbackAcc.textContent = userAcc !== null ? `${(userAcc * 100).toFixed(1)}%` : "N/A";
            
        } else if (activeTab === "image") {
            const imgStats = db.image;
            valTotalScans.textContent = imgStats.total_analyzed;
            lblTotalScans.textContent = "Images Analyzed";
            
            valSystemAccuracy.textContent = "ELA Map";
            lblSystemAccuracy.textContent = "Forensic Method";
            
            const userAcc = imgStats.user_feedback_accuracy;
            valUserFeedbackAcc.textContent = userAcc !== null ? `${(userAcc * 100).toFixed(1)}%` : "N/A";
            
        } else if (activeTab === "video") {
            const vidStats = db.video;
            valTotalScans.textContent = vidStats.total_analyzed;
            lblTotalScans.textContent = "Videos Analyzed";
            
            valSystemAccuracy.textContent = "Binary Check";
            lblSystemAccuracy.textContent = "Forensic Method";
            
            const userAcc = vidStats.user_feedback_accuracy;
            valUserFeedbackAcc.textContent = userAcc !== null ? `${(userAcc * 100).toFixed(1)}%` : "N/A";
        }
    }

    // =====================================================================
    // UI HELPERS
    // =====================================================================
    
    // Clear forms when switching or clearing
    function resetActiveModalityForm() {
        if (activeTab === "text") {
            messageInput.value = "";
            websiteUrlInput.value = "";
            charCount.textContent = 0;
            resultsCardText.classList.add("hidden");
        } else if (activeTab === "image") {
            clearImageUpload();
        } else if (activeTab === "video") {
            clearVideoUpload();
        }
        currentRecordId = null;
        scanLoader.classList.add("hidden");
    }

    // Helper to format file sizes
    function formatBytes(bytes, decimals = 2) {
        if (bytes === 0) return '0 Bytes';
        const k = 1024;
        const dm = decimals < 0 ? 0 : decimals;
        const sizes = ['Bytes', 'KB', 'MB', 'GB'];
        const i = Math.floor(Math.log(bytes) / Math.log(k));
        return parseFloat((bytes / Math.pow(k, i)).toFixed(dm)) + ' ' + sizes[i];
    }

    // Capitalize label string
    function capitalizeFirstLetter(string) {
        return string.charAt(0).toUpperCase() + string.slice(1);
    }

    // Prevent XSS tooltips
    function escapeHtml(unsafe) {
        if (!unsafe) return "";
        return unsafe
             .replace(/&/g, "&amp;")
             .replace(/</g, "&lt;")
             .replace(/>/g, "&gt;")
             .replace(/"/g, "&quot;")
             .replace(/'/g, "&#039;");
    }
});
