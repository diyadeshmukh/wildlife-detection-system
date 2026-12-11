# WildlifeWatch — AI-Powered Wildlife Detection System

**WildlifeWatch** is an AI-powered wildlife monitoring and video-analysis platform designed to detect and identify selected wildlife species in uploaded videos and supported live camera streams.

The system combines two pretrained computer-vision models — **MegaDetector v5a** and **SpeciesNet v4.0.3a** — to detect animals and classify their species. Detection results are presented through a React-based web dashboard backed by a Python FastAPI backend.

**Target species:** Leopard, Wild Boar, and Striped Hyena.

---

## Table of Contents

1. Project Overview
2. Project Objectives
3. Key Features
4. AI Models Used
5. AI Detection Pipeline
6. Target Species and Classification Rules
7. System Architecture
8. Technology Stack
9. Project Structure
10. System Requirements
11. Installation on Windows
12. Running the Application
13. Using the Application
14. Backend API and Health Check
15. Configuration and Runtime Data
16. Testing and Verification
17. Troubleshooting
18. Model Performance and Hardware
19. Camera Integration
20. Limitations and Responsible Use
21. Future Improvements
22. Contributing

---

## 1. Project Overview

WildlifeWatch aims to support wildlife observation and monitoring by processing video footage and identifying animal activity.

Unlike systems that require users to train a custom object-detection model, WildlifeWatch uses pretrained AI models for animal detection and species classification.

The application consists of two main components:

- **Frontend:** React application built with Vite, providing the user-facing website, dashboard, and analysis interface.
- **Backend:** Python FastAPI application responsible for authentication, video processing, AI inference, camera monitoring, detection jobs, and result generation.

The AI pipeline uses MegaDetector to identify animal regions in video frames and SpeciesNet to classify the detected animals. WildlifeWatch then applies project-specific filtering rules to identify its three target species.

### Project Goals

The project is designed to help users:

- Monitor wildlife activity using video footage.
- Detect animals automatically using AI.
- Identify selected wildlife species.
- Review detection results through a web dashboard.
- Generate annotated videos and structured reports.
- Support compatible camera-based wildlife monitoring workflows.

---

## 2. Project Objectives

- Develop an AI-powered wildlife detection and monitoring platform.
- Detect animals in uploaded video footage.
- Identify Leopard, Wild Boar, and Striped Hyena.
- Use pretrained computer-vision models instead of relying on a custom-trained detector.
- Provide a user-friendly web application for video analysis.
- Generate detection results, annotated videos, and reports.
- Support compatible USB and RTSP camera sources.
- Provide authentication and session management.
- Make the project installable on Windows computers.

---

## 3. Key Features

### 3.1 Web Application

- Public-facing landing page.
- React-based frontend.
- User registration and login.
- Dashboard and analysis interface.
- Frontend and backend API integration.

### 3.2 Uploaded Video Analysis

- Upload wildlife videos for analysis.
- Read video metadata such as resolution, frame rate, frame count, and duration when available.
- Configure detection confidence and frame-sampling interval where supported.
- Detect animals using MegaDetector.
- Classify detected animals using SpeciesNet.
- Apply target-species filtering.
- Track processing progress and job status.
- Review detected and unclassified animals.
- Generate annotated video and detection reports.

### 3.3 Live Camera Monitoring

The backend includes a camera-monitoring workflow supporting:

- USB camera sources.
- RTSP network-camera streams.

Camera compatibility depends on the device, stream protocol, network configuration, authentication, and video codec.

### 3.4 Detection Results

- Detection job tracking.
- Processing status and progress.
- Animal bounding boxes and classification results.
- Target-species detection summaries.
- Unclassified animal detections.
- Annotated output videos.
- Structured detection reports.
- Camera-monitoring alerts.

### 3.5 API Documentation

The FastAPI backend provides interactive API documentation:

- Swagger UI: `/docs`
- ReDoc: `/redoc`

---

## 4. AI Models Used

WildlifeWatch uses two pretrained AI models working together:

