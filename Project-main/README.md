# 🏭 Label Verification System (LVS)
### P&G Baddi Plant — Pantene Haircare Line

> **Automated, vision-based label print quality inspection.**  
> Verifies printed labels against approved digital artwork. Detects text errors, missing barcodes, dimension deviations, misalignment, and printing artifacts. Provides instant Pass/Fail verdicts with full inspection logs.

---

## 📋 Table of Contents

1. [Project Overview](#1-project-overview)
2. [System Architecture](#2-system-architecture)
3. [Software Requirements](#3-software-requirements)
4. [Hardware Requirements](#4-hardware-requirements)
5. [Installation — Step by Step](#5-installation--step-by-step)
6. [Running the Application](#6-running-the-application)
7. [Using the Application](#7-using-the-application)
8. [Configuration Guide](#8-configuration-guide)
9. [Folder Watcher (Auto-Mode)](#9-folder-watcher-auto-mode)
10. [Running Tests](#10-running-tests)
11. [Deployment Guide](#11-deployment-guide)
12. [Project Structure](#12-project-structure)
13. [Verification Checks Explained](#13-verification-checks-explained)
14. [Troubleshooting](#14-troubleshooting)
15. [Future Roadmap](#15-future-roadmap)

---

## 1. Project Overview

The Label Verification System (LVS) is a Python-based prototype application developed for the P&G Baddi manufacturing plant to automate the quality inspection of Pantene Silky Smooth shampoo bottle labels.

### What it does

| Check | Method | Spec |
|---|---|---|
| **OCR Text Verification** | EasyOCR | Confirms PANTENE, HAIR SCIENCE, SILKY SMOOTH, PRO-V, VITAMIN E, SHAMPOO are present |
| **Barcode / 2D Matrix** | pyzbar | Detects ECC200 12×12 data matrix, validates quiet zone (6mm) and contrast |
| **Dimension Validation** | OpenCV contours | Verifies 83.8 × 160mm label size within ±0.5mm tolerance |
| **Alignment & Registration** | ORB feature matching | Detects shift/rotation vs artwork; max allowed ±1.0mm |
| **Artifact Detection** | Pixel diff + contours | Catches smears, voids, color inconsistencies; threshold 2% |
| **GCAS Version Check** | Informational only | Logs GCAS version (21462926 / 21571042) — does **not** affect pass/fail |

### Pass/Fail Logic

```
PASS = All 5 critical checks pass
FAIL = Any 1 of the 5 critical checks fails
GCAS mismatch = Logged for traceability only (never blocks release)
```

---

## 2. System Architecture

```
lvs_project/
│
├── app.py                  ← Streamlit UI (main entry point)
├── watcher.py              ← Folder watcher for automated scanning
├── requirements.txt        ← Python dependencies
├── Dockerfile              ← Docker container definition
├── docker-compose.yml      ← Docker Compose orchestration
├── start.bat               ← One-click launcher (Windows)
├── start.sh                ← One-click launcher (Linux/macOS)
│
├── core/                   ← Verification engine modules
│   ├── ocr_check.py        ← EasyOCR text verification
│   ├── barcode_check.py    ← pyzbar 2D matrix detection
│   ├── dimension_check.py  ← OpenCV dimension validation
│   ├── alignment_check.py  ← ORB feature matching alignment
│   └── artifact_check.py   ← Pixel diff artifact detection
│
├── config/
│   ├── settings.json       ← All configurable parameters
│   └── loader.py           ← Config loader with defaults
│
├── utils/
│   ├── image_utils.py      ← Image loading, preprocessing, diff overlay
│   └── report.py           ← JSON + CSV report generation
│
├── reports/output/         ← Auto-generated inspection reports
├── sample_data/
│   ├── artwork/            ← Place approved artwork reference images here
│   ├── input/              ← Drop new scans here (watcher.py monitors)
│   └── processed/          ← Verified scans moved here automatically
│
├── tests/
│   └── test_checks.py      ← Unit tests for all check modules
│
└── .streamlit/
    └── config.toml         ← Streamlit theme and server settings
```

---

## 3. Software Requirements

### Operating System
- ✅ **Windows 10 / 11** (recommended for plant deployment)
- ✅ **Ubuntu 20.04 / 22.04 LTS**
- ✅ **macOS 12+**

### Python
- **Python 3.9, 3.10, or 3.11** (3.11 recommended)
- Download: https://www.python.org/downloads/

### Core Python Libraries

| Library | Version | Purpose |
|---|---|---|
| `streamlit` | ≥ 1.32 | Web UI framework |
| `opencv-python` | ≥ 4.9 | Image processing, contour detection, feature matching |
| `numpy` | ≥ 1.26 | Numerical operations |
| `Pillow` | ≥ 10.2 | Image loading and format conversion |
| `easyocr` | ≥ 1.7.1 | OCR text recognition (EasyOCR) |
| `pyzbar` | ≥ 0.1.9 | Barcode and 2D data matrix decoding |
| `watchdog` | ≥ 4.0 | Folder monitoring for automated scan triggering |

### System-Level Dependencies (Linux only)

```bash
sudo apt-get install -y libzbar0 libzbar-dev libgl1-mesa-glx libglib2.0-0
```

> **Windows note:** `pyzbar` on Windows requires the ZBar DLL. It is included automatically when you install `pyzbar` via pip. If you encounter errors, download the ZBar binary from https://sourceforge.net/projects/zbar/ and add it to your system PATH.

### Optional

| Tool | Purpose |
|---|---|
| Docker Desktop | Containerized deployment |
| Git | Version control |
| CUDA-capable GPU | Faster EasyOCR inference (not required) |

---

## 4. Hardware Requirements

| Component | Minimum | Recommended |
|---|---|---|
| CPU | Intel Core i5 (4 cores) | Intel Core i7/i9 (8+ cores) |
| RAM | 8 GB | 16 GB |
| Storage | 10 GB free | 50 GB SSD |
| Display | 1280×720 | 1920×1080 |
| Scanner | Any USB flatbed scanner (300 DPI) | Industrial scanner at 300–600 DPI |
| Network | Not required (local prototype) | LAN for multi-user deployment |
| GPU | Not required | NVIDIA GPU with CUDA (speeds OCR 5–10×) |

> **Note:** EasyOCR downloads model files (~100 MB) on first run. Ensure internet access for initial setup, or pre-download models for air-gapped plants.

---

## 5. Installation — Step by Step

### Step 1 — Install Python

1. Go to https://www.python.org/downloads/
2. Download **Python 3.11.x** for your OS
3. Run the installer
4. ✅ **Check "Add Python to PATH"** during installation (Windows)
5. Verify installation:
   ```bash
   python --version
   # Should print: Python 3.11.x
   ```

### Step 2 — Download / Extract the Project

If you received a ZIP file:
```
1. Right-click lvs_project.zip → Extract All
2. Extract to: C:\LVS\ (Windows) or ~/lvs/ (Linux/Mac)
3. Open a terminal / Command Prompt in the extracted folder
```

If using Git:
```bash
git clone <repository-url> lvs_project
cd lvs_project
```

### Step 3 — Create a Virtual Environment (Recommended)

**Windows:**
```cmd
cd C:\LVS\lvs_project
python -m venv venv
venv\Scripts\activate
```

**Linux / macOS:**
```bash
cd ~/lvs/lvs_project
python3 -m venv venv
source venv/bin/activate
```

You should see `(venv)` at the start of your terminal prompt.

### Step 4 — Install System Dependencies (Linux only)

```bash
sudo apt-get update
sudo apt-get install -y \
    libzbar0 \
    libzbar-dev \
    libgl1-mesa-glx \
    libglib2.0-0 \
    libsm6 \
    libxext6 \
    libxrender-dev
```

### Step 5 — Install Python Dependencies

With your virtual environment activated:

```bash
pip install --upgrade pip
pip install -r requirements.txt
```

This will install all required libraries. **EasyOCR will download its language models (~100 MB) on the first run** — ensure you have internet access.

Expected output (truncated):
```
Collecting streamlit>=1.32.0
Collecting opencv-python>=4.9.0
Collecting easyocr>=1.7.1
...
Successfully installed streamlit-1.35.0 opencv-python-4.10.0 easyocr-1.7.1 pyzbar-0.1.9 ...
```

### Step 6 — Verify Installation

```bash
python -c "import streamlit, cv2, easyocr, pyzbar; print('All dependencies OK')"
```

Expected: `All dependencies OK`

---

## 6. Running the Application

### Option A — One-Click Launcher (Easiest)

**Windows:**
```
Double-click start.bat
```

**Linux / macOS:**
```bash
chmod +x start.sh
./start.sh
```

### Option B — Manual Start

With virtual environment activated:
```bash
streamlit run app.py
```

### Accessing the UI

After starting, open your browser and go to:
```
http://localhost:8501
```

The application opens automatically in your default browser in most cases.

To access from another machine on the same network:
```
http://<your-machine-IP>:8501
```

Find your IP:
- Windows: `ipconfig` → look for IPv4 Address
- Linux: `ip addr show` or `hostname -I`

### Stopping the Application

Press `Ctrl + C` in the terminal window.

---

## 7. Using the Application

### Step-by-Step Inspection Workflow

**1. Upload Artwork (Reference)**
- Click **"Upload approved artwork image"** in the left panel
- Select the approved digital artwork file (JPG, PNG, TIFF)
- This is the reference against which the physical label will be compared
- Example: `ILST-00116375.002_artwork.jpg`

**2. Upload Scanned Label**
- Click **"Upload scanned label image"** in the right panel
- Select the scanned image of the physical printed label
- Example: `bottle_scan_batch001.jpg`

**3. Enter Batch Metadata (Optional)**
- Expand the **"Batch Metadata"** section
- Enter Batch ID, Operator ID, and Shift
- This information is saved in the inspection report

**4. Run Verification**
- Click the green **"▶ Run Verification"** button
- The system runs all 5 checks sequentially
- Takes approximately 10–30 seconds depending on image size and hardware

**5. View Results**
- A **green banner** = PASSED — safe to release batch
- A **red banner** = FAILED — hold batch for review
- Each check shows its individual result with details

**6. Review Visual Diff**
- Switch to the **"Results & Diff"** tab
- See the side-by-side comparison and difference overlay
- Red regions in the overlay indicate detected discrepancies

**7. Download Report**
- Click **"⬇️ Download JSON Report"** to save the inspection record
- CSV summary is automatically appended to `reports/output/inspection_log.csv`

### Sidebar Controls

| Control | Description |
|---|---|
| Check toggles | Enable/disable individual verification modules |
| Session stats | Live count of total / passed / failed inspections |
| Reset Session | Clear all session stats and history |

---

## 8. Configuration Guide

All parameters are stored in `config/settings.json`. Edit this file to customize for different products or tolerance requirements.

### Key Parameters

```json
{
  "product": {
    "name": "Pantene Silky Smooth 750ml",
    "valid_gcas": ["21462926", "21571042"],
    "illustration_ref": "ILST-00116375.002"
  },
  "dimensions": {
    "width_mm": 83.8,
    "height_mm": 160.0,
    "tolerance_mm": 0.5,
    "bleed_mm": 2.0,
    "copy_margin_mm": 2.0,
    "corner_radius_mm": 2.0
  },
  "ocr": {
    "min_confidence": 0.85,
    "required_texts": [
      "PANTENE", "HAIR SCIENCE", "SILKY SMOOTH",
      "PRO-V", "VITAMIN E", "SHAMPOO"
    ]
  },
  "barcode": {
    "quiet_zone_mm": 6.0,
    "min_contrast": 0.6
  },
  "alignment": {
    "max_shift_mm": 1.0,
    "min_match_points": 10
  },
  "artifact": {
    "pixel_diff_threshold_pct": 2.0,
    "min_contour_area_px": 50
  }
}
```

### Changing for a Different SKU

1. Open `config/settings.json`
2. Update `product.name`, `product.valid_gcas`, `dimensions`, and `ocr.required_texts`
3. Save the file
4. Restart the Streamlit app

---

## 9. Folder Watcher (Auto-Mode)

The folder watcher enables **fully automated verification** — scan a label, save it to a folder, and the system verifies it automatically without any manual UI interaction.

### Setup

1. Place your approved artwork in `sample_data/artwork/`:
   ```
   sample_data/artwork/reference_pantene_silky_smooth.jpg
   ```

2. Start the watcher:
   ```bash
   # Activate venv first
   python watcher.py --artwork sample_data/artwork/reference_pantene_silky_smooth.jpg
   ```

3. The watcher now monitors `sample_data/input/`

4. Drop any scanned label image into `sample_data/input/`

5. The system automatically:
   - Runs all 5 verification checks
   - Prints pass/fail verdict to the terminal
   - Saves a timestamped report to `reports/output/`
   - Moves the processed scan to `sample_data/processed/`

### Custom Paths

```bash
python watcher.py \
  --artwork "C:\Artwork\approved_v2.jpg" \
  --watch_dir "C:\LVS\scans_in" \
  --processed_dir "C:\LVS\scans_done"
```

### Running Watcher as a Background Service (Windows)

Create a scheduled task or use NSSM (Non-Sucking Service Manager):
```cmd
nssm install LVS_Watcher "C:\LVS\venv\Scripts\python.exe" "C:\LVS\lvs_project\watcher.py --artwork C:\LVS\artwork\ref.jpg"
nssm start LVS_Watcher
```

---

## 10. Running Tests

The test suite validates all core check modules using synthetic images.

```bash
# Activate venv
source venv/bin/activate   # Linux/Mac
venv\Scripts\activate      # Windows

# Run all tests
python tests/test_checks.py

# Or with pytest (for detailed output)
pip install pytest
pytest tests/ -v
```

Expected output:
```
🧪 Running LVS Test Suite

▶ test_config_loads
  ✅ config_loads: product=Pantene Silky Smooth 750ml
▶ test_dimension_check_pass
  ✅ dimension_pass: 83.8×160.0mm — within ±0.5mm tolerance
▶ test_alignment_check_identical
  ✅ alignment_identical: shift=0.0mm
▶ test_artifact_check_identical
  ✅ artifact_identical: diff=0.0%
...
==================================================
Results: 7 passed, 0 failed
```

---

## 11. Deployment Guide

### Option 1 — Local Machine (Plant Laptop/PC)

This is the recommended approach for the initial single-plant prototype.

```
1. Follow Installation steps 1–6 above
2. Run: streamlit run app.py
3. Access at: http://localhost:8501
4. Create a desktop shortcut to start.bat (Windows)
```

To auto-start on Windows login:
```
1. Press Win + R → type "shell:startup" → Enter
2. Copy start.bat shortcut into the Startup folder
```

### Option 2 — Local Network Server (Multi-User)

Deploy on a dedicated plant server so multiple operators can access via browser.

```bash
# On the server machine
streamlit run app.py --server.port 8501 --server.address 0.0.0.0
```

Operators access via: `http://<server-IP>:8501`

**Firewall rule (Windows Server):**
```cmd
netsh advfirewall firewall add rule name="LVS_Streamlit" dir=in action=allow protocol=TCP localport=8501
```

**Firewall rule (Linux):**
```bash
sudo ufw allow 8501/tcp
```

### Option 3 — Docker Container (Recommended for Server)

Docker ensures a consistent, isolated environment with no dependency conflicts.

**Prerequisites:**
- Install Docker Desktop: https://docs.docker.com/get-docker/

**Step 1 — Build the Docker image:**
```bash
cd lvs_project
docker build -t lvs:latest .
```

**Step 2 — Run with Docker Compose:**
```bash
docker-compose up -d
```

**Step 3 — Access the application:**
```
http://localhost:8501
```
or from another machine:
```
http://<server-IP>:8501
```

**Step 4 — View logs:**
```bash
docker-compose logs -f
```

**Step 5 — Stop:**
```bash
docker-compose down
```

**To update after code changes:**
```bash
docker-compose down
docker build -t lvs:latest .
docker-compose up -d
```

### Option 4 — Streamlit Community Cloud (Internet Deployment)

For remote access without VPN:

1. Push project to a GitHub repository (remove any confidential data first)
2. Go to https://share.streamlit.io
3. Connect your GitHub repo
4. Set main file as `app.py`
5. App is deployed at a public URL

> ⚠️ Not recommended for production P&G data — use only for demos.

---

## 12. Project Structure

```
lvs_project/
│
├── 📄 app.py                    Main Streamlit UI application
├── 📄 watcher.py                Folder watcher for automated mode
├── 📄 requirements.txt          Python package dependencies
├── 📄 Dockerfile                Docker container build definition
├── 📄 docker-compose.yml        Docker Compose multi-service config
├── 📄 start.bat                 Windows one-click launcher
├── 📄 start.sh                  Linux/macOS one-click launcher
├── 📄 .gitignore                Git ignore rules
│
├── 📁 core/                     Verification engine
│   ├── __init__.py
│   ├── ocr_check.py             OCR text verification (EasyOCR)
│   ├── barcode_check.py         Barcode/2D matrix detection (pyzbar)
│   ├── dimension_check.py       Dimension validation (OpenCV)
│   ├── alignment_check.py       Alignment check (ORB + homography)
│   └── artifact_check.py        Artifact detection (pixel diff)
│
├── 📁 config/
│   ├── __init__.py
│   ├── settings.json            ← EDIT THIS to change parameters
│   └── loader.py                Config loader with fallback defaults
│
├── 📁 utils/
│   ├── __init__.py
│   ├── image_utils.py           Image loading, preprocessing, diff overlay
│   └── report.py                JSON + CSV report generation
│
├── 📁 reports/
│   └── output/                  Auto-generated inspection reports saved here
│
├── 📁 sample_data/
│   ├── artwork/                 ← Place artwork reference images here
│   ├── input/                   ← Drop scans here for watcher.py
│   └── processed/               ← Verified scans moved here automatically
│
├── 📁 tests/
│   └── test_checks.py           Unit tests for all core modules
│
└── 📁 .streamlit/
    └── config.toml              Streamlit theme (P&G green) and server config
```

---

## 13. Verification Checks Explained

### 1. OCR Text Verification
- **Library:** EasyOCR (falls back to Tesseract if unavailable)
- **What it checks:** All required text strings are present on the scanned label
- **Required texts:** PANTENE, HAIR SCIENCE, SILKY SMOOTH, PRO-V, VITAMIN E, SHAMPOO
- **Confidence threshold:** 85% — detections below this are ignored
- **Result:** PASS if all required texts found; FAIL if any are missing

### 2. Barcode / 2D Matrix Detection
- **Library:** pyzbar
- **Spec:** ECC200 Data Matrix, 12×12 dots, 6mm quiet zone, printed at 100% ink
- **What it checks:** Code presence, quiet zone margin, ink contrast vs background
- **Result:** PASS if code found with adequate quiet zone and contrast

### 3. Dimension Validation
- **Library:** OpenCV (Canny edge detection + contour bounding box)
- **Spec:** 83.8 mm wide × 160 mm tall, ±0.5 mm tolerance, R2 corner radius
- **Method:** Detects label border contour, measures pixel dimensions, converts to mm using artwork as scale reference
- **Result:** PASS if both width and height are within tolerance

### 4. Alignment & Registration
- **Library:** OpenCV ORB feature detector + BFMatcher + RANSAC homography
- **Spec:** Maximum shift ±1.0 mm from artwork registration
- **Method:** Matches keypoints between artwork and scan, estimates homography matrix, extracts translation (Δx, Δy) and rotation
- **Result:** PASS if total displacement ≤ 1.0 mm

### 5. Artifact Detection
- **Library:** OpenCV (absdiff + morphological cleanup + contour analysis)
- **Spec:** ≤ 2% of pixels may differ from artwork
- **What it catches:** Smears, ink voids, color shifts, registration marks bleeding, dust/scratches
- **Result:** PASS if pixel difference percentage ≤ threshold

### 6. GCAS Version Check (Informational Only)
- **Purpose:** Audit traceability — logs which GCAS version is on the scanned label
- **Valid versions:** 21462926, 21571042 (both accepted for this SKU)
- **Impact on verdict:** NONE — always logs "INFO", never causes FAIL

---

## 14. Troubleshooting

### "streamlit: command not found"
```bash
# Ensure venv is activated
source venv/bin/activate  # Linux/Mac
venv\Scripts\activate     # Windows

# Or run via python module
python -m streamlit run app.py
```

### "No module named 'cv2'"
```bash
pip install opencv-python
```

### "No module named 'pyzbar'" or "DLL not found" (Windows)
```bash
pip install pyzbar
# If DLL error persists on Windows:
# 1. Download zbar: https://sourceforge.net/projects/zbar/
# 2. Add zbar's bin/ to System PATH
```

### EasyOCR model download fails (air-gapped network)
```bash
# On a machine WITH internet, run:
python -c "import easyocr; easyocr.Reader(['en'])"
# This downloads models to ~/.EasyOCR/model/
# Copy ~/.EasyOCR/ folder to the same path on the plant machine
```

### App runs but OCR always fails
- Increase image resolution (scan at 300 DPI minimum)
- Lower `ocr.min_confidence` in `config/settings.json` (try 0.70)
- Ensure label image is well-lit with no shadows

### Dimension check always fails
- Both artwork and scan must show the full label boundary
- Ensure artwork image has a clear border/background contrast
- Crop out non-label background before uploading

### Browser shows "This site can't be reached"
```bash
# Check Streamlit is running
streamlit run app.py

# If using a server, ensure port 8501 is open
# Windows: check Windows Firewall
# Linux: sudo ufw allow 8501/tcp
```

### Docker container exits immediately
```bash
docker-compose logs lvs
# Common cause: missing system library
# Rebuild: docker-compose down && docker build -t lvs:latest . && docker-compose up -d
```

---

## 15. Future Roadmap

| Phase | Feature | Status |
|---|---|---|
| Phase 1 | Local prototype — single operator, single plant | ✅ Complete |
| Phase 2 | Batch processing — verify 10+ scans in one run | 🔜 Planned |
| Phase 3 | Integration with P&G Artwork Factory (Power Automate) | 🔜 Planned |
| Phase 4 | Scanner hardware integration (trigger scan from LVS UI) | 🔜 Planned |
| Phase 5 | Cross-plant rollout — Baddi + Taicang (China) | 🔜 Planned |
| Phase 6 | Cloud deployment — Azure / AWS with multi-plant dashboard | 🔜 Planned |
| Phase 7 | Real-time inline camera verification on production line | 🔜 Planned |

---

## 📞 Support

| Contact | Details |
|---|---|
| **System built for** | P&G Baddi Plant — Pantene Haircare Line |
| **Illustration Ref** | ILST-00116375.002 |
| **Product** | LBF PTN BADDI Column 750ml BO |
| **Valid GCAS** | 21462926, 21571042 |

---

*Label Verification System v1.0.0 — P&G Baddi Plant*  
*Confidential — Procter & Gamble Internal Use Only*
