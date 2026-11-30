"""SpeciesNet + MegaDetector video processing for WildlifeWatch.

This module can:
1. Convert an existing MegaDetector/SpeciesNet JSON result into an annotated MP4
   and a WildlifeWatch-compatible report (no model rerun).
2. Run the pretrained MegaDetector + SpeciesNet CLI on a single uploaded video,
   then produce the same annotated MP4 and report.

"""
from __future__ import annotations

from collections import Counter, defaultdict
import importlib.util
import json
import math
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import shutil
from typing import Callable

import cv2


TARGET_SPECIES = ("Leopard", "Wild Boar", "Striped Hyena")
MODEL_DESCRIPTION = "MegaDetector v5a + SpeciesNet v4.0.3a"


def speciesnet_pipeline_available() -> bool:
    """Return whether both required Python packages are installed."""
    return (
        importlib.util.find_spec("megadetector") is not None
        and importlib.util.find_spec("speciesnet") is not None
    )


def _clock(seconds: float) -> str:
    total = max(0, int(seconds))
    return f"{total // 3600:02d}:{(total // 60) % 60:02d}:{total % 60:02d}"


def _normalise_text(value: str) -> str:
    return re.sub(r"[^a-z0-9]+", " ", str(value).casefold()).strip()


def _canonical_species(
    category_name: str,
    category_description: str = "",
) -> str | None:
    """Map SpeciesNet's final common/scientific label to WildlifeWatch classes."""
    common = _normalise_text(category_name)
    scientific = _normalise_text(category_description)
    combined = f"{common} {scientific}"

    if "leopard" in common or "panthera pardus" in scientific:
        return "Leopard"

    # Do not map generic 'hyena' to the target: WildlifeWatch needs striped hyena.
    if (
        "striped hyena" in common
        or "striped hyaena" in common
        or "hyaena hyaena" in scientific
    ):
        return "Striped Hyena"

    # Require the common label to say wild boar. Sus scrofa alone can also
    # refer to domestic pigs, so scientific name alone is not sufficient.
    if "wild boar" in common or "wild boar" in combined:
        return "Wild Boar"

    return None


def _resolve_video_record(data: dict, input_path: Path) -> dict:
    images = data.get("images")
    if not isinstance(images, list):
        raise ValueError("SpeciesNet JSON is missing its 'images' list.")

    matches = [
        item for item in images
        if Path(str(item.get("file", ""))).name.casefold() == input_path.name.casefold()
    ]
    if len(matches) == 1:
        return matches[0]
    if len(images) == 1:
        return images[0]
    if not matches:
        raise ValueError(
            f"Could not find {input_path.name!r} in the SpeciesNet JSON 'images' list."
        )
    raise ValueError("More than one matching video record was found in the SpeciesNet JSON.")


