
"""FastAPI backend for the WildlifeWatch pretrained wildlife detection system."""
from __future__ import annotations

import json
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from pathlib import Path
from threading import Event, Lock
from typing import Literal
from uuid import uuid4

from fastapi import (
    Depends, FastAPI, File, Form, HTTPException,
    Request, Response, UploadFile,
)
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field

from .auth import (
    LoginInput, RegisterInput, RecoverInput,
    create_user_and_session, current_user, login_user, logout_user,
    recover_password, _validate_origin,
)
from .config import (
    ALLOWED_EXTENSIONS, MAX_UPLOAD_BYTES, OUTPUT_DIR, UPLOAD_DIR,
    COUNTRY_CODE, DEFAULT_CONFIDENCE, DEFAULT_SAMPLING_INTERVAL_SECONDS,
)
from .detection.camera_processor import run_camera_monitor
from .detection.incremental_speciesnet_processor import (
    MODEL_DESCRIPTION,
    TARGET_SPECIES,
    run_incremental_speciesnet_video,
    incremental_pipeline_available,
)


API_TAGS = [
    {
        "name": "01. System & Health",
        "description": "API information, system status, and model availability.",
    },
    {
        "name": "02. Authentication & Accounts",
        "description": "Registration, login, session management, and account recovery.",
    },
    {
        "name": "03. Video Analysis",
        "description": "Video upload, metadata inspection, and wildlife detection.",
    },
    {
        "name": "04. Live Camera Monitoring",
        "description": "Continuous wildlife monitoring through RTSP-enabled CCTV and network cameras.",
    },
    {
        "name": "05. Detection Jobs & Results",
        "description": "Job tracking, animal-count verification, annotated videos, and reports.",
    },
]

app = FastAPI(
    title="WildlifeWatch API",
    description="""
    # WildlifeWatch — Wildlife Detection Platform

    AI-powered wildlife detection using MegaDetector and SpeciesNet.

    **Target species**
    - Leopard
    - Wild Boar
    - Striped Hyena

    **Core capabilities**
    - Uploaded video analysis
    - RTSP CCTV monitoring
    - Wildlife detection alerts
    - Annotated videos and detection reports
    """,
    version="2.1.0",
    openapi_tags=API_TAGS,
    docs_url="/docs",
    redoc_url="/redoc",
)


app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173", "http://127.0.0.1:5173",
        "http://localhost:3000", "http://127.0.0.1:3000",
    ],
    allow_credentials=True,
    allow_methods=["GET", "POST"],
    allow_headers=["*"],
)

executor = ThreadPoolExecutor(max_workers=1, thread_name_prefix="wildlife-detection")
jobs: dict[str, dict] = {}
jobs_lock = Lock()

# Separate worker and state for continuous camera monitoring.
camera_executor = ThreadPoolExecutor(
    max_workers=1,
    thread_name_prefix="wildlife-camera",
)

camera_lock = Lock()
camera_session: dict | None = None


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


def _update_job(job_id: str, **updates):
    with jobs_lock:
        if job_id in jobs:
            jobs[job_id].update(updates)
            jobs[job_id]["updated_at"] = _now()


def _record_live_alert(job_id: str, detection: dict) -> None:
    with jobs_lock:
        job = jobs.get(job_id)
        if job is None:
            return
        alerts = job.setdefault("live_alerts", [])
        alerts.append({
            "id": len(alerts) + 1,
            "species": detection["species"],
            "video_timestamp": detection["video_timestamp"],
            "video_seconds": detection["video_seconds"],
            "detected_at": _now(),
            "source": "model_prediction",
        })
        job["updated_at"] = _now()


class CameraStartInput(BaseModel):
    rtsp_url: str = Field(min_length=1, max_length=2048)
    confidence: float = Field(default=0.45, ge=0.10, le=0.95)
    sampling_interval_seconds: float = Field(default=2.0, ge=0.5, le=30.0)


