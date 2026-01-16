@echo off
REM CNews - Development Environment Startup Script
REM Starts frontend dev server and backend API service

chcp 65001 >nul 2>&1
setlocal enabledelayedexpansion

echo ========================================
echo CNews - Development Environment
echo ========================================
echo.

REM Get project root directory
set "ROOT_DIR=%~dp0.."
cd /d "%ROOT_DIR%"

echo [1/4] Killing existing processes on ports 5173 and 8000...

REM Kill process on port 5173 (frontend)
for /f "tokens=5" %%a in ('netstat -ano ^| findstr :5173 ^| findstr LISTENING') do (
    taskkill /PID %%a /F >nul 2>&1
)

REM Kill process on port 8000 (backend)
for /f "tokens=5" %%a in ('netstat -ano ^| findstr :8000 ^| findstr LISTENING') do (
    taskkill /PID %%a /F >nul 2>&1
)

echo Ports cleared.
echo.

echo [2/4] Checking environment...

REM Check Node.js
where node >nul 2>&1
if errorlevel 1 (
    echo Error: Node.js not found, please install Node.js first
    exit /b 1
)

REM Check Python
where python >nul 2>&1
if errorlevel 1 (
    echo Error: Python not found, please install Python first
    exit /b 1
)

echo Node.js: OK
echo Python: OK
echo.

echo [3/4] Starting backend service...
cd backend

REM Check virtual environment
if exist "venv\Scripts\activate.bat" (
    call venv\Scripts\activate.bat
    echo Virtual environment activated
) else (
    echo Warning: No virtual environment found, using system Python
)

REM Start backend in new window with UTF-8 encoding
start "CNews Backend" cmd /k "chcp 65001 >nul && set PYTHONIOENCODING=utf-8 && python main.py"
cd ..

REM Wait for backend to start
echo Waiting for backend to start...
timeout /t 3 >nul

echo [4/4] Starting frontend dev server...
echo.
echo ========================================
echo Frontend: http://localhost:5173
echo Backend:  http://localhost:8000
echo API Docs: http://localhost:8000/docs
echo ========================================
echo.
echo Press Ctrl+C to stop frontend
echo Close the backend window manually
echo.

npm run dev

endlocal
