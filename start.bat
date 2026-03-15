@echo off
title LeadScore AI
echo.
echo  ╔═══════════════════════════════════╗
echo  ║       LeadScore AI  v1.0          ║
echo  ╚═══════════════════════════════════╝
echo.

REM Start FastAPI backend in a new window
echo [1/2] Starting FastAPI backend on http://localhost:8000 ...
start "LeadScore API" cmd /k "cd /d "%~dp0" && python -m uvicorn api.main:app --reload --port 8000"

REM Wait a moment for backend to warm up
timeout /t 4 /nobreak >nul

REM Start Vue frontend in a new window
echo [2/2] Starting Vue frontend on http://localhost:5173 ...
start "LeadScore Frontend" cmd /k "cd /d "%~dp0frontend" && npm run dev"

echo.
echo  ✅  Both servers started!
echo  API docs: http://localhost:8000/docs
echo  App:      http://localhost:5173
echo.
pause
