
"""Central configuration for the WildlifeWatch API."""
from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parent
UPLOAD_DIR = BACKEND_DIR / "uploads"
OUTPUT_DIR = BACKEND_DIR / "outputs"

MAX_UPLOAD_BYTES = 250 * 1024 * 1024
ALLOWED_EXTENSIONS = {".mp4", ".mov", ".avi", ".mkv"}

# SpeciesNet country geofencing and analysis defaults.
COUNTRY_CODE = "IND"
DEFAULT_CONFIDENCE = 0.45
DEFAULT_SAMPLING_INTERVAL_SECONDS = 2.0

for directory in (UPLOAD_DIR, OUTPUT_DIR):
    directory.mkdir(parents=True, exist_ok=True)
