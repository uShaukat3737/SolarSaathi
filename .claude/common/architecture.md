# Architecture

## System Overview

```
Phone photo ──► vision/classifier.py (EfficientNetV2-S, CPU) ──► label + confidence ─┐
             └► vision/detection.py (optional YOLO) ──► boxes + affected area %     │
                                                                              ▼
Inverter CSV ─► pvmodel/inverter_csv.py ─► daily kWh ─┐               app/analysis.py
NASA POWER ───► pvmodel/nasa_power.py (disk cache) ─► │                     │
                pvmodel/expected_yield.py ────────────┴► pvmodel/anomaly.py ─┤
                                                         pvmodel/loss.py ────┤
                                                                              ▼
                                         genai/report.py ◄── genai/kb.py ◄── genai/vector_store.py (SQLite vector RAG)
                                         (optional genai/hosted.py LLM picks passages)
                                                                              ▼
                                         app/web.py (HTTPS, loopback) / app CLI report
```

Training happens only in Colab (`notebooks/train_classifier.ipynb`), writing to Google Drive.

| Component | Role |
|---|---|
| **vision/dataset_prep.py** | Maps 6 Kaggle classes → 4 labels, drops snow/electrical, perceptual-hash dedup (4-bit, test→val→train priority), writes `eval/results/dataset_split.json` |
| **vision/dataset_dedup.py** | Cross-split duplicate finder |
| **vision/grouped_split.py** | Visual-group proxy split using frozen ImageNet embeddings; records the no-panel-ID limitation |
| **vision/detection.py** | Optional YOLO panel/defect boxes, bounded labeled JPEG overlay, and bounding-box affected-area estimate |
| **vision/models.py** | `build_model()` for `resnet18`, `efficientnet_v2_s`, `mobilenet_v2` (ImageNet weights) |
| **vision/train.py** | Fine-tuning CLI: `--epochs --device --robust --test --resume --model`; records per-epoch validation macro F1, per-class P/R, confusion matrix |
| **vision/training_state.py** | Atomic per-epoch save/restore of model, optimizer, RNG, history |
| **vision/classifier.py** | CPU inference: `load_classifier(checkpoint)` → `Prediction(label, confidence)`; 224 px input; Grad-CAM overlay |
| **vision/photo_quality.py** | Minimum-dimension, Laplacian-blur, and noise-like structure checks before photo inference |
| **eval/domain_shift.py** | Licensed-manifest classifier evaluation with macro F1, confusion matrix, split drops, and provenance |
| **eval/bird_drop_stress_test.py** | Positive-only COCO stress test; keeps source images, excludes rotated variants, deduplicates, and reports bird-dropping recall |
| **pvmodel/nasa_power.py** | Hourly irradiance/temperature client; HTTPS-only, size/time limits, cache under `data/cache/nasa`; URL from `SOLARSAATHI_NASA_POWER_URL` |
| **pvmodel/expected_yield.py** | POA transposition + NOCT cell temperature; γ = −0.4 %/°C, η_system = 0.82; Pakistan time |
| **pvmodel/inverter_csv.py** | Flexible headers/delimiters, daily or interval kWh, clear errors |
| **pvmodel/anomaly.py** | Actual/expected ratio rules: 12% tolerance, clear-sky filter, step drop, trend, uniform-low; outages excluded |
| **pvmodel/synthetic.py** | Planted cases: soiling, step, uniform, outage, healthy |
| **pvmodel/loss.py** | Monthly PKR loss = (E − A) × tariff; cleaning break-even |
| **genai/kb.py** | Curated passages from Canadian Solar, DOE, NREL with source URLs |
| **genai/vector_store.py** | Persistent SQLite vector database; stores deterministic text vectors for approved passages and retrieves case-relevant guidance locally |
| **genai/report.py** | Retrieves ≤ 5 passages through the local vector database, applies label/pattern safety boosts, validates the structured hosted narrative, and builds `MaintenanceReport` with finding, importance, next steps, urgency, and escalation |
| **genai/hosted.py** | Optional Groq-compatible report-writer client (`SOLARSAATHI_LLM_URL/MODEL/API_KEY`); structured JSON, response limits, and no redirects |
| **genai/vlm.py** | Optional Groq-compatible vision client (`SOLARSAATHI_VLM_MODEL/API_KEY`); returns only allowlisted visual observations and never calculates loss or maintenance action |
| **app/web.py, app/views.py, app/static/** | Stdlib WSGI app: profile form, photo + CSV upload, panel verification before classification, classifier-led defect localization, collapsed photo-visualization disclosure, alert/reminder sidebar (browser-local schedule), sample run, chart, PDF download link, security headers, escaped output |
| **app/pdf_report.py** | ReportLab PDF renderer using the already validated `Analysis`; includes findings, VLM evidence, loss tables, output rows, recommendations, and RAG source links |
| **app/__main__.py** | `serve` and `report` subcommands |

## Colab notebook (`notebooks/train_classifier.ipynb`, 18 cells)

| Cell | Purpose |
|---|---|
| 2 | Setup: GPU check, mount Drive, paths (`DRIVE_PROJECT`, `RUN_DIR`, `DATASET_ZIP`, `DETECTION_ZIP`) |
| 3 | Check out source (`SOURCE_MODE = "github"` or `"zip"`) |
| 4 | Prepare classifier data from `archive.zip` |
| 5 | Detection data check: extract `panel solar.v1i.coco.zip`, SHA-256 duplicate quarantine, counts |
| 6 | YOLO functions: `prepare_yolo_detection()`, `train_yolo_detection()` (resumes from `last.pt`) |
| 8 | Reviewed pixel masks: `generate_mask_drafts()` (SAM `sam_b.pt`) |
| 9 | Training functions: `train_stage()`, `train_week_one()`, `train_classifier_benchmarks()` |
| 10–13 | Original ResNet run, extend-to-12, metrics tables (skip unless re-inspecting) |
| 15 | Optional training runs (commented out; uncomment one) |
| 17–18 | Emergency export / restore |

## Drive layout

```
MyDrive/solarSathi/            (some cells say solarSaathi — verify)
├── archive.zip                       Kaggle PV Panel Defect (classifier)
├── panel solar.v1i.coco.zip          Roboflow detection export
└── runs/week-1/
    ├── baseline.*, classifier.pt/.json/.state.pt/.log   ResNet-18 runs
    ├── classifier-12/                                    extended run (rejected)
    ├── classifier-<model>.json                           benchmark outputs
    └── yolo/detect/weights/{best,last}.pt, results.csv, confusion_matrix.png
```

## Key Files

| Path | Notes |
|---|---|
| `start-demo.bat`, `start-demo.ps1` | Windows one-command launcher: validates checkpoints, creates local TLS files, sets NASA POWER endpoint, starts app and opens browser |
| `checkpoints/classifier.pt` | Corrected EfficientNetV2-S production checkpoint for photo inference (gitignored) |
| `data/raw`, `data/processed`, `data/cache` | Local data (gitignored) |
| `eval/results/dataset_split.json` | Split report (counts before/after dedup) |
| `LOG.md` | Done / Blocked / Next |