def _record_camera_alert(session_id: str, detection: dict) -> None:
    global camera_session

    with camera_lock:
        session = camera_session

        if not session or session["session_id"] != session_id:
            return

        alerts = session.setdefault("alerts", [])

        alerts.append({
            "id": len(alerts) + 1,
            "species": detection["species"],
            "video_timestamp": detection.get("video_timestamp"),
            "video_seconds": None,
            "detected_at": _now(),
            "source": "live_camera",
            "species_confidence": detection.get("species_confidence"),
            "detection_confidence": detection.get("detection_confidence"),
        })

        session["updated_at"] = _now()


def _update_camera_status(session_id: str, updates: dict) -> None:
    global camera_session

    with camera_lock:
        if camera_session and camera_session["session_id"] == session_id:
            camera_session.update(updates)
            camera_session["updated_at"] = _now()


def _run_camera_session(
    session_id: str,
    source: int | str,
    stop_event: Event,
    confidence: float,
    sampling_interval_seconds: float,
):
    try:
        run_camera_monitor(
            source=source,
            stop_event=stop_event,
            alert_callback=lambda detection: _record_camera_alert(
                session_id, detection
            ),
            status_callback=lambda status: _update_camera_status(
                session_id, status
            ),
            confidence_threshold=confidence,
            species_confidence_threshold=confidence,
            sampling_interval_seconds=sampling_interval_seconds,
            country=COUNTRY_CODE,
        )

        _update_camera_status(session_id, {
            "state": "stopped",
            "message": "Camera monitoring stopped.",
        })

    except Exception as exc:
        _update_camera_status(session_id, {
            "state": "error",
            "message": str(exc),
        })



def _get_job(job_id: str, user_id: int) -> dict:
    with jobs_lock:
        job = jobs.get(job_id)
        if not job or job["owner_id"] != user_id:
            raise HTTPException(status_code=404, detail="Job not found.")
        snapshot = dict(job)
        snapshot["live_alerts"] = list(job.get("live_alerts", []))
    return snapshot


async def _save_video(upload: UploadFile, destination: Path) -> None:
    original_name = Path(upload.filename or "").name
    suffix = Path(original_name).suffix.lower()
    if suffix not in ALLOWED_EXTENSIONS:
        raise HTTPException(
            status_code=400,
            detail="Unsupported file type. Use MP4, MOV, AVI, or MKV.",
        )
    received = 0
    try:
        with destination.open("wb") as target:
            while chunk := await upload.read(1024 * 1024):
                received += len(chunk)
                if received > MAX_UPLOAD_BYTES:
                    raise HTTPException(
                        status_code=413,
                        detail="Video too large. Maximum size is 250 MiB.",
                    )
                target.write(chunk)
        if received == 0:
            raise HTTPException(status_code=400, detail="Uploaded video is empty.")
    except Exception:
        destination.unlink(missing_ok=True)
        raise
    finally:
        await upload.close()


def _inspect_video_or_400(path: Path) -> dict:
    import cv2
    capture = cv2.VideoCapture(str(path))
    try:
        if not capture.isOpened():
            raise HTTPException(
                status_code=400,
                detail="OpenCV could not open the uploaded video. Try an H.264 MP4.",
            )
        fps = float(capture.get(cv2.CAP_PROP_FPS))
        frames = int(capture.get(cv2.CAP_PROP_FRAME_COUNT))
        width = int(capture.get(cv2.CAP_PROP_FRAME_WIDTH))
        height = int(capture.get(cv2.CAP_PROP_FRAME_HEIGHT))
        if fps <= 0 or width <= 0 or height <= 0:
            raise HTTPException(status_code=400, detail="Video has invalid FPS or dimensions.")
        return {
            "filename": path.name,
            "width": width,
            "height": height,
            "fps": round(fps, 3),
            "total_frames": frames if frames > 0 else None,
            "duration_seconds": round(frames / fps, 2) if frames > 0 else None,
        }
    finally:
        capture.release()


