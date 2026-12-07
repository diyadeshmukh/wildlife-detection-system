@echo off
setlocal EnableExtensions
cd /d "%~dp0"
set "ROOT=%CD%"
title WildlifeWatch Launcher

if not exist "%ROOT%\.venv\Scripts\python.exe" (
  echo ERROR: Python environment not found. Run setup.bat first.
  pause
  exit /b 1
)
if not exist "%ROOT%\frontend\node_modules\vite\bin\vite.js" (
  echo ERROR: Frontend dependencies not found. Run setup.bat first.
  pause
  exit /b 1
)

set "PATH=%ProgramFiles%\nodejs;%ProgramFiles(x86)%\nodejs;%SystemRoot%\System32;%SystemRoot%;%SystemRoot%\System32\Wbem;%PATH%"

echo Starting WildlifeWatch backend and frontend...
start "WildlifeWatch Backend" /D "%ROOT%" cmd /k ""%ROOT%\.venv\Scripts\python.exe" -m uvicorn backend.main:app --host 127.0.0.1 --port 8000"
timeout /t 3 /nobreak >nul
start "WildlifeWatch Frontend" /D "%ROOT%\frontend" cmd /k "node .\node_modules\vite\bin\vite.js --host 127.0.0.1 --port 5173"

echo.
echo Backend:  http://127.0.0.1:8000
echo API docs: http://127.0.0.1:8000/docs
echo Health:   http://127.0.0.1:8000/api/health
echo Frontend: http://127.0.0.1:5173
echo.
echo Wait for both terminal windows to finish starting, then open the frontend URL.
echo To stop the app, press Ctrl+C in both terminal windows.
