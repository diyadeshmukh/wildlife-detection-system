# WildlifeWatch – Wildlife Detection and Monitoring System

WildlifeWatch is a wildlife monitoring application designed to detect and monitor three target species:

- Leopard
- Wild Boar
- Striped Hyena

The application uses a pretrained computer vision pipeline consisting of MegaDetector v5a and SpeciesNet v4.0.3a.

Only the three configured target species are included in WildlifeWatch detections, presence events, and alerts. Other animals may be detected internally by MegaDetector, but must not be reported as target species.

---

## 1. Project Overview

WildlifeWatch provides a web interface for uploading wildlife videos, processing them through the detection pipeline, and viewing the resulting detections and reports.

### Target species

| Species | Scientific name |
|---|---|
| Leopard | Panthera pardus |
| Wild Boar | Sus scrofa |
| Striped Hyena | Hyaena hyaena |

The species filter is intentionally strict:

- Generic Hyena is not treated as Striped Hyena.
- Spotted Hyena is not treated as Striped Hyena.
- Domestic Pig is not treated as Wild Boar based only on its scientific name.
- Monkey and other unsupported animals are not target species.

---

## 2. Technology Stack

### Frontend

- React
- Vite
- JavaScript
- CSS

### Backend

- Python
- FastAPI
- SQLite
- MegaDetector v5a
- SpeciesNet v4.0.3a

---

## 3. Project Structure

```text
leopard-detection-system/
│
├── backend/
│   ├── detection/
│   │   └── speciesnet_video_processor.py
│   │
│   ├── models/
│   ├── outputs/
│   ├── uploads/
│   ├── tests/
│   │   └── test_backend.py
│   │
│   ├── config.py
│   └── main.py
│
├── frontend/
│   ├── public/
│   ├── src/
│   ├── index.html
│   ├── package.json
│   └── README.md
│
└── README.md