1. **MegaDetector v5a** — Animal detection.
2. **SpeciesNet v4.0.3a** — Animal species classification.

These models perform different tasks and are combined to create the wildlife detection pipeline.

### 4.1 MegaDetector v5a — Animal Detection

MegaDetector is a pretrained computer-vision model designed to detect animals and other objects of interest in camera-trap images.

In WildlifeWatch, MegaDetector v5a is responsible for identifying potential animal locations in video frames.

**Main responsibilities:**

- Analyze sampled video frames.
- Detect animal regions.
- Generate bounding boxes around detected animals.
- Provide detection confidence scores.
- Identify candidate regions for further species classification.

**Output:**

MegaDetector provides animal detection locations and associated confidence information. It does not, by itself, determine whether an animal is a Leopard, Wild Boar, or Striped Hyena.

### 4.2 SpeciesNet v4.0.3a — Species Classification

SpeciesNet is a pretrained wildlife species-classification model.

In WildlifeWatch, SpeciesNet receives detected animal regions and predicts their corresponding species classifications.

**Main responsibilities:**

- Analyze animal image regions.
- Predict animal species.
- Provide classification information for detected animals.
- Support the identification of the project's target wildlife species.

**Output:**

SpeciesNet provides species-classification predictions that WildlifeWatch interprets using its project-specific target-species rules.

### 4.3 Why Do We Use Two Models?

Animal detection and species classification are two different computer-vision tasks.

MegaDetector identifies where an animal is located in an image. SpeciesNet then helps identify which species the detected animal belongs to.

Using both models allows WildlifeWatch to separate animal localization from species identification.

| Model | Primary task | Role in WildlifeWatch |
|---|---|---|
| MegaDetector v5a | Object detection | Detects animal regions and bounding boxes |
| SpeciesNet v4.0.3a | Species classification | Classifies detected animal regions |

### 4.4 Pretrained Models Instead of Custom YOLO Training

WildlifeWatch uses pretrained MegaDetector and SpeciesNet models instead of depending on a custom-trained YOLO model.

This approach allows the application to use existing pretrained wildlife-detection and classification capabilities without requiring a custom dataset and model-training process before running inference.

**Important:** MegaDetector and SpeciesNet are separate pretrained models. They are not one combined YOLO model.

---

## 5. AI Detection Pipeline

WildlifeWatch follows a two-stage pretrained AI inference process followed by project-specific filtering.

### Stage 1 — Video Processing

- The backend receives an uploaded video.
- Video metadata is inspected.
- Frames are sampled according to the configured sampling interval.

### Stage 2 — Animal Detection Using MegaDetector

- Sampled frames are passed to MegaDetector v5a.
- The model identifies potential animal regions.
- Bounding boxes and detection confidence information are generated.

### Stage 3 — Species Classification Using SpeciesNet

- Detected animal regions are processed by SpeciesNet v4.0.3a.
- The model predicts species classifications.
- Classification information is passed to the WildlifeWatch processing layer.

### Stage 4 — Target-Species Filtering

WildlifeWatch applies project-specific rules to determine whether a classification belongs to the configured target species.

### Stage 5 — Result Generation

The application:

- Records target-species detections.
- Keeps unsupported or uncertain classifications separate.
- Generates annotated video output.
- Creates structured detection reports.
- Updates job status and progress.
- Presents the results through the frontend.

### Pipeline Overview

```text
              INPUT VIDEO
                   |
                   v
            VIDEO PROCESSING
                   |
                   v
             FRAME SAMPLING
                   |
                   v
          MEGADETECTOR v5a
            Animal Detection
                   |
                   v
           ANIMAL REGIONS
            / BOUNDING BOXES
                   |
                   v
          SPECIESNET v4.0.3a
           Species Classification
                   |
                   v
          TARGET SPECIES FILTER
                   |
          +--------+--------+
          |        |        |
          v        v        v
       Leopard  Wild Boar  Striped
                           Hyena
                   |
                   v
          DETECTION RESULTS
                   |
          +--------+--------+
          |                 |
          v                 v
     Annotated Video   Detection Report
          |                 |
          +--------+--------+
                   |
                   v
           WILDLIFEWATCH
             DASHBOARD
```

