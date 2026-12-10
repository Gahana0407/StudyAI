@echo off
title StudyAI - Full-Stack Launcher
echo ============================================================================
echo   StudyAI - AI-Powered Personalized Learning ^& Assessment Platform
echo ============================================================================
echo.

:: 1. Check Python
python --version >nul 2>&1
if errorlevel 1 (
    echo [ERROR] Python is not installed or not on PATH.
    echo Please install Python 3.10+ from https://www.python.org/downloads/
    pause
    exit /b 1
)

:: 2. Check Node.js / npm
npm --version >nul 2>&1
if errorlevel 1 (
    echo [ERROR] Node.js / npm is not installed or not on PATH.
    echo Please install Node.js 18+ from https://nodejs.org/
    pause
    exit /b 1
)

:: 3. Check .env
if not exist ".env" (
    echo [INFO] Creating .env from .env.example (local fallback mode)...
    copy ".env.example" ".env" >nul
    echo [TIP] Edit .env to add your GROQ_API_KEY and optional Firebase config.
    echo.
)

:: 4. Ensure Python virtual environment & packages
if not exist "backend\venv\Scripts\python.exe" (
    echo [SETUP] Creating Python virtual environment...
    python -m venv backend\venv
    if errorlevel 1 (
        echo [ERROR] Failed to create Python virtual environment.
        pause
        exit /b 1
    )
    echo [SETUP] Installing backend dependencies...
    backend\venv\Scripts\pip.exe install -r backend\requirements.txt
    if errorlevel 1 (
        echo [ERROR] Failed to install Python dependencies.
        pause
        exit /b 1
    )
)

:: 5. Ensure frontend node_modules
if not exist "frontend\node_modules" (
    echo [SETUP] Installing frontend dependencies...
    pushd frontend
    call npm install
    if errorlevel 1 (
        popd
        echo [ERROR] Failed to install frontend dependencies.
        pause
        exit /b 1
    )
    popd
)

:: 6. Launch Flask Backend in new window
echo [START] Starting Flask Backend on http://localhost:5000 ...
start "StudyAI Backend (Flask)" cmd /k "cd /d "%~dp0backend" && venv\Scripts\python.exe app.py"

:: 7. Launch React Frontend in new window
echo [START] Starting React Frontend on http://localhost:5173 ...
start "StudyAI Frontend (Vite)" cmd /k "cd /d "%~dp0frontend" && npm run dev"

echo.
echo ============================================================================
echo   StudyAI is starting up!
echo   Frontend UI : http://localhost:5173
echo   Backend API : http://localhost:5000
echo   Health Check: http://localhost:5000/api/health
echo ============================================================================
echo.
pause