def _run_detection(
    job_id: str,
    input_path: Path,
    output_path: Path,
    report_path: Path,
    confidence: float,
    sampling_interval_seconds: float,
):
    try:
        _update_job(job_id, status="processing", progress=0)
        result = run_incremental_speciesnet_video(
            input_path,
            output_path,
            report_path,
            confidence_threshold=confidence,
            species_confidence_threshold=confidence,
            sampling_interval_seconds=sampling_interval_seconds,
            country=COUNTRY_CODE,
            progress_callback=lambda pct: _update_job(job_id, progress=pct),
            alert_callback=lambda detection: _record_live_alert(job_id, detection),
        )
        _update_job(job_id, status="completed", progress=100, result=result)
    except Exception as exc:
        output_path.unlink(missing_ok=True)
        report_path.unlink(missing_ok=True)
        _update_job(job_id, status="failed", progress=0, error=str(exc))
    finally:
        # Keep completed output/report; the source upload is no longer needed.
        input_path.unlink(missing_ok=True)


@app.get("/", tags=["01. System & Health"], summary="API Information")
def index():
    return {"message": "WildlifeWatch API", "documentation": "/docs"}


@app.get("/api/health", tags=["01. System & Health"], summary="System and Model Health")
def health():
    available = incremental_pipeline_available()
    try:
        import torch
        gpu = bool(torch.cuda.is_available())
        torch_cuda = torch.version.cuda
    except Exception:
        gpu, torch_cuda = False, None
    return {
        "status": "ok",
        "pipeline_available": available,
        "model": MODEL_DESCRIPTION,
        "target_species": list(TARGET_SPECIES),
        "device": "cuda:0" if gpu else "cpu",
        "torch_cuda_version": torch_cuda,
        "inference_backend": "MegaDetector + SpeciesNet",
        "message": (
            "Pretrained pipeline ready."
            if available else
            "Pretrained pipeline packages are missing. Install backend/requirements.txt "
            "in the active leopard_env environment."
        ),
    }


@app.post("/api/auth/register", status_code=201, tags=["02. Authentication & Accounts"], summary="Register Account")
def register_account(data: RegisterInput, response: Response, request: Request):
    return create_user_and_session(data, response, request)


@app.post("/api/auth/login", tags=["02. Authentication & Accounts"], summary="User Login")
def sign_in(data: LoginInput, response: Response, request: Request):
    return login_user(data, response, request)


@app.post("/api/auth/recover", tags=["02. Authentication & Accounts"], summary="Recover Account")
def recover_local_account(data: RecoverInput, request: Request):
    return recover_password(data, request)


@app.get("/api/auth/me", tags=["02. Authentication & Accounts"], summary="Get Current User")
def signed_in_user(user: dict = Depends(current_user)):
    return {"user": user}


@app.post("/api/auth/logout", tags=["02. Authentication & Accounts"], summary="User Logout")
def sign_out(request: Request, response: Response, user: dict = Depends(current_user)):
    return logout_user(request, response, user)


@app.post("/api/videos/inspect", tags=["03. Video Analysis"], summary="Inspect Uploaded Video")
async def inspect_video(
    request: Request,
    file: UploadFile = File(...),
    user: dict = Depends(current_user),
):
    _validate_origin(request)
    original_name = Path(file.filename or "").name
    destination = UPLOAD_DIR / f"inspect_{uuid4().hex}{Path(original_name).suffix.lower()}"
    try:
        await _save_video(file, destination)
        info = _inspect_video_or_400(destination)
        info["original_filename"] = original_name
        info["message"] = "Video decoded successfully. No AI detection was run."
        return info
    finally:
        destination.unlink(missing_ok=True)


