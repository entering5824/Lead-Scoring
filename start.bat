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

REM Start Analyst (existing) Vue frontend in a new window
echo [2/3] Starting Analyst app on http://localhost:5173 ...
start "LeadScore Analyst" cmd /k "cd /d "%~dp0frontend" && npm run dev"

REM Start Collector (new) Vue frontend in a new window
echo [3/3] Starting Collector app on http://localhost:5174 ...
start "LeadScore Collector" cmd /k "cd /d "%~dp0collector" && npm run dev"

echo.
echo  ✅  All servers started!
echo  API docs: http://localhost:8000/docs
echo  Analyst:  http://localhost:5173
echo  Collector:http://localhost:5174
echo.
pause
