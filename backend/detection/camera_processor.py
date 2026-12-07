
"""Continuous RTSP CCTV monitoring using MegaDetector + SpeciesNet."""
from __future__ import annotations

import time
import warnings
from threading import Event
from typing import Callable

import cv2

from .incremental_speciesnet_processor import (
    CLASSIFIER_MODEL,
    MODEL_DESCRIPTION,
    TARGET_SPECIES,
    _canonical_species,
    _clock,
    _get_model_bundle,
)


def run_camera_monitor(
    source: int | str,
    stop_event: Event,
    alert_callback: Callable[[dict], None],
    status_callback: Callable[[dict], None] | None = None,
    *,
    confidence_threshold: float = 0.45,
    species_confidence_threshold: float = 0.45,
    sampling_interval_seconds: float = 2.0,
    country: str = "IND",
    alert_cooldown_seconds: float = 15.0,
) -> None:
    """Continuously monitor an RTSP/RTSPS CCTV stream."""

    if sampling_interval_seconds <= 0:
        raise ValueError("Sampling interval must be greater than zero.")
    if not isinstance(source, str) or not source.strip().lower().startswith(("rtsp://", "rtsps://")):
        raise ValueError("Only RTSP/RTSPS CCTV streams are supported. USB webcams are disabled.")

    warnings.filterwarnings(
        "ignore",
        message=r"pkg_resources is deprecated as an API.*",
        category=UserWarning,
    )

    from PIL import Image

    detector, classifier, taxonomy_map, geofence_map, md, device = (
        _get_model_bundle(country)
    )

    def publish(data: dict):
        if status_callback:
            try:
                status_callback(data)
            except Exception:
                pass

    publish({
        "state": "loading_models",
        "message": "Loading MegaDetector and SpeciesNet.",
        "model": MODEL_DESCRIPTION,
    })

    publish({
        "state": "connecting",
        "message": "Connecting to camera.",
        "device": device,
    })

    camera = cv2.VideoCapture(source)

    # Request a small buffer for supported live-stream backends.
    camera.set(cv2.CAP_PROP_BUFFERSIZE, 1)

    if not camera.isOpened():
        camera.release()
        raise RuntimeError(
            "Could not open the RTSP CCTV stream. Check the URL, credentials, network, and NVR availability."
        )

    last_alert_time: dict[str, float] = {}
    frame_number = 0
    last_sample_time = 0.0
    consecutive_read_failures = 0

    publish({
        "state": "monitoring",
        "message": "Camera connected. Wildlife monitoring is active.",
        "device": device,
        "target_species": list(TARGET_SPECIES),
    })

    try:
        while not stop_event.is_set():
            ok, frame = camera.read()

            if not ok:
                consecutive_read_failures += 1

                if consecutive_read_failures >= 30:
                    raise RuntimeError(
                        "Camera stream stopped responding. Check the camera or RTSP connection."
                    )

                stop_event.wait(0.1)
                continue

            consecutive_read_failures = 0
            now = time.monotonic()

            if now - last_sample_time < sampling_interval_seconds:
                frame_number += 1
                continue

            last_sample_time = now
            height, width = frame.shape[:2]

            rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
            pil_image = Image.fromarray(rgb)

            md_result = detector.generate_detections_one_image(
                pil_image,
                image_id=f"camera_frame_{frame_number}",
                detection_threshold=confidence_threshold,
            )

            detections = md_result.get("detections", [])

            animal_detections = [
                (index, item)
                for index, item in enumerate(detections)
                if str(item.get("category")) == "1"
                and float(item.get("conf", 0.0)) >= confidence_threshold
            ]

            frame_targets = []
            image_key = f"camera_{frame_number}"
            all_results = {image_key: {}}
            batch = md.CropBatch()
            detection_lookup = {}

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

                crop = classifier.preprocess(
                    pil_image,
                    bboxes=[
                        md.BBox(
                            xmin=x,
                            ymin=y,
                            width=box_width,
                            height=box_height,
                        )
                    ],
                    resize=True,
                )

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

            if len(batch):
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
                result = all_results.get(image_key, {}).get(detection_index, {})

                if "failure" in result:
                    continue

                predictions = result.get("classifications") or []
                if not predictions:
                    continue

                predicted_label = str(predictions[0][0])
                species_confidence = float(predictions[0][1])
                detection_confidence = float(detection.get("conf", 0.0))

                species = _canonical_species(predicted_label)

                if (
                    species not in TARGET_SPECIES
                    or species_confidence < species_confidence_threshold
                ):
                    continue

                x, y, box_width, box_height = map(
                    float, detection["bbox"]
                )

                x1 = max(0, min(width - 1, round(x * width)))
                y1 = max(0, min(height - 1, round(y * height)))
                x2 = max(0, min(width - 1, round((x + box_width) * width)))
                y2 = max(0, min(height - 1, round((y + box_height) * height)))

                if x2 <= x1 or y2 <= y1:
                    continue

                frame_targets.append({
                    "species": species,
                    "species_confidence": round(species_confidence, 4),
                    "detection_confidence": round(detection_confidence, 4),
                    "bbox_xyxy_pixels": [x1, y1, x2, y2],
                })

                previous = last_alert_time.get(species, 0.0)

                if now - previous >= alert_cooldown_seconds:
                    alert = {
                        "species": species,
                        "video_seconds": None,
                        "video_timestamp": _clock(
                            int(time.time()) % 86400
                        ),
                        "source": "live_camera",
                        "species_confidence": round(species_confidence, 4),
                        "detection_confidence": round(detection_confidence, 4),
                    }

                    try:
                        alert_callback(alert)
                    except Exception:
                        pass

                    last_alert_time[species] = now

            publish({
                "state": "monitoring",
                "message": "Camera monitoring active.",
                "frame_number": frame_number,
                "last_frame_targets": frame_targets,
                "last_frame_time": time.time(),
            })

            frame_number += 1

    finally:
        camera.release()
        publish({
            "state": "stopped",
            "message": "Camera monitoring stopped.",
        })
