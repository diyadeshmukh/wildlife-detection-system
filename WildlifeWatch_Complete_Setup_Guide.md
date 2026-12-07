# WildlifeWatch — Complete Windows Setup and Command Guide

This guide separates **your existing development laptop** from a **fresh student laptop**. Do not create another environment on your development laptop just to follow the student instructions.

Project root means the folder containing `backend`, `frontend`, `README.md`, `setup.bat`, and `start.bat`.

---

# A. Your existing development laptop

Your current working environment is `.student-test-venv`. Keep it. Do not create `.venv`, `.student-python-venv`, or another environment for this procedure.

## A1. Open PowerShell in the project root

```powershell
cd "C:\Users\91940\leopard-detection-system"
```

Check the project folders and files:

```powershell
Test-Path .\backend\main.py
Test-Path .\backend\requirements.txt
Test-Path .\frontend\package.json
Test-Path .\frontend\package-lock.json
Test-Path .\.student-test-venv\Scripts\python.exe
```

Each command should return `True`.

## A2. Activate and verify the existing environment

```powershell
.\.student-test-venv\Scripts\Activate.ps1
python --version
python -c "import sys; print(sys.executable)"
```

Expected Python version is 3.10.22 in the existing test environment. This is an existing development environment, not the Python version specified for fresh student installations.

Check key backend imports without reinstalling packages:

```powershell
python -c "import fastapi, uvicorn, cv2, numpy, torch, megadetector, speciesnet; print('Backend imports OK')"
```

If this succeeds, do not reinstall backend requirements unnecessarily.

## A3. Check Node.js and npm

```powershell
node --version
npm --version
where.exe node
where.exe npm
```

If `npm` child processes report that `node` cannot be found, repair PATH for the current PowerShell session:

```powershell
$nodeDir = "C:\Program Files\nodejs"
$requiredPaths = @(
    $nodeDir
    "$env:SystemRoot\System32"
    "$env:SystemRoot"
    "$env:SystemRoot\System32\Wbem"
)
$env:Path = (($requiredPaths + ($env:Path -split ';')) |
    Where-Object { $_ -and (Test-Path $_) } |
    Select-Object -Unique) -join ';'
$env:NODE = "$nodeDir\node.exe"

node --version
cmd.exe /d /c "node --version"
npm --version
```

Use this PATH repair only if Node is installed in `C:\Program Files\nodejs` and the child-process PATH problem occurs.

## A4. Install frontend dependencies only if needed

Run from the project root:

```powershell
cd .\frontend
npm ci
npm run build
cd ..
```

`npm ci` uses `frontend\package-lock.json`. Do not delete the lockfile or replace `npm ci` with `npm install` for the normal reproducible setup.

If `npm ci` fails because a previous Vite/esbuild process is holding files:
1. Stop the frontend dev server with Ctrl+C.
2. Close any terminal running Vite.
3. Retry `npm ci`.

Do not use `npm audit fix --force` as a routine setup step; it can introduce breaking dependency changes.

## A5. Start the backend

Open **PowerShell window 1** in the project root:

```powershell
cd "C:\Users\91940\leopard-detection-system"
.\.student-test-venv\Scripts\python.exe -m uvicorn backend.main:app --host 127.0.0.1 --port 8000
```

Keep this window open.

## A6. Start the frontend

Open **PowerShell window 2**:

```powershell
cd "C:\Users\91940\leopard-detection-system\frontend"
node .\node_modules\vite\bin\vite.js --host 127.0.0.1 --port 5173
```

Keep this window open.

If Node is not found by a child process, apply the PATH repair in section A3 in that same PowerShell window before running the frontend command.

## A7. Open and verify the application

Open these URLs in a browser:

- Frontend: http://127.0.0.1:5173
- Backend health: http://127.0.0.1:8000/api/health
- API docs: http://127.0.0.1:8000/docs

The health endpoint should report that the pipeline is available and identify the MegaDetector + SpeciesNet inference pipeline. Expected target species are Leopard, Wild Boar, and Striped Hyena.

A healthy endpoint confirms backend/pipeline initialization status; it does not prove every video or camera scenario works. Test an actual sample video through the app before distribution.

Stop the app by pressing Ctrl+C in both terminal windows.

---

# B. Fresh student laptop setup (Windows 10/11, 64-bit)

Students do not need Anaconda. Their setup uses standalone Python 3.11 (64-bit), Node.js LTS, and a project-local `.venv`.

## B1. Install prerequisites

1. Install Python 3.11 (64-bit): https://www.python.org/downloads/
   - Enable **Add Python to PATH**.
   - Keep the Python Launcher enabled if the installer offers it.
2. Install Node.js LTS (64-bit): https://nodejs.org/
3. Close and reopen PowerShell.

Verify:

```powershell
py -3.11 --version
node --version
npm --version
```

Python must report `3.11.x`.

## B2. Download the project

Repository:

https://github.com/diyadeshmukh/wildlife-detection-system

Students can download the ZIP and extract it, or clone it:

```powershell
git clone https://github.com/diyadeshmukh/wildlife-detection-system.git
cd .\wildlife-detection-system
```