@app.post("/api/videos/process", status_code=202, tags=["03. Video Analysis"], summary="Start Video Detection")
async def start_video_detection(
    request: Request,
    file: UploadFile = File(...),
    confidence: float = Form(DEFAULT_CONFIDENCE, ge=0.10, le=0.95),
    # Keep the legacy field so the current frontend does not break.
    frame_stride: int = Form(2, ge=1, le=5),
    sampling_interval_seconds: float | None = Form(None, ge=0.5, le=30.0),
    user: dict = Depends(current_user),
):
    _validate_origin(request)
    if not incremental_pipeline_available():
        raise HTTPException(
            status_code=503,
            detail=(
                "Pretrained MegaDetector + SpeciesNet pipeline is not installed. "
                "Install the packages from backend/requirements.txt in leopard_env."
            ),
        )

    original_name = Path(file.filename or "").name
    job_id = uuid4().hex
    extension = Path(original_name).suffix.lower()
    input_path = UPLOAD_DIR / f"{job_id}{extension}"
    output_path = OUTPUT_DIR / f"{job_id}_annotated.mp4"
    report_path = OUTPUT_DIR / f"{job_id}_report.json"

    await _save_video(file, input_path)
    try:
        video_info = _inspect_video_or_400(input_path)
    except Exception:
        input_path.unlink(missing_ok=True)
        raise

    # New clients can send sampling_interval_seconds. Older clients continue
    # to work; their frame_stride value is interpreted as the sampling interval.
    sampling_seconds = (
        float(sampling_interval_seconds)
        if sampling_interval_seconds is not None
        else float(frame_stride)
    )
    with jobs_lock:
        jobs[job_id] = {
            "job_id": job_id,
            "owner_id": user["id"],
            "status": "queued",
            "progress": 0,
            "original_filename": original_name,
            "created_at": _now(),
            "updated_at": _now(),
            "result": None,
            "live_alerts": [],
            "error": None,
            "video_info": video_info,
            "model": MODEL_DESCRIPTION,
            "target_species": list(TARGET_SPECIES),
        }

    executor.submit(
        _run_detection,
        job_id,
        input_path,
        output_path,
        report_path,
        confidence,
        sampling_seconds,
    )
    return {
        "job_id": job_id,
        "status": "queued",
        "status_url": f"/api/jobs/{job_id}",
    }


@app.post("/api/camera/start", status_code=202, tags=["04. Live Camera Monitoring"], summary="Start Live Camera Monitoring")
def start_camera_monitoring(
    data: CameraStartInput,
    request: Request,
    user: dict = Depends(current_user),
):
    global camera_session

    _validate_origin(request)

    if not incremental_pipeline_available():
        raise HTTPException(
            status_code=503,
            detail="MegaDetector + SpeciesNet pipeline is unavailable.",
        )

    url = data.rtsp_url.strip()
    if not url.startswith(("rtsp://", "rtsps://")):
        raise HTTPException(
            status_code=400,
            detail="Enter a valid RTSP or RTSPS CCTV stream URL.",
        )
    source = url

    with camera_lock:
        if camera_session and camera_session["state"] not in (
            "stopped", "error"
        ):
            raise HTTPException(
                status_code=409,
                detail="A camera monitoring session is already active.",
            )

        session_id = uuid4().hex
        stop_event = Event()

        camera_session = {
            "session_id": session_id,
            "owner_id": user["id"],
            "state": "starting",
            "source_type": "rtsp",
            "message": "Camera session starting.",
            "alerts": [],
            "created_at": _now(),
            "updated_at": _now(),
            "stop_event": stop_event,
        }

        camera_executor.submit(
            _run_camera_session,
            session_id,
            source,
            stop_event,
            data.confidence,
            data.sampling_interval_seconds,
        )

    return {
        "session_id": session_id,
        "state": "starting",
        "message": "Camera monitoring is starting.",
    }


@app.get("/api/camera/status", tags=["04. Live Camera Monitoring"], summary="Get Camera Monitoring Status")
def camera_status(
    after_id: int = 0,
    user: dict = Depends(current_user),
):
    with camera_lock:
        session = camera_session

        if not session or session["owner_id"] != user["id"]:
            return {
                "state": "stopped",
                "alerts": [],
                "message": "No camera session is active.",
            }

        return {
            "session_id": session["session_id"],
            "state": session["state"],
            "message": session.get("message"),
            "source_type": session["source_type"],
            "updated_at": session["updated_at"],
            "alerts": [
                alert for alert in session["alerts"]
                if alert["id"] > after_id
            ],
        }