def _load_target_detections(
    data: dict,
    video_record: dict,
    width: int,
    height: int,
    detection_confidence_threshold: float,
    species_confidence_threshold: float = 0.45,
) -> tuple[dict[int, list[dict]], dict[int, list[dict]], list[int], list[dict], list[dict]]:
    """Separate confirmed target species from animal detections needing review."""
    categories = {
        str(key): str(value)
        for key, value in (data.get("classification_categories") or {}).items()
    }
    descriptions = {
        str(key): str(value)
        for key, value in (data.get("classification_category_descriptions") or {}).items()
    }

    target_by_frame: dict[int, list[dict]] = defaultdict(list)
    unclassified_by_frame: dict[int, list[dict]] = defaultdict(list)
    target_audit: list[dict] = []
    unclassified_audit: list[dict] = []
    all_detections = video_record.get("detections") or []
    fps = float(video_record.get("frame_rate") or 1.0)

    for detection in all_detections:
        detection_confidence = float(detection.get("conf") or 0.0)
        if detection_confidence < detection_confidence_threshold:
            continue

        frame_number = detection.get("frame_number")
        bbox = detection.get("bbox")
        if frame_number is None or not isinstance(bbox, list) or len(bbox) != 4:
            continue

        x, y, box_width, box_height = (float(value) for value in bbox)
        x1 = max(0, min(width - 1, round(x * width)))
        y1 = max(0, min(height - 1, round(y * height)))
        x2 = max(0, min(width - 1, round((x + box_width) * width)))
        y2 = max(0, min(height - 1, round((y + box_height) * height)))
        if x2 <= x1 or y2 <= y1:
            continue

        classifications = detection.get("classifications") or []
        class_id = str(classifications[0][0]) if classifications else None
        species_confidence = float(classifications[0][1]) if classifications else 0.0
        category_name = categories.get(class_id, f"unknown_{class_id}") if class_id else "unclassified"
        category_description = descriptions.get(class_id, "") if class_id else ""
        species = _canonical_species(category_name, category_description)

        raw_predictions = detection.get("raw_classifications") or []
        raw_top_name = None
        if raw_predictions:
            raw_id = str(raw_predictions[0][0])
            raw_top_name = categories.get(raw_id, f"unknown_{raw_id}")

        item = {
            "x1": x1, "y1": y1, "x2": x2, "y2": y2,
            "species": species or "Unclassified Animal",
            "class_name": species or "Unclassified Animal",
            "confidence": species_confidence,
            "species_confidence": species_confidence,
            "detection_confidence": detection_confidence,
            "track_id": None,
            "raw_top_prediction": raw_top_name,
            "model_top_prediction": category_name,
            "frame_number": int(frame_number),
        }
        common_record = {
            "frame_number": int(frame_number),
            "timestamp": _clock(int(frame_number) / fps),
            "model_top_prediction": category_name,
            "raw_top_prediction": raw_top_name,
            "species_confidence": round(species_confidence, 4),
            "detection_confidence": round(detection_confidence, 4),
            "bbox_xyxy_pixels": [x1, y1, x2, y2],
        }

        if species and species_confidence >= species_confidence_threshold:
            item["species"] = species
            item["class_name"] = species
            target_by_frame[int(frame_number)].append(item)
            target_audit.append({**common_record, "species": species})
        else:
            reason = (
                "below_species_confidence_threshold"
                if species else "not_one_of_target_species_or_unresolved"
            )
            item["review_reason"] = reason
            unclassified_by_frame[int(frame_number)].append(item)
            unclassified_audit.append({
                **common_record,
                "species": None,
                "status": "unclassified_animal",
                "review_reason": reason,
            })

    processed_frames = video_record.get("frames_processed") or []
    frame_indices = sorted({
        int(frame) for frame in processed_frames
        if isinstance(frame, (int, float)) and int(frame) >= 0
    })
    if not frame_indices:
        frame_indices = sorted({
            int(item["frame_number"])
            for item in all_detections if item.get("frame_number") is not None
        })

    return target_by_frame, unclassified_by_frame, frame_indices, target_audit, unclassified_audit


def _draw_frame(
    frame,
    detections: list[dict],
    seconds: float,
    unclassified_detections: list[dict] | None = None,
):
    color_map = {
        "Leopard": (0, 220, 80),
        "Wild Boar": (200, 50, 200),
        "Striped Hyena": (255, 165, 0),
    }

    for detection in detections:
        x1, y1, x2, y2 = (detection[key] for key in ("x1", "y1", "x2", "y2"))
        species = detection["species"]
        color = color_map.get(species, (0, 220, 80))
        label = f"{species.upper()} {detection['species_confidence'] * 100:.1f}%"
        cv2.rectangle(frame, (x1, y1), (x2, y2), color, 2)
        cv2.putText(frame, label, (x1, max(22, y1 - 8)),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.62, color, 2)

    # These are animal detections, not confirmed target-species identifications.
    for detection in unclassified_detections or []:
        x1, y1, x2, y2 = (detection[key] for key in ("x1", "y1", "x2", "y2"))
        color = (0, 190, 255)  # amber
        label = f"UNCLASSIFIED ANIMAL | MD {detection['detection_confidence'] * 100:.1f}%"
        cv2.rectangle(frame, (x1, y1), (x2, y2), color, 2)
        cv2.putText(frame, label, (x1, max(22, y1 - 8)),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.55, color, 2)

    cv2.putText(frame, _clock(seconds), (12, 30),
                cv2.FONT_HERSHEY_SIMPLEX, 0.75, (255, 255, 255), 2)
    return frame