If using the ZIP, `cd` into the extracted project root instead.

The root should contain:

```text
backend\
frontend\
README.md
setup.bat
start.bat
```

Copy the updated `setup.bat` and `start.bat` from the Student Setup Kit into this project root, replacing the older batch files. Keep `frontend\package-lock.json`.

## B3. Recommended installation — setup.bat

Double-click `setup.bat` from File Explorer, or run it from PowerShell:

```powershell
.\setup.bat
```

The script checks Python 3.11 and Node.js, creates `.venv` if absent, installs backend requirements, runs `npm ci`, builds the frontend, and checks backend imports.

Do not interrupt the installation. Machine-learning and computer-vision packages can take several minutes to download and install.

If the script says an existing `.venv` uses a different Python version, it deliberately stops rather than deleting that environment. Rename or remove it only if the student confirms it is not needed, then run setup again.

## B4. Manual installation alternative

Use this only if the batch setup is unavailable. Run from the project root:

```powershell
py -3.11 -m venv .venv
.\.venv\Scripts\python.exe -m pip install --upgrade pip
.\.venv\Scripts\python.exe -m pip install -r .\backend\requirements.txt
```

Install frontend packages and build:

```powershell
cd .\frontend
npm ci
npm run build
cd ..
```

Verify backend imports:

```powershell
.\.venv\Scripts\python.exe -c "import fastapi, uvicorn, cv2, numpy, torch, megadetector, speciesnet; print('Backend imports OK')"
```

## B5. Start the student application

Recommended: double-click `start.bat`.

Manual alternative: open two PowerShell windows in the project root.

**Terminal 1 — backend:**

```powershell
.\.venv\Scripts\python.exe -m uvicorn backend.main:app --host 127.0.0.1 --port 8000
```

**Terminal 2 — frontend:**

```powershell
cd .\frontend
node .\node_modules\vite\bin\vite.js --host 127.0.0.1 --port 5173
```

Open:

- http://127.0.0.1:5173
- http://127.0.0.1:8000/api/health
- http://127.0.0.1:8000/docs

Stop each server with Ctrl+C in its terminal.

---

# C. Health check and tests

## C1. Backend health

Open:

```text
http://127.0.0.1:8000/api/health
```

Look for:
- `status` indicating success;
- `pipeline_available` set to `true`;
- the MegaDetector + SpeciesNet inference backend;
- the configured target species.

The exact JSON fields may evolve with the application version.

## C2. Run backend tests (if pytest is installed)

For your existing development environment:

```powershell
.\.student-test-venv\Scripts\python.exe -m pytest .\backend\tests\test_backend.py -v
```

For a student `.venv`, use:

```powershell
.\.venv\Scripts\python.exe -m pytest .\backend\tests\test_backend.py -v
```

If pytest is not installed, the test command will report that the module is missing. Do not add test dependencies to the student runtime requirements unless the project needs students to run tests.

## C3. Video smoke test

After the frontend and backend are running:
1. Open the app at `http://127.0.0.1:5173`.
2. Upload a permitted sample wildlife video.
3. Start processing.
4. Wait for processing to finish.
5. Inspect detections, species labels, events, playback, and reports.
6. Confirm that only Leopard, Wild Boar, and Striped Hyena appear as target-species results.
7. Confirm that Generic Hyena, Spotted Hyena, Domestic Pig, Monkey, and other unsupported classes are not promoted to target species.

Use sample media that you are authorized to share.

---

# D. Troubleshooting

## Python launcher cannot find Python 3.11

Check:

```powershell
py --list
where.exe python
```

Install Python 3.11 (64-bit), enable the Python Launcher and Add Python to PATH, then reopen PowerShell.

## Node or npm is not recognized

Check:

```powershell
where.exe node
where.exe npm
```

Install Node.js LTS and reopen PowerShell.

## Port 8000 or 5173 is already in use

Close the other application using that port, then retry. Do not start duplicate backend or frontend servers.

## Backend health check fails

Read the backend terminal traceback. Confirm that the backend process is still running and that the health URL uses port 8000.

## First model initialization fails

Check internet connectivity, free disk space, and the full backend error. Model weights may be downloaded and cached on first initialization.

## Video processing is slow

CPU inference is supported but may be slower than GPU inference. Allow the process to finish and inspect backend logs for errors.

## Do not do these during normal setup

- Do not install Anaconda solely for WildlifeWatch.
- Do not create a second environment if the correct environment already exists.
- Do not copy `.student-test-venv` or `.venv` to student laptops.
- Do not delete `frontend\package-lock.json`.
- Do not run `npm audit fix --force` without reviewing the dependency changes.
- Do not expect `backend\models\best.pt`; the current pipeline is MegaDetector + SpeciesNet.
- Do not claim Trueview T18135-AF camera integration is verified until tested with the actual camera.

---

# E. Files to distribute

Include the source project, updated root `README.md`, `setup.bat`, `start.bat`, and `frontend\package-lock.json`.

Do not include local Python environments, `node_modules`, private credentials, local databases, uploaded videos, logs, or generated outputs unless intentionally prepared as demo material.

Students need internet access for dependency installation and possibly the initial model-weight download.
