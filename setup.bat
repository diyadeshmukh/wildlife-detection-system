@echo off
setlocal EnableExtensions
cd /d "%~dp0"
title WildlifeWatch - Student Setup
set "ROOT=%CD%"

if not exist "%ROOT%\backend\main.py" (
  echo ERROR: Extract the kit into the WildlifeWatch project root.
  echo The backend and frontend folders must be beside setup.bat.
  pause
  exit /b 1
)
if not exist "%ROOT%\frontend\package.json" (
  echo ERROR: frontend\package.json was not found.
  pause
  exit /b 1
)
if not exist "%ROOT%\frontend\package-lock.json" (
  echo ERROR: frontend\package-lock.json was not found.
  echo The project frontend lockfile is required for npm ci.
  pause
  exit /b 1
)

rem Make Node.js and standard Windows tools visible to npm child processes.
set "PATH=%ProgramFiles%\nodejs;%ProgramFiles(x86)%\nodejs;%SystemRoot%\System32;%SystemRoot%;%SystemRoot%\System32\Wbem;%PATH%"

where node >nul 2>nul
if errorlevel 1 (
  echo ERROR: Node.js was not found.
  echo Install Node.js LTS from https://nodejs.org/ and reopen this window.
  pause
  exit /b 1
)
where npm >nul 2>nul
if errorlevel 1 (
  echo ERROR: npm was not found. Reinstall Node.js LTS.
  pause
  exit /b 1
)

echo.
echo Checking Node.js and npm...
node --version
call npm --version
if errorlevel 1 goto :fail

echo.
echo Checking for Python 3.11...
set "PYTHON_CMD="
where py >nul 2>nul
if not errorlevel 1 (
  py -3.11 --version >nul 2>nul
  if not errorlevel 1 set "PYTHON_CMD=py -3.11"
)

if not defined PYTHON_CMD (
  where python >nul 2>nul
  if not errorlevel 1 (
    python -c "import sys; raise SystemExit(0 if sys.version_info[:2] == (3,11) else 1)" >nul 2>nul
    if not errorlevel 1 set "PYTHON_CMD=python"
  )
)

if not defined PYTHON_CMD (
  echo ERROR: Python 3.11 was not found.
  echo Install Python 3.11 64-bit from https://www.python.org/downloads/
  echo During installation, enable "Add Python to PATH".
  pause
  exit /b 1
)

%PYTHON_CMD% --version

if exist "%ROOT%\.venv\Scripts\python.exe" (
  echo.
  echo Found an existing .venv. Checking its Python version...
  "%ROOT%\.venv\Scripts\python.exe" -c "import sys; raise SystemExit(0 if sys.version_info[:2] == (3,11) else 1)"
  if errorlevel 1 (
    echo ERROR: The existing .venv is not using Python 3.11.
    echo This setup will not delete or replace it automatically.
    echo Rename or remove that .venv only if you are sure it is not needed,
    echo then run setup.bat again.
    pause
    exit /b 1
  )
  echo Reusing the existing Python 3.11 .venv.
) else (
  echo.
  echo Creating the project's .venv with Python 3.11...
  %PYTHON_CMD% -m venv "%ROOT%\.venv"
  if errorlevel 1 goto :fail
)

echo.
echo Upgrading pip...
"%ROOT%\.venv\Scripts\python.exe" -m pip install --upgrade pip
if errorlevel 1 goto :fail

echo.
echo Installing backend requirements. This may take several minutes...
"%ROOT%\.venv\Scripts\python.exe" -m pip install -r "%ROOT%\backend\requirements.txt"
if errorlevel 1 goto :fail

echo.
echo Installing frontend dependencies from package-lock.json...
pushd "%ROOT%\frontend"
call npm ci
if errorlevel 1 (
  popd
  goto :fail
)

echo.
echo Building the frontend...
call npm run build
set "BUILD_RESULT=%ERRORLEVEL%"
popd
if not "%BUILD_RESULT%"=="0" goto :fail

echo.
echo Checking backend imports...
"%ROOT%\.venv\Scripts\python.exe" -c "import fastapi, uvicorn, cv2, numpy, torch, megadetector, speciesnet; print('Backend imports OK')"
if errorlevel 1 goto :fail

echo.
echo ==========================================================
echo SETUP COMPLETED
echo Double-click start.bat to launch WildlifeWatch.
echo First model startup may download model weights and needs internet.
echo ==========================================================
pause
exit /b 0

:fail
echo.
echo SETUP FAILED. Read the error above.
echo Correct the reported issue and run setup.bat again.
pause
exit /b 1