def _build_events(
    by_frame: dict[int, list[dict]],
    fps: float,
    sampling_interval_seconds: float,
    alert_callback: Callable[[dict], None] | None,
) -> list[dict]:
    sightings: dict[str, list[tuple[float, dict]]] = defaultdict(list)
    for frame_number, detections in by_frame.items():
        seconds = frame_number / fps
        for detection in detections:
            sightings[detection["species"]].append((seconds, detection))

    max_gap = max(1.5, sampling_interval_seconds * 1.6)
    events: list[dict] = []

    for species, entries in sightings.items():
        entries.sort(key=lambda item: item[0])
        current = None
        last_seen = None

        for seconds, detection in entries:
            if current is None or last_seen is None or seconds - last_seen > max_gap:
                if current is not None:
                    events.append(current)
                current = {
                    "species": species,
                    "start_seconds": round(seconds, 2),
                    "end_seconds": round(seconds, 2),
                    "max_confidence": detection["species_confidence"],
                    "max_detection_confidence": detection["detection_confidence"],
                    "detection_count": 1,
                    "sample_frames": [detection["frame_number"]],
                }
                if alert_callback is not None:
                    alert_callback({
                        "species": species,
                        "video_seconds": round(seconds, 2),
                        "video_timestamp": _clock(seconds),
                    })
            else:
                current["end_seconds"] = round(seconds, 2)
                current["max_confidence"] = max(
                    current["max_confidence"], detection["species_confidence"]
                )
                current["max_detection_confidence"] = max(
                    current["max_detection_confidence"],
                    detection["detection_confidence"],
                )
                current["detection_count"] += 1
                current["sample_frames"].append(detection["frame_number"])

            last_seen = seconds

        if current is not None:
            events.append(current)

    events.sort(key=lambda item: item["start_seconds"])
    for event in events:
        event["start_timestamp"] = _clock(event["start_seconds"])
        event["end_timestamp"] = _clock(event["end_seconds"])
        event["max_confidence"] = round(event["max_confidence"], 4)
        event["max_detection_confidence"] = round(
            event["max_detection_confidence"], 4
        )
    return events