---

## 6. Target Species and Classification Rules

WildlifeWatch is configured to monitor three target species.

| Target Species | Classification |
|---|---|
| Leopard | Target species |
| Wild Boar | Target species |
| Striped Hyena | Target species |

### Important Classification Rules

The classification layer must avoid incorrectly identifying similar or related species as target species.

- Generic Hyena must not automatically be classified as Striped Hyena.
- Spotted Hyena must not be labelled as Striped Hyena.
- Domestic Pig must not be classified as Wild Boar solely because both may be associated with the scientific name `Sus scrofa`.
- Monkey and other unsupported animals are not target species.
- Uncertain or unsupported classifications should remain unclassified for the target-species report.

These rules help reduce false target-species reports.

---

## 7. System Architecture

WildlifeWatch uses a frontend-backend architecture.

```text
                  WILDLIFEWATCH
                        |
           +------------+------------+
           |                         |
           v                         v
     REACT FRONTEND             FASTAPI BACKEND
       Vite 5                     Python
           |                         |
           |      HTTP API           |
           +------------------------>|
                                     |
                         +-----------+-----------+
                         |                       |
                         v                       v
                   VIDEO ANALYSIS         CAMERA MONITORING
                         |                       |
                         v                       v
                   FRAME SAMPLING          USB / RTSP SOURCE
                         |                       |
                         v                       v
                  MEGADETECTOR             CAMERA PROCESSOR
                         |                       |
                         v                       v
                   SPECIESNET             DETECTION WORKFLOW
                         |                       |
                         +-----------+-----------+
                                     |
                                     v
                            TARGET-SPECIES FILTER
                                     |
                                     v
                           DETECTION RESULTS
                                     |
                          +----------+----------+
                          |                     |
                          v                     v
                    ANNOTATED VIDEO       DETECTION REPORT
                          |                     |
                          +----------+----------+
                                     |
                                     v
                              REACT DASHBOARD
```

### Backend Responsibilities

- Handle HTTP API requests.
- Manage user authentication.
- Validate uploaded videos.
- Inspect video metadata.
- Run video-analysis jobs.
- Execute MegaDetector and SpeciesNet inference.
- Apply target-species filtering.
- Manage camera-monitoring workers.
- Maintain job progress and status.
- Generate reports and annotated videos.

### Frontend Responsibilities

- Display the public website and application interface.
- Provide registration and login screens.
- Allow users to submit videos.
- Communicate with backend APIs.
- Display processing status and results.
- Provide access to generated reports and annotated videos.

**Note:** The backend currently uses in-memory job/session state. Unfinished jobs and live session state should not be assumed to survive a backend restart.

---

## 8. Technology Stack

| Layer | Technology | Purpose |
|---|---|---|
| Frontend | React 18 | User interface |
| Frontend tooling | Vite 5 | Development and production build |
| Icons | lucide-react | Interface icons |
| Backend | Python | Application and inference logic |
| API framework | FastAPI | Backend API |
| ASGI server | Uvicorn | Backend server |
| Validation | Pydantic | Request and data validation |
| Computer vision | OpenCV | Video reading and frame processing |
| Object detection | MegaDetector v5a | Animal detection |
| Species classification | SpeciesNet v4.0.3a | Species identification |
| Deep learning | PyTorch | Model execution |
| Video utilities | imageio-ffmpeg | Video and media support |
| API communication | HTTP and JSON | Frontend/backend communication |

**Version note:** SpeciesNet model version and Python package version are not necessarily identical. The configured model pipeline and installed package version should be checked separately.

---

## 9. Project Structure

The following is the high-level project layout. Some folders are created during runtime.

