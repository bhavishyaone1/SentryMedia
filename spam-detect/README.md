# SentryMedia - Multi-Modality Forensic Verification Platform

SentryMedia is a production-grade, responsive forensic verification web application designed to analyze the authenticity of digital content. It covers three key modalities:

1. **Text Scanner**: Classifies SMS messages or articles as **Spam** (unsolicited commercial/scam) or **Ham** (safe, legitimate) using machine learning.
2. **Image Forensics**: Performs **Error Level Analysis (ELA)** to detect edited/tampered image regions and parses embedded EXIF metadata.
3. **Video Forensics**: Inspects video container structures (atoms) in binary format to scan for digital editing signatures (from Adobe Premiere, Final Cut, CapCut, etc.).

---

## 🌟 Core Features

- **Pill Tab Navigation**: Sleek, light-themed tab switcher between Text, Image, and Video analyzers.
- **Visual Scan Simulator**: Micro-animations and pulsing rings simulating active file parsing and extraction.
- **Model Explainability (Text)**: Hoverable color-coded text highlighting based on Logistic Regression coefficients:
  - 🔴 **Red Highlights**: Push prediction towards Spam (e.g. *free*, *claim*, *win*).
  - 🟢 **Green Highlights**: Push prediction towards Ham/Safe (e.g. *lunch*, *homework*, *meeting*).
- **Interactive ELA Visualizer (Image)**: Compares the uploaded image side-by-side with its Error Level Analysis map. Brighter pixels identify segments resaved at different compression levels, signaling localized image tampering.
- **Container Signature Detection (Video)**: Performs binary atom parsing to find traces of editing tools (Adobe Premiere, CapCut, Apple Final Cut, FFmpeg, etc.) without requiring heavy video-decoding dependencies.
- **SQLite History Logging**: Logs analysis history, confidence scores, and timestamps in a local SQLite database.
- **Feedback & Dashboard Loops**: Users can flag correct/incorrect predictions to update a live "User Feedback Accuracy" metric on the performance dashboard.

---

## ⚙️ Technology Stack

- **ML & Mathematics**: Python, Scikit-Learn, Pandas, NumPy, Joblib, NLTK
- **Forensics Core**: Pillow (PIL), Binary parsing algorithms
- **Database**: SQLite3
- **Backend API**: FastAPI (Uvicorn, Pydantic, python-multipart)
- **Frontend UI**: Semantic HTML5, Vanilla CSS3 (Custom light-theme), Vanilla JS (ES6)

---

## 📁 Directory Structure

```text
spam-detect/
│
├── backend/
│   ├── app.py             # FastAPI API router (Text/Image/Video prediction routes & static files)
│   ├── database.py        # SQLite logger, feedback collector, and dashboard statistics engine
│   ├── forensics.py       # Pillow Error Level Analysis (ELA) & binary video signature scanner
│   └── requirements.txt   # Python dependencies (FastAPI, scikit-learn, Pillow, nltk, etc.)
│
├── data/                  # Auto-generated; holds downloads, database, and uploads
│   ├── ela/               # Generated ELA forensic maps served to the web UI
│   ├── uploads/           # Temp storage for processing image and video uploads
│   └── spam_history.db    # SQLite database file
│
├── frontend/
│   ├── index.html         # Web application skeletal layout
│   ├── style.css          # Styling (custom light theme colors, drag-dropzones, metadata tables)
│   └── app.js             # Tab router, file uploaders, ELA renderer, and dashboard logger
│
├── models/                # Saved classifier models
│   ├── metadata.json      # Offline test set performance metrics (F1-score, Confusion Matrix)
│   ├── coefficients.json  # Feature importance coefficient weights for text explainability
│   └── spam_detector_pipeline.joblib # Serialized TF-IDF + Logistic Regression pipeline
│
├── train.py               # Dataset downloader, preprocessor, model comparisons, and pipeline saver
├── run.py                 # Runner entrypoint (performs auto-check, training, and launches server)
├── .gitignore             # Git ignore file
└── README.md              # Documentation
```

---

## 🔬 Forensics Methodologies

### 1. Error Level Analysis (ELA) for Images
JPEG images use lossy compression. When saved, the entire grid compresses uniformly. If we modify a portion of an image (e.g. paste a new object), that portion's compression grid is offset from the rest. 
SentryMedia resaves the uploaded image at 90% quality and calculates the absolute pixel-by-pixel difference with the original. Modifying software traces and copy-paste edits stand out as bright clusters in the black ELA contrast map.

### 2. Video container analysis
Video files (.mp4, .mov) are composed of hierarchy container blocks called "atoms" or "boxes" (`ftyp`, `moov`, `mdat`). Video recorders (like iPhones or Sony cameras) write these atoms in standard sequences.
If a video is edited in CapCut, Adobe Premiere, or converted via FFmpeg, these encoders restructure the atoms and insert signature keywords (e.g., `CapCut`, `Premiere`, `Lavf`). SentryMedia opens the container stream and scans for these signatures to verify if the file is a camera original or exported edit.

---

## 🚀 Installation & Launch

### Quick Launch (Recommended)
Simply run the root helper script. It will verify dependencies, train the text model on the UCI Spam dataset, download required resources, and launch the server:

```bash
python run.py
```

Once running, navigate to:
👉 **[http://localhost:8000](http://localhost:8000)**

Explore the API documentation at:
👉 **[http://localhost:8000/docs](http://localhost:8000/docs)**