def process_speciesnet_results(
    input_path: Path,
    results_json_path: Path,
    output_path: Path,
    report_path: Path,
    *,
    confidence_threshold: float = 0.45,
    species_confidence_threshold: float = 0.45,
    sampling_interval_seconds: float = 2.0,
    progress_callback: Callable[[int], None] | None = None,
    alert_callback: Callable[[dict], None] | None = None,
) -> dict:
    """Render an existing SpeciesNet JSON result; does not rerun inference."""
    input_path = Path(input_path)
    results_json_path = Path(results_json_path)
    output_path = Path(output_path)
    report_path = Path(report_path)

    if not input_path.is_file():
        raise FileNotFoundError(f"Input video not found: {input_path}")
    if not results_json_path.is_file():
        raise FileNotFoundError(f"SpeciesNet results not found: {results_json_path}")

    info_capture = cv2.VideoCapture(str(input_path))
    if not info_capture.isOpened():
        raise ValueError("OpenCV could not open the input video.")

    fps = float(info_capture.get(cv2.CAP_PROP_FPS))
    total_frames = int(info_capture.get(cv2.CAP_PROP_FRAME_COUNT))
    width = int(info_capture.get(cv2.CAP_PROP_FRAME_WIDTH))
    height = int(info_capture.get(cv2.CAP_PROP_FRAME_HEIGHT))
    if not math.isfinite(fps) or fps <= 0 or width <= 0 or height <= 0:
        info_capture.release()
        raise ValueError("Input video has invalid FPS or dimensions.")

    data = json.loads(results_json_path.read_text(encoding="utf-8"))
    video_record = _resolve_video_record(data, input_path)
    result_fps = float(video_record.get("frame_rate") or fps)

    by_frame, unclassified_by_frame, processed_frames, audit_records, unclassified_audit = (
        _load_target_detections(
            data, video_record, width, height, confidence_threshold,
            species_confidence_threshold,
        )
    )
    if not processed_frames:
        processed_frames = sorted(set(by_frame) | set(unclassified_by_frame))

    events = _build_events(
        by_frame, result_fps, sampling_interval_seconds, alert_callback
    )

    raw_output_path = output_path.with_name(output_path.stem + "_raw.mp4")
    writer = cv2.VideoWriter(
        str(raw_output_path),
        cv2.VideoWriter_fourcc(*"mp4v"),
        fps,
        (width, height),
    )
    if not writer.isOpened():
        info_capture.release()
        raise RuntimeError("Could not create annotated MP4 with the available codec.")

    processed_set = set(processed_frames)
    # Show a sampled detection for at most one second. This avoids displaying a
    # stale bounding box throughout the gap before the next sampled frame.
    hold_frames = max(1, int(fps * min(1.0, sampling_interval_seconds)))
    active_boxes: list[dict] = []
    active_unclassified_boxes: list[dict] = []
    active_until = -1
    frame_index = 0

    try:
        while True:
            ok, frame = info_capture.read()
            if not ok:
                break

            if frame_index in processed_set:
                active_boxes = by_frame.get(frame_index, [])
                active_unclassified_boxes = unclassified_by_frame.get(frame_index, [])
                has_boxes = bool(active_boxes or active_unclassified_boxes)
                active_until = frame_index + hold_frames - 1 if has_boxes else frame_index - 1
            elif frame_index > active_until:
                active_boxes = []
                active_unclassified_boxes = []

            frame = _draw_frame(
                frame,
                active_boxes if frame_index <= active_until else [],
                frame_index / fps,
                active_unclassified_boxes if frame_index <= active_until else [],
            )
            writer.write(frame)
            frame_index += 1

            if progress_callback and frame_index % 20 == 0 and total_frames > 0:
                render_progress = int(70 + 28 * frame_index / total_frames)
                progress_callback(min(98, render_progress))
    finally:
        info_capture.release()
        writer.release()

    if frame_index == 0:
        raw_output_path.unlink(missing_ok=True)
        raise ValueError("The input video contains no decodable frames.")

    try:
        import imageio_ffmpeg

        ffmpeg_exe = imageio_ffmpeg.get_ffmpeg_exe()
        subprocess.run(
            [
                ffmpeg_exe, "-y", "-loglevel", "error",
                "-i", str(raw_output_path),
                "-c:v", "libx264", "-preset", "veryfast", "-crf", "24",
                "-pix_fmt", "yuv420p", "-movflags", "+faststart",
                str(output_path),
            ],
            check=True,
            capture_output=True,
            timeout=600,
        )
        raw_output_path.unlink(missing_ok=True)
    except (ImportError, OSError, subprocess.SubprocessError):
        output_path.unlink(missing_ok=True)
        raw_output_path.replace(output_path)

    all_target_detections = [
        detection for frame_detections in by_frame.values()
        for detection in frame_detections
    ]
    all_unclassified_detections = [
        detection for frame_detections in unclassified_by_frame.values()
        for detection in frame_detections
    ]
    species_counts = Counter(
        detection["species"] for detection in all_target_detections
    )
    species_summary = []
    for species in TARGET_SPECIES:
        matching = [
            detection for detection in all_target_detections
            if detection["species"] == species
        ]
        if matching:
            species_summary.append({
                "species": species,
                "detections": len(matching),
                "highest_species_confidence": round(
                    max(item["species_confidence"] for item in matching), 4
                ),
                "highest_detection_confidence": round(
                    max(item["detection_confidence"] for item in matching), 4
                ),
            })

    first_detection_seconds = (
        min(by_frame.keys()) / result_fps if by_frame else None
    )
    maximum_species_confidence = (
        max(item["species_confidence"] for item in all_target_detections)
        if all_target_detections else None
    )
    maximum_detection_confidence = (
        max(item["detection_confidence"] for item in all_target_detections)
        if all_target_detections else None
    )
    max_simultaneous = max(
        (len(items) for items in by_frame.values()), default=0
    )

    try:
        import torch
        device = "cuda:0" if torch.cuda.is_available() else "cpu"
    except Exception:
        device = "unknown"

    report = {
        "source_video": input_path.name,
        "output_video": output_path.name,
        "device": device,
        "model": MODEL_DESCRIPTION,
        "classifier": (data.get("info") or {}).get("classifier", "SpeciesNet"),
        "detector": (data.get("info") or {}).get("detector", "MegaDetector"),
        "country_geofence": "IND",
        "classification_source": (
            "Final SpeciesNet classifications after country geofencing/roll-up. "
            "Raw classifications are retained separately for audit."
        ),
        "confidence_threshold": confidence_threshold,
        "species_confidence_threshold": species_confidence_threshold,
        "sampling_interval_seconds": sampling_interval_seconds,
        "duration_seconds": round(frame_index / fps, 2),
        "fps": round(fps, 3),
        "resolution": f"{width}x{height}",
        "total_frames": frame_index,
        "frames_analyzed": len(processed_frames),
        "frames_with_wildlife": len(set(by_frame) | set(unclassified_by_frame)),
        "frames_with_target_species": len(by_frame),
        "frames_with_unclassified_animals": len(unclassified_by_frame),
        "target_detection_count": len(all_target_detections),
        "unclassified_animal_detection_count": len(all_unclassified_detections),
        "unclassified_animal_records": unclassified_audit,
        "presence_event_count": len(events),
        "wildlife_alert": {
            "detected": bool(events),
            "first_detection_timestamp": (
                _clock(first_detection_seconds)
                if first_detection_seconds is not None else None
            ),
            "source": "model_prediction",
            "timing": "during_video_analysis",
        },
        "verified_unique_animals": None,
        "verification_method": None,
        "max_simultaneous_animals": max_simultaneous,
        "maximum_confidence": (
            round(maximum_species_confidence, 4)
            if maximum_species_confidence is not None else None
        ),
        "maximum_detection_confidence": (
            round(maximum_detection_confidence, 4)
            if maximum_detection_confidence is not None else None
        ),
        "species_summary": species_summary,
        "events": events,
        "detection_records": audit_records,
        "note": (
            "Target detections are model predictions from sampled video frames. "
            "Unclassified animal boxes are MegaDetector animal detections that were "
            "not confirmed as one of the target species by SpeciesNet. "
            "Detection counts, presence events, and simultaneous detections "
            "are not verified unique-animal counts. Review the video before "
            "recording a verified count."
        ),
    }

    report_path.parent.mkdir(parents=True, exist_ok=True)
    report_path.write_text(json.dumps(report, indent=2), encoding="utf-8")
    if progress_callback:
        progress_callback(100)
    return report


