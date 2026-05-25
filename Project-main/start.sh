#!/usr/bin/env bash
# ============================================================
#  Label Verification System (LVS) — P&G Baddi Plant
#  Shell launcher for Linux / macOS
# ============================================================

set -e

echo "============================================================"
echo " Label Verification System (LVS) — P&G Baddi Plant"
echo "============================================================"
echo ""

# Check Python
if ! command -v python3 &>/dev/null; then
    echo "ERROR: python3 not found. Install Python 3.9+ first."
    exit 1
fi

PYTHON=$(command -v python3)
echo "Using Python: $($PYTHON --version)"

# Create virtualenv if not present
if [ ! -d "venv" ]; then
    echo "Creating virtual environment..."
    $PYTHON -m venv venv
fi

# Activate venv
source venv/bin/activate

# Install / upgrade deps
echo "Checking dependencies..."
pip install -q --upgrade pip
pip install -q -r requirements.txt

echo ""
echo "Starting LVS... Open: http://localhost:8501"
echo "Press Ctrl+C to stop."
echo ""

streamlit run app.py
