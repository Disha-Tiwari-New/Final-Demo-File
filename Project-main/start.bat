@echo off
echo ============================================================
echo  Label Verification System (LVS) — P^&G Baddi Plant
echo ============================================================
echo.

REM Check Python is installed
python --version >nul 2>&1
if %errorlevel% neq 0 (
    echo ERROR: Python not found. Please install Python 3.9+ and add to PATH.
    pause
    exit /b 1
)

REM Install dependencies if not already done
if not exist ".deps_installed" (
    echo Installing dependencies...
    pip install -r requirements.txt
    if %errorlevel% neq 0 (
        echo ERROR: Dependency installation failed.
        pause
        exit /b 1
    )
    echo. > .deps_installed
    echo Dependencies installed successfully.
)

echo Starting LVS application...
echo Open your browser at: http://localhost:8501
echo Press Ctrl+C to stop.
echo.

streamlit run app.py

pause