```text
wildlife-detection-system/
│
├── backend/
│   ├── main.py
│   ├── requirements.txt
│   ├── auth.py
│   ├── config.py
│   │
│   ├── detection/
│   │   ├── camera_processor.py
│   │   ├── incremental_speciesnet_processor.py
│   │   └── ...
│   │
│   └── tests/
│       └── test_backend.py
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

Additional runtime folders may contain uploaded videos, annotated videos, reports, temporary processing files, or cached model assets.

Do not commit local environments, model caches, generated reports, or private user media to GitHub.

---

## 10. System Requirements

### Supported Development Environment

- Windows 10 or Windows 11 (64-bit).
- Python 3.11 (64-bit) for a fresh student installation.
- Node.js LTS.
- npm.
- Git (optional).
- Internet connection for dependency installation and initial model downloads.
- Adequate storage for Python packages, model weights, videos, and generated reports.

### Hardware

- CPU: Supported.
- NVIDIA GPU: Optional.
- CUDA: Required only for GPU acceleration with a compatible PyTorch installation.

CPU inference is supported, although processing may be slower.

---

## 11. Installation on Windows

### Option A — Download ZIP

1. Open the GitHub repository:

   https://github.com/diyadeshmukh/wildlife-detection-system

2. Select **Code → Download ZIP**.
3. Extract the ZIP file.
4. Open PowerShell in the extracted project directory.

Example:

```powershell
cd "$env:USERPROFILE\Downloads"
Get-ChildItem -Directory
cd "$env:USERPROFILE\Downloads\wildlife-detection-system-main"
```

Replace the folder name with the actual extracted directory name.

### Option B — Clone Using Git

```powershell
cd "$env:USERPROFILE\Downloads"

git clone https://github.com/diyadeshmukh/wildlife-detection-system.git

cd .\wildlife-detection-system
```

### Install Prerequisites

Install:

- Python 3.11: https://www.python.org/downloads/
- Node.js: https://nodejs.org/

Verify the installation:

```powershell
py -3.11 --version
node --version
npm --version
```

### Recommended Installation — setup.bat

From the project root:

```powershell
.\setup.bat
```

The setup script is intended to check the required tools, create a project-local virtual environment when needed, install backend requirements, install frontend dependencies, and build the frontend.

### Manual Installation

From the project root:

```powershell
py -3.11 -m venv .venv

.\.venv\Scripts\python.exe -m pip install --upgrade pip

.\.venv\Scripts\python.exe -m pip install -r .\backend\requirements.txt
```

Install frontend dependencies:

```powershell
cd .\frontend

npm ci

npm run build

cd ..
```

Use the committed `package-lock.json` for reproducible frontend dependency installation.

---

## 12. Running the Application

### Recommended — start.bat

From the project root:

```powershell
.\start.bat
```

The helper script is intended to start the backend and frontend in separate terminal windows.

Keep both services running while using the application.

### Manual Startup

**Terminal 1 — Backend**

Open PowerShell in the project root:

```powershell
.\.venv\Scripts\python.exe -m uvicorn backend.main:app --host 127.0.0.1 --port 8000
```

**Terminal 2 — Frontend**

Open another PowerShell window:

```powershell
cd .\frontend

