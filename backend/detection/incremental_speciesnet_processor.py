
"""Incremental MegaDetector + SpeciesNet video processor.

This is an isolated replacement candidate. It does not modify the existing
speciesnet_video_processor.py module.
"""
from __future__ import annotations

from collections import Counter
import json
import math
from pathlib import Path
import re
import warnings
import os
import subprocess
from typing import Callable
from threading import Lock

import cv2

TARGET_SPECIES = ("Leopard", "Wild Boar", "Striped Hyena")
MODEL_DESCRIPTION = "MegaDetector v5a + SpeciesNet v4.0.3a"
CLASSIFIER_MODEL = "kaggle:google/speciesnet/pyTorch/v4.0.3a/1"


# Reuse heavyweight models across uploaded-video jobs and RTSP sessions.
# The cache is process-local and is cleared automatically when the backend restarts.
_MODEL_CACHE: dict[tuple[str, str], tuple] = {}
_MODEL_CACHE_LOCK = Lock()


def _get_model_bundle(country: str = "IND"):
    """Return the shared detector/classifier/taxonomy resources for this device/country."""
    import torch
    from megadetector.detection import run_detector
    from megadetector.detection import run_md_and_speciesnet as md
    from speciesnet import SpeciesNetClassifier, SpeciesNetEnsemble

    device = "cuda" if torch.cuda.is_available() else "cpu"
    cache_key = (device, country or "")

    with _MODEL_CACHE_LOCK:
        bundle = _MODEL_CACHE.get(cache_key)
        if bundle is None:
            print(f"[MODEL] Loading MegaDetector + SpeciesNet once (device={device}, country={country})...")
            detector = run_detector.load_detector(
                "MDV5A",
                force_cpu=(device == "cpu"),
            )
            classifier = SpeciesNetClassifier(
                model_name=CLASSIFIER_MODEL,
                device=device,
            )
            ensemble = SpeciesNetEnsemble(
                model_name=CLASSIFIER_MODEL,
                geofence=(country is not None),
            )
            bundle = (
                detector,
                classifier,
                ensemble.taxonomy_map,
                ensemble.geofence_map,
                md,
                device,
            )
            _MODEL_CACHE[cache_key] = bundle
            print("[MODEL] Shared model bundle is ready.")
        return bundle


def _clock(seconds: float) -> str:
    total = max(0, int(seconds))
    return f"{total // 3600:02d}:{(total // 60) % 60:02d}:{total % 60:02d}"


def _normalise(value: str) -> str:
    return re.sub(r"[^a-z0-9]+", " ", str(value).casefold()).strip()


def _canonical_species(label: str) -> str | None:
    """Strictly map a final SpeciesNet label to one of our three targets."""
    name = _normalise(label)

    if "leopard" in name or "panthera pardus" in name:
        return "Leopard"

    if (
        "striped hyena" in name
        or "striped hyaena" in name
        or "hyaena hyaena" in name
    ):
        return "Striped Hyena"

    # Sus scrofa alone is deliberately NOT sufficient.
    if "wild boar" in name:
        return "Wild Boar"

    return None


def incremental_pipeline_available() -> bool:
    """Check whether the required packages are installed."""
    from importlib.util import find_spec

    return (
        find_spec("megadetector") is not None
        and find_spec("speciesnet") is not None
    )



def _convert_to_browser_mp4(output_path: Path) -> bool:
    """Convert annotated output to browser-compatible H.264 MP4."""
    temporary_path = output_path.with_name(
        output_path.stem + "_h264_tmp.mp4"
    )

    try:
        import imageio_ffmpeg

        ffmpeg = imageio_ffmpeg.get_ffmpeg_exe()
        command = [
            ffmpeg, "-y", "-i", str(output_path),
            "-map", "0:v:0",
            "-c:v", "libx264",
            "-preset", "fast",
            "-crf", "23",
            "-pix_fmt", "yuv420p",
            "-movflags", "+faststart",
            "-an",
            str(temporary_path),
        ]

        result = subprocess.run(
            command,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=3600,
        )

        if result.returncode != 0 or not temporary_path.is_file():
            raise RuntimeError(
                (result.stderr or "FFmpeg conversion failed.")[-3000:]
            )

        # Verify the converted file can actually be decoded.
        check = cv2.VideoCapture(str(temporary_path))
        valid = check.isOpened()
        if valid:
            valid, _ = check.read()
        check.release()

        if not valid:
            raise RuntimeError("Converted MP4 failed video decoding validation.")

        os.replace(temporary_path, output_path)
        print(f"[VIDEO] Browser-compatible H.264 output ready: {output_path}")
        return True

    except Exception as exc:
        print(
            "[VIDEO] WARNING: H.264 conversion failed; "
            f"keeping original annotated video. Details: {exc}"
        )
        return False

    finally:
        temporary_path.unlink(missing_ok=True)