def run_speciesnet_video(
    input_path: Path,
    output_path: Path,
    report_path: Path,
    *,
    confidence_threshold: float = 0.45,
    species_confidence_threshold: float = 0.45,
    sampling_interval_seconds: float = 2.0,
    country: str = "IND",
    progress_callback: Callable[[int], None] | None = None,
    alert_callback: Callable[[dict], None] | None = None,
) -> dict:
    """Run MegaDetector + SpeciesNet on one video and render WildlifeWatch output."""
    input_path = Path(input_path)
    output_path = Path(output_path)
    report_path = Path(report_path)

    if not speciesnet_pipeline_available():
        raise RuntimeError(
            "Pretrained pipeline is unavailable. Install 'megadetector' and 'speciesnet' "
            "in the active leopard_env environment."
        )
    if not input_path.is_file():
        raise FileNotFoundError(f"Input video not found: {input_path}")

    output_path.parent.mkdir(parents=True, exist_ok=True)
    results_json_path = report_path.with_name(report_path.stem + "_speciesnet.json")

    # The CLI accepts an input directory. Stage only this job's video so it
    # cannot accidentally analyze other uploads in the shared uploads folder.
    with tempfile.TemporaryDirectory(prefix="speciesnet_job_") as staging_dir:
        staged_video = Path(staging_dir) / input_path.name
        shutil.copy2(input_path, staged_video)
        command = [
            sys.executable,
            "-m", "megadetector.detection.run_md_and_speciesnet",
            str(staging_dir),
            str(results_json_path),
            "--country", country,
            "--time_sample", str(float(sampling_interval_seconds)),
            "--detection_confidence_threshold_for_output",
            str(float(confidence_threshold)),
            "--include_raw_classifications",
            "--skip_images",
        ]

        if progress_callback:
            progress_callback(10)

        completed = subprocess.run(
            command,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=3600,
        )
        if completed.returncode != 0:
            details = (completed.stderr or completed.stdout or "").strip()
            raise RuntimeError(
                "MegaDetector/SpeciesNet failed. "
                + details[-5000:]
            )

        if not results_json_path.is_file():
            raise RuntimeError(
                "MegaDetector/SpeciesNet finished without creating its JSON results file."
            )

    if progress_callback:
        progress_callback(70)

    return process_speciesnet_results(
        input_path,
        results_json_path,
        output_path,
        report_path,
        confidence_threshold=confidence_threshold,
        species_confidence_threshold=species_confidence_threshold,
        sampling_interval_seconds=sampling_interval_seconds,
        progress_callback=progress_callback,
        alert_callback=alert_callback,
    )