node .\node_modules\vite\bin\vite.js --host 127.0.0.1 --port 5173
```

### Application URLs

| Service | URL |
|---|---|
| Frontend | http://127.0.0.1:5173 |
| Backend health | http://127.0.0.1:8000/api/health |
| Swagger API documentation | http://127.0.0.1:8000/docs |
| ReDoc | http://127.0.0.1:8000/redoc |

To stop either service, press `Ctrl+C` in its terminal.

---

## 13. Using the Application

The general workflow is:

1. Start the backend and frontend.
2. Open the frontend in a browser.
3. Register an account or log in.
4. Open the video-analysis section.
5. Select a supported video file.
6. Review video metadata if available.
7. Configure detection confidence and frame sampling where supported.
8. Submit the video for analysis.
9. Monitor processing progress.
10. Review detected target species and unclassified animal detections.
11. Open or download the annotated video and detection report when available.

For initial testing, use a short video that you are authorized to process.

---

## 14. Backend API and Health Check

### Health Endpoint

```http
GET /api/health
```

Local URL:

http://127.0.0.1:8000/api/health

The health endpoint reports information such as:

- API status.
- Inference pipeline availability.
- Model description.
- Configured target species.
- Selected inference device.
- PyTorch CUDA version information, when available.
- Inference backend description.

A healthy response should identify the configured MegaDetector and SpeciesNet pipeline.

A successful health check confirms pipeline initialization and availability. It does not guarantee that every video or camera stream will process successfully.

### API Documentation

Open:

http://127.0.0.1:8000/docs

Use Swagger UI to inspect the routes, request schemas, and response formats exposed by the currently running backend.

### Main API Areas

- System health.
- Authentication and accounts.
- Video analysis.
- Camera monitoring.
- Detection jobs.
- Detection results.

---

## 15. Configuration and Runtime Data

Backend configuration is maintained in the backend configuration module.

Review the current configuration before changing:

- Upload limits.
- Accepted file extensions.
- Output directories.
- Default detection confidence.
- Frame-sampling interval.
- Model settings.

### Frontend API Configuration

The frontend API base URL can be configured using a Vite environment file.

Example:

```env
VITE_API_URL=http://127.0.0.1:8000
```

If an environment file is required, create it from the project's example configuration.

### Runtime Files

Depending on the workflow, the backend may create:

- Uploaded input videos.
- Annotated output videos.
- Detection reports.
- Temporary processing data.
- Local application data.

These are runtime artifacts rather than source code.

**Never commit passwords, API keys, private camera URLs, session secrets, or other credentials to GitHub.**

---

## 16. Testing and Verification

### Backend Import Check

```powershell
.\.venv\Scripts\python.exe -c "import fastapi, uvicorn, cv2, numpy, torch, megadetector, speciesnet; print('Backend imports successful')"
```

### Backend Health Check

Start the backend and open:

http://127.0.0.1:8000/api/health

Verify that the API responds and the inference pipeline is available.

### Backend Tests

Run the existing backend test module:

```powershell
.\.venv\Scripts\python.exe -m pytest .\backend\tests\test_backend.py -v
```

If pytest is missing, install the appropriate development dependency before running tests.

### Frontend Production Build

```powershell
cd .\frontend

npm run build

cd ..
```

### End-to-End Smoke Test

- Confirm that both services start successfully.
- Confirm that the health endpoint reports pipeline availability.
- Register or sign in.
- Upload a short test video.
- Confirm that the analysis job is created.
- Verify that processing reaches a terminal state.
- Review the detection results and report.
- Verify that unsupported classifications are not incorrectly promoted to target species.
- Test camera monitoring separately using a supported camera source.

---

## 17. Troubleshooting

### Python 3.11 Not Found

```powershell
py --list

where.exe python
```

Install Python 3.11 (64-bit) and reopen PowerShell.

### Node or npm Not Recognized

```powershell
where.exe node

where.exe npm
```

Install Node.js LTS and reopen PowerShell.

### Missing Python Module

Install backend requirements into the same environment used to run Uvicorn:

```powershell
.\.venv\Scripts\python.exe -m pip install -r .\backend\requirements.txt
```

### Frontend Dependency Error

```powershell
cd .\frontend

npm ci