@app.post("/api/camera/stop", tags=["04. Live Camera Monitoring"], summary="Stop Live Camera Monitoring")
def stop_camera_monitoring(
    request: Request,
    user: dict = Depends(current_user),
):
    _validate_origin(request)

    with camera_lock:
        session = camera_session

        if not session or session["owner_id"] != user["id"]:
            raise HTTPException(
                status_code=404,
                detail="Camera session not found.",
            )

        session["stop_event"].set()
        session["state"] = "stopping"
        session["message"] = "Stopping camera monitoring."
        session["updated_at"] = _now()

    return {
        "state": "stopping",
        "message": "Camera stop requested.",
    }


@app.get("/api/jobs/{job_id}", tags=["05. Detection Jobs & Results"], summary="Get Detection Job Status")
def job_status(job_id: str, user: dict = Depends(current_user)):
    job = _get_job(job_id, user["id"])
    job.pop("owner_id", None)
    if job["status"] == "completed":
        job["video_url"] = f"/api/jobs/{job_id}/video"
        job["report_url"] = f"/api/jobs/{job_id}/report"
    return job


class VerifiedCountInput(BaseModel):
    count: int = Field(ge=0, le=10000)


@app.post("/api/jobs/{job_id}/verify-animal-count", tags=["05. Detection Jobs & Results"], summary="Verify Animal Count")
def verify_animal_count(
    job_id: str,
    data: VerifiedCountInput,
    request: Request,
    user: dict = Depends(current_user),
):
    _validate_origin(request)
    with jobs_lock:
        job = jobs.get(job_id)
        if job is None or job["owner_id"] != user["id"]:
            raise HTTPException(status_code=404, detail="Job not found.")
        if job["status"] != "completed" or job.get("result") is None:
            raise HTTPException(status_code=409, detail="Analysis is not completed yet.")

        report_path = OUTPUT_DIR / f"{job_id}_report.json"
        if not report_path.is_file():
            raise HTTPException(status_code=404, detail="Report not found.")

        report = json.loads(report_path.read_text(encoding="utf-8"))
        report["verified_unique_animals"] = data.count
        report["verification_method"] = "human_video_review"
        report["verified_at"] = _now()
        tmp_path = report_path.with_name(report_path.name + ".tmp")
        try:
            tmp_path.write_text(json.dumps(report, indent=2), encoding="utf-8")
            tmp_path.replace(report_path)
        finally:
            tmp_path.unlink(missing_ok=True)
        job["result"] = report
        job["updated_at"] = _now()
    return {
        "result": report,
        "message": "Human-reviewed count saved to JSON report.",
    }


@app.get("/api/jobs/{job_id}/video", tags=["05. Detection Jobs & Results"], summary="Get Annotated Video")
def annotated_video(job_id: str, user: dict = Depends(current_user)):
    job = _get_job(job_id, user["id"])
    if job["status"] != "completed":
        raise HTTPException(409, "Video not ready yet.")
    output = OUTPUT_DIR / f"{job_id}_annotated.mp4"
    if not output.is_file():
        raise HTTPException(404, "Output video not found.")
    return FileResponse(
        output,
        media_type="video/mp4",
        filename=output.name,
        content_disposition_type="inline",
    )


@app.get("/api/jobs/{job_id}/report", tags=["05. Detection Jobs & Results"], summary="Get Detection Report")
def json_report(job_id: str, user: dict = Depends(current_user)):
    job = _get_job(job_id, user["id"])
    if job["status"] != "completed":
        raise HTTPException(409, "Report not ready yet.")
    report = OUTPUT_DIR / f"{job_id}_report.json"
    if not report.is_file():
        raise HTTPException(404, "Report not found.")
    return FileResponse(report, media_type="application/json", filename=report.name)