def run_incremental_speciesnet_video(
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
    """Analyze sampled frames and issue alerts as soon as targets are confirmed."""

    input_path = Path(input_path)
    output_path = Path(output_path)
    report_path = Path(report_path)

    if not incremental_pipeline_available():
        raise RuntimeError("MegaDetector and SpeciesNet must be installed.")

    if not input_path.is_file():
        raise FileNotFoundError(f"Input video not found: {input_path}")

    if not 0.0 <= confidence_threshold <= 1.0:
        raise ValueError("confidence_threshold must be between 0 and 1.")

    if not 0.0 <= species_confidence_threshold <= 1.0:
        raise ValueError("species_confidence_threshold must be between 0 and 1.")

    if sampling_interval_seconds <= 0:
        raise ValueError("sampling_interval_seconds must be greater than zero.")

    # Suppress only the known warning from YOLOv5's compatibility import.
    warnings.filterwarnings(
        "ignore",
        message=r"pkg_resources is deprecated as an API.*",
        category=UserWarning,
    )

    from PIL import Image

    detector, classifier, taxonomy_map, geofence_map, md, device = (
        _get_model_bundle(country)
    )

    if progress_callback:
        progress_callback(5)

    if progress_callback:
        progress_callback(10)

    capture = cv2.VideoCapture(str(input_path))
    if not capture.isOpened():
        raise ValueError("OpenCV could not open the input video.")

    fps = float(capture.get(cv2.CAP_PROP_FPS))
    total_frames = int(capture.get(cv2.CAP_PROP_FRAME_COUNT))
    width = int(capture.get(cv2.CAP_PROP_FRAME_WIDTH))
    height = int(capture.get(cv2.CAP_PROP_FRAME_HEIGHT))

    if (
        not math.isfinite(fps) or fps <= 0
        or total_frames <= 0 or width <= 0 or height <= 0
    ):
        capture.release()
        raise ValueError("Input video has invalid FPS, frame count, or dimensions.")

    interval_frames = max(1, round(fps * sampling_interval_seconds))

    output_path.parent.mkdir(parents=True, exist_ok=True)
    report_path.parent.mkdir(parents=True, exist_ok=True)

    writer = cv2.VideoWriter(
        str(output_path),
        cv2.VideoWriter_fourcc(*"mp4v"),
        fps,
        (width, height),
    )

    if not writer.isOpened():
        capture.release()
        raise RuntimeError("Could not create the annotated output video.")

    all_results: dict = {}
    image_key = str(input_path.resolve())
    all_results[image_key] = {}

    target_records: list[dict] = []
    unclassified_records: list[dict] = []
    events: list[dict] = []
    species_counts = Counter()
    last_alert_seconds: dict[str, float] = {}

    sampled_frames = 0
    frames_with_animals = 0
    frames_with_targets = 0
    total_animal_detections = 0
    frame_index = 0

    # MegaDetector animal category is 1. Human category 2 is excluded.
    animal_category = "1"

    try:
        while True:
            ok, frame = capture.read()
            if not ok:
                break

            is_sample_frame = frame_index % interval_frames == 0
            frame_targets: list[dict] = []
            frame_unclassified: list[dict] = []

            if is_sample_frame:
                sampled_frames += 1

                rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
                pil_image = Image.fromarray(rgb)

                md_result = detector.generate_detections_one_image(
                    pil_image,
                    image_id=f"{input_path.name}_frame_{frame_index}",
                    detection_threshold=confidence_threshold,
                )

                detections = md_result.get("detections", [])
                animal_detections = [
                    (index, item)
                    for index, item in enumerate(detections)
                    if str(item.get("category")) == animal_category
                    and float(item.get("conf", 0.0)) >= confidence_threshold
                ]

                if animal_detections:
                    frames_with_animals += 1
                    total_animal_detections += len(animal_detections)

                # Classify crops from this sampled frame immediately.
                batch = md.CropBatch()
                detection_lookup: dict[int, dict] = {}

                for detection_index, detection in animal_detections:
                    bbox = detection.get("bbox")
                    if not isinstance(bbox, (list, tuple)) or len(bbox) != 4:
                        continue

                    x, y, box_width, box_height = map(float, bbox)

                    if (
                        box_width <= 0 or box_height <= 0
                        or x < 0 or y < 0
                        or x + box_width > 1.01
                        or y + box_height > 1.01
                    ):
                        continue

                    speciesnet_bbox = md.BBox(
                        xmin=x,
                        ymin=y,
                        width=box_width,
                        height=box_height,
                    )

                    try:
                        crop = classifier.preprocess(
                            pil_image,
                            bboxes=[speciesnet_bbox],
                            resize=True,
                        )
                    except Exception as exc:
                        unclassified_records.append({
                            "frame_number": frame_index,
                            "timestamp": _clock(frame_index / fps),
                            "status": "preprocessing_failed",
                            "reason": str(exc),
                        })
                        continue

                    if not crop:
                        continue

                    metadata = md.CropMetadata(
                        image_file=image_key,
                        detection_index=detection_index,
                        bbox=list(bbox),
                        original_width=width,
                        original_height=height,
                    )

                    batch.add_crop(crop, metadata)
                    detection_lookup[detection_index] = detection

                if len(batch) > 0:
                    md._process_classification_batch(
                        batch=batch,
                        classifier=classifier,
                        all_results=all_results,
                        enable_rollup=True,
                        taxonomy_map=taxonomy_map,
                        geofence_map=geofence_map,
                        country=country,
                    )

                for detection_index, detection in detection_lookup.items():
                    result = (
                        all_results.get(image_key, {}).get(detection_index, {})
                    )

                    if "failure" in result:
                        unclassified_records.append({
                            "frame_number": frame_index,
                            "timestamp": _clock(frame_index / fps),
                            "status": "classification_failed",
                            "reason": result["failure"],
                        })
                        continue

                    predictions = result.get("classifications") or []
                    if not predictions:
                        continue

                    predicted_label = str(predictions[0][0])
                    species_confidence = float(predictions[0][1])
                    detection_confidence = float(detection.get("conf", 0.0))

                    species = _canonical_species(predicted_label)

                    x, y, box_width, box_height = map(
                        float, detection["bbox"]
                    )
                    x1 = max(0, min(width - 1, round(x * width)))
                    y1 = max(0, min(height - 1, round(y * height)))
                    x2 = max(0, min(width - 1, round((x + box_width) * width)))
                    y2 = max(0, min(height - 1, round((y + box_height) * height)))

                    if x2 <= x1 or y2 <= y1:
                        continue

                    record = {
                        "frame_number": frame_index,
                        "timestamp": _clock(frame_index / fps),
                        "model_top_prediction": predicted_label,
                        "species_confidence": round(species_confidence, 4),
                        "detection_confidence": round(detection_confidence, 4),
                        "bbox_xyxy_pixels": [x1, y1, x2, y2],
                    }

                    if (
                        species in TARGET_SPECIES
                        and species_confidence >= species_confidence_threshold
                    ):
                        record["species"] = species
                        target_records.append(record)
                        species_counts[species] += 1

                        frame_targets.append({
                            **record,
                            "species": species,
                            "x1": x1, "y1": y1, "x2": x2, "y2": y2,
                        })

                        seconds = frame_index / fps
                        previous = last_alert_seconds.get(species)

                        if previous is None or (
                            seconds - previous > max(
                                1.5, sampling_interval_seconds * 1.6
                            )
                        ):
                            event = {
                                "species": species,
                                "start_seconds": round(seconds, 2),
                                "end_seconds": round(seconds, 2),
                                "start_timestamp": _clock(seconds),
                                "end_timestamp": _clock(seconds),
                                "max_confidence": round(species_confidence, 4),
                                "max_detection_confidence": round(
                                    detection_confidence, 4
                                ),
                                "detection_count": 1,
                                "sample_frames": [frame_index],
                            }
                            events.append(event)

                            if alert_callback:
                                try:
                                    alert_callback({
                                        "species": species,
                                        "video_seconds": round(seconds, 2),
                                        "video_timestamp": _clock(seconds),
                                    })
                                except Exception:
                                    # An alert delivery failure must not stop analysis.
                                    pass
                        else:
                            event = next(
                                (
                                    item for item in reversed(events)
                                    if item["species"] == species
                                    and item["start_seconds"] <= previous
                                ),
                                None,
                            )
                            if event:
                                event["end_seconds"] = round(seconds, 2)
                                event["end_timestamp"] = _clock(seconds)
                                event["max_confidence"] = max(
                                    event["max_confidence"], species_confidence
                                )
                                event["max_detection_confidence"] = max(
                                    event["max_detection_confidence"],
                                    detection_confidence,
                                )
                                event["detection_count"] += 1
                                event["sample_frames"].append(frame_index)

                        last_alert_seconds[species] = seconds

                    else:
                        reason = (
                            "below_species_confidence_threshold"
                            if species in TARGET_SPECIES
                            else "not_one_of_target_species_or_unresolved"
                        )
                        record.update({
                            "species": None,
                            "status": "unclassified_animal",
                            "review_reason": reason,
                        })
                        unclassified_records.append(record)

                        frame_unclassified.append({
                            **record,
                            "x1": x1, "y1": y1, "x2": x2, "y2": y2,
                        })

                if frame_targets:
                    frames_with_targets += 1

            # Draw only classifications confirmed for this sampled frame.
            for item in frame_targets:
                color = {
                    "Leopard": (0, 220, 80),
                    "Wild Boar": (200, 50, 200),
                    "Striped Hyena": (255, 165, 0),
                }[item["species"]]

                cv2.rectangle(
                    frame, (item["x1"], item["y1"]),
                    (item["x2"], item["y2"]), color, 2,
                )
                cv2.putText(
                    frame,
                    f"{item['species'].upper()} "
                    f"{item['species_confidence'] * 100:.1f}%",
                    (item["x1"], max(22, item["y1"] - 8)),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.6, color, 2,
                )

            for item in frame_unclassified:
                cv2.rectangle(
                    frame, (item["x1"], item["y1"]),
                    (item["x2"], item["y2"]), (0, 190, 255), 2,
                )
                cv2.putText(
                    frame, "UNCLASSIFIED ANIMAL",
                    (item["x1"], max(22, item["y1"] - 8)),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 190, 255), 2,
                )

            writer.write(frame)
            frame_index += 1

            if progress_callback and total_frames > 0 and frame_index % 10 == 0:
                progress_callback(
                    min(95, 10 + int(85 * frame_index / total_frames))
                )

    finally:
        capture.release()
        writer.release()

    if frame_index == 0:
        output_path.unlink(missing_ok=True)
        raise ValueError("The input video contains no decodable frames.")

    # Convert only after all annotated frames have been written.
    # Detection results and report data remain unchanged.
    _convert_to_browser_mp4(output_path)

    all_target_confidences = [
        item["species_confidence"] for item in target_records
    ]
    all_detection_confidences = [
        item["detection_confidence"] for item in target_records
    ]

    species_summary = [
        {
            "species": species,
            "detections": species_counts[species],
            "highest_species_confidence": round(
                max(
                    item["species_confidence"]
                    for item in target_records
                    if item["species"] == species
                ), 4
            ),
            "highest_detection_confidence": round(
                max(
                    item["detection_confidence"]
                    for item in target_records
                    if item["species"] == species
                ), 4
            ),
        }
        for species in TARGET_SPECIES
        if species_counts[species]
    ]

    report = {
        "source_video": input_path.name,
        "output_video": output_path.name,
        "device": device,
        "model": MODEL_DESCRIPTION,
        "classifier": "SpeciesNet v4.0.3a",
        "detector": "MegaDetector v5a.0.1",
        "country_geofence": country,
        "classification_source": (
            "SpeciesNet final classifications after geofencing and taxonomy roll-up."
        ),
        "confidence_threshold": confidence_threshold,
        "species_confidence_threshold": species_confidence_threshold,
        "sampling_interval_seconds": sampling_interval_seconds,
        "duration_seconds": round(frame_index / fps, 2),
        "fps": round(fps, 3),
        "resolution": f"{width}x{height}",
        "total_frames": frame_index,
        "frames_analyzed": sampled_frames,
        "frames_with_wildlife": frames_with_animals,
        "frames_with_target_species": frames_with_targets,
        "frames_with_unclassified_animals": len({
            item["frame_number"] for item in unclassified_records
            if "frame_number" in item
        }),
        "target_detection_count": len(target_records),
        "unclassified_animal_detection_count": len(unclassified_records),
        "unclassified_animal_records": unclassified_records,
        "presence_event_count": len(events),
        "wildlife_alert": {
            "detected": bool(events),
            "first_detection_timestamp": (
                events[0]["start_timestamp"] if events else None
            ),
            "source": "model_prediction",
            "timing": "during_video_analysis",
        },
        "verified_unique_animals": None,
        "verification_method": None,
        "max_simultaneous_animals": None,
        "maximum_confidence": (
            round(max(all_target_confidences), 4)
            if all_target_confidences else None
        ),
        "maximum_detection_confidence": (
            round(max(all_detection_confidences), 4)
            if all_detection_confidences else None
        ),
        "species_summary": species_summary,
        "events": events,
        "detection_records": target_records,
        "note": (
            "Predictions are based on sampled video frames. Detection counts and "
            "presence events are not verified unique-animal counts. "
            "Review the video before recording a verified count."
        ),
    }

    report_path.write_text(
        json.dumps(report, indent=2),
        encoding="utf-8",
    )

    if progress_callback:
        progress_callback(100)

    return report