npm run build
```

Avoid forcing dependency upgrades without reviewing and testing the changes.

### Port Already in Use

If port 8000 or 5173 is occupied, identify the existing process before starting another instance.

Avoid running duplicate backend or frontend servers.

### AI Pipeline Unavailable

- Check the backend terminal for initialization errors.
- Verify that all Python dependencies are installed.
- Check internet connectivity for initial model downloads.
- Verify available disk space.
- Restart the backend after resolving installation issues.
- Recheck `/api/health`.

### Slow Video Processing

CPU inference can take longer than GPU inference.

For initial testing:

- Use a shorter video.
- Try a less frequent frame-sampling interval.
- Check available CPU and memory resources.

### Camera Connection Failure

Check:

- Camera power and network connection.
- Camera permissions.
- USB device selection.
- RTSP URL and authentication, if RTSP is supported.
- Video codec compatibility.
- Network reachability.

Do not share camera URLs containing credentials.

---

## 18. Model Performance and Hardware

WildlifeWatch uses pretrained MegaDetector v5a and SpeciesNet v4.0.3a model components.

### Model Initialization

- Model weights may be downloaded and cached during first-time initialization.
- Internet access may be required for initial setup.
- Subsequent runs may use locally cached model assets.

### CPU and GPU Execution

- CPU inference is supported.
- CUDA acceleration is used when compatible NVIDIA hardware, drivers, and PyTorch dependencies are available.
- GPU availability does not guarantee that every model component or dependency will use the GPU.

### Factors Affecting Performance

Processing time and detection quality can depend on:

- Video duration.
- Video resolution.
- Frame-sampling interval.
- Camera quality.
- Lighting conditions.
- Animal visibility.
- Available CPU/GPU resources.
- Model initialization time.
- Detection and classification confidence settings.

### Model Limitations

Pretrained models can make incorrect predictions or miss animals. Detection and classification results should be reviewed, particularly for visually similar species and difficult camera footage.

---

## 19. Camera Integration

The backend includes a camera-monitoring workflow for USB and RTSP camera sources.

However, the availability of this workflow does not mean that every camera model has been tested or verified.

### Trueview T18135-AF

The Trueview T18135-AF camera integration is currently under investigation and has not been verified as complete.

Before declaring this camera supported, the following must be confirmed:

1. The camera's supported local video output method.
2. The correct connection protocol and endpoint.
3. Any required API, SDK, or camera configuration.
4. Network connectivity from the WildlifeWatch computer.
5. Successful programmatic frame retrieval.
6. Successful live detection and classification.
7. Reconnection and stream-stop behavior.

Do not assume that HTTP management access automatically provides live video access.

Private camera credentials and connection details must never be committed to GitHub.

---

## 20. Limitations and Responsible Use

- AI predictions may include false positives and false negatives.
- Small, distant, blurred, partially hidden, or poorly illuminated animals may be missed.
- Similar-looking species can be difficult to distinguish.
- Camera angle, resolution, compression, frame rate, and weather can affect results.
- CPU processing may be slow for long or high-resolution videos.
- In-memory job and camera session state may be lost when the backend stops.
- A successful health check does not guarantee successful processing for every video or camera.
- Human verification is required before using model predictions for operational or conservation decisions.

Use WildlifeWatch lawfully and respect privacy, property rights, wildlife-protection regulations, and camera-placement requirements.

---

## 21. Future Improvements

Potential future improvements include:

- Persistent storage for users, jobs, and monitoring history.
- More robust background job management.
- Camera reconnection and stream-health handling.
- Verified integration for additional camera models.
- Improved species-classification evaluation.
- Documented precision, recall, and model-performance measurements.
- More comprehensive automated tests.
- Production deployment and security hardening.
- Role-based access and audit logging.
- Exportable wildlife-monitoring summaries.
- Long-term detection analytics.

These are potential improvements and should not be interpreted as features already implemented.

---

## 22. Contributing

Contributions and improvements are welcome.

1. Fork the repository or create a feature branch.
2. Keep changes focused and document configuration updates.
3. Run relevant backend tests.
4. Run the frontend production build.
5. Test the affected workflow.
6. Review `git status` before committing.
7. Never commit virtual environments, `node_modules`, model caches, uploaded videos, generated reports, databases, secrets, or private camera credentials.

---

## Repository

**GitHub:** https://github.com/diyadeshmukh/wildlife-detection-system

## Local Development URLs

| Service | URL |
|---|---|
| Frontend | http://127.0.0.1:5173 |
| Backend health | http://127.0.0.1:8000/api/health |
| Swagger API documentation | http://127.0.0.1:8000/docs |
| ReDoc | http://127.0.0.1:8000/redoc |

---

**WildlifeWatch — AI-Assisted Wildlife Detection and Monitoring for Leopard, Wild Boar, and Striped Hyena.**