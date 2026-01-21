@echo off
REM Smart Resume Coach - Quick Start Script for Windows

echo.
echo ===============================================
echo   Smart Resume Coach - Setup & Launch
echo ===============================================
echo.

REM Check if Python is installed
python --version >nul 2>&1
if errorlevel 1 (
    echo ERROR: Python is not installed or not in PATH
    echo Please install Python 3.10+ from https://www.python.org
    pause
    exit /b 1
)

echo [1/5] Python found: 
python --version

REM Check if venv exists
if not exist "venv\" (
    echo [2/5] Creating virtual environment...
    python -m venv venv
    if errorlevel 1 (
        echo ERROR: Failed to create virtual environment
        pause
        exit /b 1
    )
    echo Virtual environment created successfully
) else (
    echo [2/5] Virtual environment already exists
)

REM Activate venv
echo [3/5] Activating virtual environment...
call venv\Scripts\activate.bat
if errorlevel 1 (
    echo ERROR: Failed to activate virtual environment
    pause
    exit /b 1
)

REM Install dependencies
echo [4/5] Installing dependencies...
pip install -q -r requirements.txt
if errorlevel 1 (
    echo ERROR: Failed to install dependencies
    echo Try running: pip install -r requirements.txt
    pause
    exit /b 1
)
echo Dependencies installed

REM Check .env file
if not exist ".env" (
    echo [5/5] Creating .env file from example...
    copy .env.example .env >nul
    echo.
    echo WARNING: .env file created, but you need to add your API key!
    echo Please edit .env and add your Google Gemini API key:
    echo   GOOGLE_API_KEY=your_api_key_here
    echo.
    echo Get a free API key at: https://aistudio.google.com
    echo.
    pause
) else (
    echo [5/5] .env file exists
)

REM Create logs directory
if not exist "logs\" (
    mkdir logs >nul
)

REM Launch Streamlit
echo.
echo ===============================================
echo   Launching Smart Resume Coach...
echo ===============================================
echo.
echo Opening: http://localhost:8501
echo Press Ctrl+C to stop the server
echo.

streamlit run app.py
