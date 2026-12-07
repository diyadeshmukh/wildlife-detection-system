# WildlifeWatch — Student Setup (Windows 10/11)

This guide is for a fresh student laptop. It does not require Anaconda.

## 1. What you need

Install these before setting up the project:

1. **Python 3.11 (64-bit)**
   Download: https://www.python.org/downloads/
   During installation, tick **Add Python to PATH**. If the Python installer offers the Python Launcher, keep it enabled.

2. **Node.js LTS (64-bit)**
   Download: https://nodejs.org/
   npm is included with Node.js.

3. **Git** (optional)
   Only needed if you want to clone the repository. You can instead download the repository as a ZIP.

After installation, close and reopen PowerShell, then check:

```powershell
py -3.11 --version
node --version
npm --version
```

Python should report 3.11.x. Node and npm should both report version numbers.

## 2. Get the project

Repository:
https://github.com/diyadeshmukh/wildlife-detection-system

Either:
- Download the repository ZIP, then extract it; or
- Clone it with Git.

Open the extracted project folder. The folder containing `backend`, `frontend`, `README.md`, and `setup.bat` is the project root.

Do not copy another person's `.venv`, `node_modules`, local database, uploaded videos, or generated outputs.

## 3. Install the project

Double-click **setup.bat** from the project root.

The script:
- checks for Python 3.11 and Node.js/npm;
- creates a project-local `.venv` only if one does not already exist;
- reuses an existing `.venv` only if it uses Python 3.11;
- installs backend packages from `backend\requirements.txt`;
- installs frontend packages with `npm ci` using `frontend\package-lock.json`;
- builds the frontend and checks key backend imports.

The first backend installation can take several minutes because computer-vision and machine-learning packages are large. Keep the internet connection active.

If setup reports that an existing `.venv` uses a different Python version, it will stop rather than delete or replace that environment. Only rename/remove that environment if you know it is safe to do so.

## 4. Run WildlifeWatch

After setup completes, double-click **start.bat**.

It opens two terminal windows:
- Backend: FastAPI on `http://127.0.0.1:8000`
- Frontend: Vite on `http://127.0.0.1:5173`

Wait for both windows to finish starting, then open:

**http://127.0.0.1:5173**

Useful checks:
- API health: http://127.0.0.1:8000/api/health
- API documentation: http://127.0.0.1:8000/docs

The health response should indicate that the pretrained pipeline is available and identify MegaDetector + SpeciesNet. The configured target species are Leopard, Wild Boar, and Striped Hyena.

To stop the application, press **Ctrl+C** in each terminal window.

## 5. First model startup

The project uses pretrained MegaDetector and SpeciesNet models. Model weights may be downloaded and cached the first time the backend initializes. This requires internet access and additional disk space. Later starts can reuse the cached weights.

CPU inference is supported. Processing can be slower on laptops without a supported NVIDIA GPU.

## 6. Important project notes

- Anaconda is not required.
- Do not install packages into the global Python installation; setup uses the project's `.venv`.
- Keep the `backend` and `frontend` folders together.
- Keep `frontend\package-lock.json`; setup uses it for repeatable frontend installation.
- Do not expect a `backend\models\best.pt` file. The current inference pipeline is MegaDetector v5a + SpeciesNet v4.0.3a.
- Camera integration with a Trueview T18135-AF device should be treated as unverified until tested on the actual camera and laptop.

## 7. Troubleshooting

### `py -3.11` is not recognized
Reinstall Python 3.11 (64-bit) from python.org and enable the Python Launcher and **Add Python to PATH**. Reopen PowerShell after installation.

### `node` or `npm` is not recognized
Install Node.js LTS from https://nodejs.org/, then reopen PowerShell.

### Backend health is unavailable
Check that the backend terminal window is still running. Open `http://127.0.0.1:8000/api/health` and inspect any traceback in the backend window.

### Frontend does not open
Check that the frontend terminal window is still running. Confirm the URL is `http://127.0.0.1:5173`.

### Model download or initialization fails
Check internet access, available disk space, and the error in the backend terminal. Allow the initial model download to finish.

### Port 8000 or 5173 is already in use
Close the other application using that port, then run `start.bat` again.

## 8. What to send when asking for support

Send:
- the full error from the backend or frontend terminal;
- the output of `py -3.11 --version`, `node --version`, and `npm --version`;
- the response shown at `http://127.0.0.1:8000/api/health`.

Do not send passwords, API keys, or private credentials.
