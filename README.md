# WildlifeWatch — AI-Powered Wildlife Detection System

WildlifeWatch is a web-based wildlife monitoring and video-analysis platform designed to identify selected wildlife species in uploaded videos and supported live camera streams. It combines **MegaDetector** for animal detection with **SpeciesNet** for species classification, then presents detection results through a React dashboard backed by a FastAPI service.

> **Target species:** Leopard, Wild Boar, and Striped Hyena.

---

## Table of Contents

1. [Project Overview](#1-project-overview)
2. [Objectives](#2-objectives)
3. [Key Features](#3-key-features)
4. [AI Detection Pipeline](#4-ai-detection-pipeline)
5. [Target Species and Classification Rules](#5-target-species-and-classification-rules)
6. [System Architecture](#6-system-architecture)
7. [Technology Stack](#7-technology-stack)
8. [Project Structure](#8-project-structure)
9. [Requirements](#9-requirements)
10. [Installation on Windows](#10-installation-on-windows)
11. [Running the Application](#11-running-the-application)
12. [Using the Application](#12-using-the-application)
13. [Backend API and Health Check](#13-backend-api-and-health-check)
14. [Configuration and Runtime Data](#14-configuration-and-runtime-data)
15. [Testing and Verification](#15-testing-and-verification)
16. [Troubleshooting](#16-troubleshooting)
17. [Model, Performance, and Hardware Notes](#17-model-performance-and-hardware-notes)
18. [Camera Integration Notes](#18-camera-integration-notes)
19. [Limitations and Responsible Use](#19-limitations-and-responsible-use)
20. [Future Improvements](#20-future-improvements)
21. [Contributing](#21-contributing)

---

## 1. Project Overview

WildlifeWatch aims to support wildlife observation and monitoring by processing video footage and identifying animal activity. The application uses pretrained computer-vision models rather than requiring users to train a custom detector before running the system.

The platform has two main parts:

- **Frontend:** a React application built with Vite. It provides the user-facing website and application interface.
- **Backend:** a Python FastAPI application. It manages accounts, video-analysis requests, detection jobs, camera-monitoring sessions, and generated results.

The detection pipeline uses MegaDetector to locate animal regions in sampled video frames and SpeciesNet to classify detected animals. WildlifeWatch applies project-specific target-species filtering so that only the configured target species are treated as target detections.

This project is intended as a decision-support and monitoring aid. Model predictions should be reviewed and verified by a human before being used for operational or conservation decisions.

## 2. Objectives

- Detect animal activity in uploaded wildlife videos.
- Identify the project's selected target species using pretrained models.
- Provide a web interface for submitting videos and reviewing analysis results.
- Track processing jobs and expose their status and progress.
- Generate annotated video output and structured detection reports.
- Support live monitoring workflows through compatible USB cameras and RTSP camera streams.
- Provide account registration, login, session handling, and account-recovery functionality.
- Keep the application installable on standard Windows computers without requiring Anaconda.

## 3. Key Features

### 3.1 Web application

- Public-facing landing page and application interface.
- React-based frontend served by Vite during development.
- Backend communication through the FastAPI service.
- Account registration and login flows.
- Session-aware application access.

### 3.2 Uploaded video analysis

- Submit a video for analysis.
- Inspect video metadata such as dimensions, frame rate, frame count, and duration when readable.
- Configure detection confidence and sampling interval through the analysis workflow.
- Run the pretrained MegaDetector + SpeciesNet pipeline.
- Track processing status and progress.
- Review target-species detections and unclassified animal detections.
- Access generated annotated video and report outputs when processing completes.

### 3.3 Live camera monitoring

The backend includes a camera-monitoring workflow for:

- USB camera sources.
- RTSP network-camera streams.

The camera workflow is managed separately from uploaded-video jobs and can report live detection alerts. Actual compatibility depends on the camera, stream URL, network, codecs, permissions, and host computer. Test the intended camera model and stream configuration before relying on it.

### 3.4 Detection jobs and results

- Job identifiers for tracking submitted analysis work.
- Processing states and progress updates.
- Result and error information associated with jobs.
- Annotated output and report file handling.
- Live alerts associated with camera-monitoring jobs.

### 3.5 API documentation

FastAPI exposes interactive API documentation for developers at `/docs` and an alternative ReDoc page at `/redoc`.

## 4. AI Detection Pipeline

WildlifeWatch uses a two-stage pretrained inference pipeline.

### Stage 1 — Animal detection with MegaDetector

MegaDetector analyzes sampled video frames and identifies regions that may contain animals. Its detections provide bounding boxes and confidence information for candidate animal regions.

### Stage 2 — Species classification with SpeciesNet

SpeciesNet classifies detected animal regions. The project then interprets the returned classifications and applies its target-species rules.

### Stage 3 — Project-specific filtering and result generation

The WildlifeWatch processing layer:

1. Reads the input video and samples frames according to the configured sampling interval.
2. Runs the pretrained detection and classification workflow.
3. Applies the project's target-species mapping and filtering rules.
4. Records supported target detections and animal detections that remain unclassified for the target list.
5. Produces annotated video and structured report output.
6. Updates the associated job status and progress.

The exact output fields and report schema may evolve as the backend is updated. The `/api/health` endpoint reports whether the configured inference pipeline is available.

## 5. Target Species and Classification Rules

The configured target list is:

| Target species | Treatment |
|---|---|
| Leopard | Target species |
| Wild Boar | Target species |
| Striped Hyena | Target species |

The classification layer must be conservative. Similar or related labels must not automatically be promoted to a target species.

Important project rules:

- **Generic Hyena is not automatically Striped Hyena.**
- **Spotted Hyena must not be labelled as Striped Hyena.**
- **Domestic Pig must not be classified as Wild Boar solely because both may be associated with the scientific name `Sus scrofa`.**
- **Monkey and other unsupported animals are not target species.**
- Animal detections that cannot be confirmed as one of the configured target species should remain unclassified for the target-species report rather than being forced into a target category.

These rules are important for reducing false target-species reports.

## 6. System Architecture

```text
                         WILDLIFEWATCH
                               |
              +----------------+----------------+
              |                                 |
        React Frontend                    FastAPI Backend
        Vite Development                  Python Service
        http://127.0.0.1:5173             http://127.0.0.1:8000
              |                                 |
              |       HTTP API requests         |
              +-------------------------------->|
                                                |
                         +----------------------+
                         |
            +------------+-------------+
            |                          |
      Video Analysis              Camera Monitoring
            |                          |
      Video sampling              USB / RTSP source
            |                          |
      MegaDetector                Camera processor
      Animal detection                 |
            |                     Detection workflow
      SpeciesNet                        |
      Species classification            |
            |                           |
      Target-species filtering <---------+
            |
      Job status / alerts / results
            |
      Annotated video + report
            |
      React results interface
```

### Backend responsibilities

- Expose HTTP API routes through FastAPI.
- Handle account registration, login, logout, and recovery workflows.
- Validate and accept supported video uploads.
- Inspect uploaded video metadata.
- Schedule video-analysis work.
- Maintain in-process job state and progress.
- Run the pretrained detection pipeline.
- Manage a separate camera-monitoring worker and session.
- Return health information and generated result files.

### Frontend responsibilities

- Render the public and application interfaces.
- Provide user interaction for account and analysis workflows.
- Communicate with the backend API.
- Present job status and detection results.
- Provide access to generated outputs exposed by the backend.

The backend currently uses in-memory job/session state for its worker coordination. Do not assume that unfinished jobs or live session state will survive a backend process restart unless persistent storage is implemented for that state.

## 7. Technology Stack

| Layer | Technology | Purpose |
|---|---|---|
| Frontend | React 18 | User interface |
| Frontend tooling | Vite 5 | Development server and production build |
| Frontend icons | lucide-react | Interface icons |
| Backend | Python | Application and inference orchestration |
| API framework | FastAPI | HTTP API |
| ASGI server | Uvicorn | Runs the backend |
| Validation | Pydantic | Request and data validation |
| Computer vision | OpenCV | Video reading and frame processing |
| Detection model | MegaDetector v5a | Animal-region detection |
| Classification model | SpeciesNet v4.0.3a model family | Species classification |
| Deep learning runtime | PyTorch | Model execution |
| Video utilities | imageio-ffmpeg | Video/media support |
| Browser/API format | HTTP + JSON | Frontend/backend communication |

**Version distinction:** SpeciesNet model/version naming and the installed Python package version are not necessarily the same. The application uses the configured SpeciesNet model pipeline; do not infer model weights version from the package version alone.

## 8. Project Structure

The following is the intended high-level layout. Some runtime folders are created when the application runs; the exact contents may vary by repository revision.

```text
wildlife-detection-system/
│
├── backend/
│   ├── main.py
│   ├── requirements.txt
│   ├── auth.py
│   ├── config.py
│   └── detection/
│       ├── camera_processor.py
│       ├── incremental_speciesnet_processor.py
│       └── ...
│
├── frontend/
│   ├── package.json
│   ├── package-lock.json
│   ├── index.html
│   └── src/
│       ├── App.jsx
│       ├── styles.css
│       └── ...
│
├── setup.bat
├── start.bat
├── README.md
├── README_STUDENT.md
└── .gitignore
```

Additional folders may hold tests, generated reports, uploaded media, annotated videos, temporary files, or cached model assets. Runtime outputs and local environments should not be committed to Git.

## 9. Requirements

### Supported development setup

- Windows 10 or Windows 11, 64-bit.
- Python 3.11, 64-bit, for a fresh student installation.
- Node.js LTS and npm.
- Git (optional, if cloning rather than downloading the ZIP).
- Internet access for dependency installation and initial model downloads.
- Adequate disk space for Python packages, model weights, video uploads, and generated outputs.

An NVIDIA GPU is optional. CPU inference is supported, although processing may be slower. GPU use depends on compatible hardware, drivers, and the installed PyTorch build.

## 10. Installation on Windows

### Option A — Download the repository ZIP

1. Open the repository:
   `https://github.com/diyadeshmukh/wildlife-detection-system`
2. Select **Code → Download ZIP**.
3. Extract the ZIP into the student's `Downloads` folder.
4. Open PowerShell in the extracted project root (the folder containing `backend` and `frontend`).

Example:

```powershell
cd "$env:USERPROFILE\Downloads"
Get-ChildItem -Directory
cd "$env:USERPROFILE\Downloads\wildlife-detection-system-main"
```

Replace `wildlife-detection-system-main` with the actual extracted folder name.

### Option B — Clone with Git

```powershell
cd "$env:USERPROFILE\Downloads"
git clone https://github.com/diyadeshmukh/wildlife-detection-system.git
cd .\wildlife-detection-system
```

### Install prerequisites

Install:

- Python 3.11 (64-bit): https://www.python.org/downloads/
- Node.js LTS: https://nodejs.org/

Reopen PowerShell and verify:

```powershell
py -3.11 --version
node --version
npm --version
```

### Recommended installation — setup.bat

From the project root:

```powershell
.\setup.bat
```

The project setup script is intended to check the required tools, create a project-local `.venv` when needed, install backend requirements, install frontend dependencies using the frontend lockfile, and build the frontend.

Run it from the extracted project. Do not copy a virtual environment from another computer.

### Manual installation alternative

Run these commands from the project root:

```powershell
py -3.11 -m venv .venv
.\.venv\Scripts\python.exe -m pip install --upgrade pip
.\.venv\Scripts\python.exe -m pip install -r .\backend\requirements.txt
```

Install frontend dependencies using the committed lockfile:

```powershell
cd .\frontend
npm ci
npm run build
cd ..
```

If `npm ci` reports that the lockfile and package manifest are inconsistent, resolve that repository issue rather than deleting the lockfile or switching to an unreviewed dependency installation.

## 11. Running the Application

### Recommended — start.bat

From the project root:

```powershell
.\start.bat
```

The helper is intended to start the backend and frontend in separate terminal windows. Keep both processes running while using the application.

### Manual startup

Open **PowerShell window 1** in the project root and start the backend:

```powershell
.\.venv\Scripts\python.exe -m uvicorn backend.main:app --host 127.0.0.1 --port 8000
```

Open **PowerShell window 2** in the project root and start the frontend:

```powershell
cd .\frontend
node .\node_modules\vite\bin\vite.js --host 127.0.0.1 --port 5173
```

Open the application:

- Frontend: http://127.0.0.1:5173
- Backend health: http://127.0.0.1:8000/api/health
- Interactive API docs: http://127.0.0.1:8000/docs
- ReDoc: http://127.0.0.1:8000/redoc

To stop the application, press `Ctrl+C` in each server terminal.

## 12. Using the Application

The exact labels and layout may change between frontend revisions. The general workflow is:

1. Start the backend and frontend.
2. Open the frontend URL in a browser.
3. Register an account or sign in if authentication is enabled for the selected workflow.
4. Open the video-analysis area.
5. Select a video file supported by the application.
6. Inspect the video metadata if that option is available.
7. Set the detection confidence and sampling interval where provided.
8. Submit the video for processing.
9. Follow the job status and progress.
10. Review target detections and unclassified animal detections.
11. Open or download the generated annotated video and report when available.

For an initial smoke test, use a short video that you are authorized to process. A short clip makes it easier to inspect the output and diagnose setup problems.

## 13. Backend API and Health Check

### Health endpoint

```http
GET /api/health
```

Example local URL:

`http://127.0.0.1:8000/api/health`

The health response reports information including:

- Overall API status.
- Whether the configured inference pipeline is available.
- Model description.
- Configured target species.
- Selected inference device (`cpu` or `cuda:0`, when CUDA is available).
- PyTorch CUDA version information, when available.
- Inference backend description.

A healthy response should indicate that the pipeline is available and identify MegaDetector + SpeciesNet. A health response confirms initialization/availability; it does not prove that every input video or camera stream will process successfully.

### API documentation

Open:

`http://127.0.0.1:8000/docs`

Use the interactive documentation to inspect the routes, request schemas, and response definitions exposed by the currently running backend. The API is versioned by the code deployed in the repository; this README intentionally avoids claiming a fixed exhaustive route list that could become stale.

### Main API areas

The backend groups API functionality into these areas:

- System and health.
- Authentication and accounts.
- Video analysis.
- Live camera monitoring.
- Detection jobs and results.

## 14. Configuration and Runtime Data

Backend configuration is maintained in the backend configuration module. Review the current configuration before changing upload limits, accepted file extensions, output paths, default confidence, sampling interval, or country settings.

The frontend's API base URL can be configured through a Vite environment file. The example configuration used for local development is:

```text
VITE_API_URL=http://127.0.0.1:8000
```

If the frontend requires an environment file, create `frontend/.env` from the project's example file and adjust only the values required by the deployment.

### Runtime files

Depending on the workflow, the backend may create or use directories for:

- Uploaded input videos.
- Annotated output videos.
- Detection reports.
- Temporary processing data.
- Local application data.

These are runtime artifacts, not source code. Review `.gitignore` and keep user media, generated outputs, local databases, caches, and temporary files out of public commits unless there is a deliberate reason to distribute a specific sample.

Never commit passwords, API keys, private camera URLs, session secrets, or other credentials.

## 15. Testing and Verification

### Backend import check

After installing dependencies, run:

```powershell
.\.venv\Scripts\python.exe -c "import fastapi, uvicorn, cv2, numpy, torch, megadetector, speciesnet; print('Backend imports successful')"
```

### Backend health check

Start the backend and open:

`http://127.0.0.1:8000/api/health`

Verify that the API responds and the inference pipeline is available.

### Backend tests

If the repository's test dependencies are installed, run the available tests from the project root. For the existing backend test module:

```powershell
.\.venv\Scripts\python.exe -m pytest .\backend\tests\test_backend.py -v
```

If `pytest` is not installed, install the project's test requirements or add it to a development-only requirements file before running the test suite. It is not required for normal application startup unless the project explicitly includes it in runtime requirements.

### Frontend production build

```powershell
cd .\frontend
npm run build
cd ..
```

A successful build checks that Vite can compile the frontend. It does not replace an end-to-end test of login, uploads, detection, camera streaming, or result playback.

### End-to-end smoke test

- Confirm that both servers start.
- Confirm that the health endpoint reports pipeline availability.
- Sign in or register.
- Submit a short authorized test video.
- Confirm that a job is created and reaches a terminal status.
- Review detections, timestamps, annotated output, and report.
- Verify that unsupported classes are not incorrectly promoted to target species.
- Test camera monitoring separately with the actual supported camera source.

## 16. Troubleshooting

### Python 3.11 is not found

```powershell
py --list
where.exe python
```

Install Python 3.11 (64-bit), enable the Python Launcher, and reopen PowerShell.

### Node or npm is not recognized

```powershell
where.exe node
where.exe npm
```

Install Node.js LTS and reopen PowerShell. If Node works in PowerShell but not in npm child processes, inspect the Windows PATH configuration.

### Missing Python module

Make sure the package was installed into the same environment used to start Uvicorn:

```powershell
.\.venv\Scripts\python.exe -m pip install -r .\backend\requirements.txt
```

### Frontend dependency or Vite error

Run from the frontend directory:

```powershell
cd .\frontend
npm ci
npm run build
```

Use the committed `frontend/package-lock.json`. Avoid `npm audit fix --force` unless the dependency changes have been reviewed and tested.

### Port 8000 or 5173 is already in use

Close the previous server instance or identify the process occupying the port before starting another copy. Do not start duplicate backend or frontend processes.

### Pipeline is unavailable

- Read the backend terminal error.
- Confirm that the backend requirements installed successfully.
- Check internet access and available disk space for first-time model downloads.
- Restart the backend after resolving installation issues.
- Recheck `/api/health`.

### Video processing is slow

CPU inference is supported but can be slower. Try a shorter clip and a less frequent sampling interval for an initial test. Do not interpret slow processing alone as a model failure.

### Camera cannot connect

Check camera permissions, USB device selection, RTSP URL, network reachability, stream authentication, and video codec support. Do not publish RTSP URLs containing credentials.

## 17. Model, Performance, and Hardware Notes

- MegaDetector and SpeciesNet are pretrained model components.
- Model weights may be downloaded and cached when the pipeline is initialized for the first time.
- Internet access may therefore be required on the first run.
- CPU inference is supported.
- CUDA acceleration is used only when a compatible PyTorch/CUDA environment and supported NVIDIA GPU are available.
- GPU availability does not guarantee that every dependency or model component will use the GPU.
- Processing time depends on video duration, resolution, sampling interval, hardware, and model initialization.
- Detection confidence and species-classification confidence affect the number of reported detections. Review the current backend configuration and UI controls before comparing results between runs.

## 18. Camera Integration Notes

The backend contains a camera processor and API workflow for USB and RTSP sources. This means the software includes a camera-monitoring path; it does **not** mean every camera has been tested or certified.

The Trueview T18135-AF camera integration has not been verified as complete. Before claiming support for a specific camera:

1. Confirm the camera's supported output and connection method.
2. Obtain the correct stream URL or device configuration from its documentation.
3. Test connectivity from the computer running WildlifeWatch.
4. Run a live monitoring session.
5. Confirm that frames are received and detections/alerts are produced.
6. Test reconnect and stop behavior.

Do not include private RTSP credentials in screenshots, source control, issue reports, or public documentation.

## 19. Limitations and Responsible Use

- Model outputs are predictions and may contain false positives or false negatives.
- Small, distant, partially hidden, blurred, or poorly illuminated animals may be missed.
- Similar-looking species can be difficult to distinguish.
- Camera angle, resolution, compression, frame rate, and weather can affect results.
- CPU processing may be slow for long or high-resolution videos.
- In-memory job and camera session state may be lost if the backend process stops.
- A successful health check does not guarantee successful processing for every video or camera.
- The application should not be the sole basis for emergency response, wildlife intervention, or other high-impact decisions. Human verification is required.

Use the system lawfully and respect privacy, property rights, wildlife-protection rules, and camera-placement regulations.

## 20. Future Improvements

Potential future work includes:

- Persistent storage for users, jobs, and monitoring history.
- More robust background job management and recovery.
- Camera reconnection and stream-health handling.
- Camera-specific integration and validation.
- More comprehensive automated backend and frontend tests.
- Better evaluation datasets and documented precision/recall measurements for each target species.
- Deployment configuration for a secured server environment.
- Role-based access, audit logging, and production security hardening.
- Exportable summaries and long-term monitoring analytics.

These are potential improvements, not claims that the features are already implemented.

## 21. Contributing

1. Fork the repository or create a feature branch.
2. Keep changes focused and document configuration updates.
3. Run relevant backend tests.
4. Run the frontend production build.
5. Test the affected workflow manually.
6. Check `git status` before committing.
7. Do not commit virtual environments, `node_modules`, model caches, uploaded videos, generated reports, databases, secrets, or private camera credentials.

---

## Repository

**GitHub:** https://github.com/diyadeshmukh/wildlife-detection-system

## Local Development URLs

| Service | URL |
|---|---|
| Frontend | http://127.0.0.1:5173 |
| Backend health | http://127.0.0.1:8000/api/health |
| Swagger API docs | http://127.0.0.1:8000/docs |
| ReDoc | http://127.0.0.1:8000/redoc |

---

*WildlifeWatch — AI-assisted wildlife detection and monitoring for Leopard, Wild Boar, and Striped Hyena.*
