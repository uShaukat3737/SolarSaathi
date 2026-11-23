# Project Scope & Objectives

SolarSaathi is a **solo university Generative AI course project** (proposal: `i233016_Genai_Proposal.pdf`, plan: `SolarSaathi_2_Week_Development_Plan.md`). Graded on novelty/need, complexity and incorporation of AI. It must be built in ~2 weeks and be pitched as solving an everyday problem.

**Problem:** Pakistan's 2024–25 rooftop-solar boom left millions of homeowners with no maintenance tooling. Dirty or faulty panels silently cost money.

**Product (web app):** a homeowner uploads
1. **one close-up phone photo of a single panel** (ordinary RGB camera, one panel filling most of the frame — not a rooftop, not a cell, not thermal/EL), and/or
2. an **inverter CSV export** (daily or interval kWh),

and gets an English report with the visible condition, a possible output pattern, estimated monthly loss in PKR, and sourced maintenance guidance.

Phone photos cannot see electrical faults (hotspots, diodes, microcracks). The **output-gap check** (actual vs weather-adjusted expected yield from NASA POWER) covers those. The proposal states this limitation plainly.

## Priority tiers (from the plan)

| Tier | Contents |
|---|---|
| **Core** | Fine-tuned 4-label classifier, NASA POWER client + PV model, inverter CSV analysis, rupee loss, RAG-grounded English report, web app, evaluation |
| **Additional** | Urdu reports, Grad-CAM, photo quality checks, VLM description |
| **Future work** | Thermal detection (InfraredSolarModules), installer dashboard, PDF export |

**Cut order if behind:** Grad-CAM → Urdu → photo quality checks. **Never cut** the output-gap check or the evaluation.

**Ground rules from the plan:** numbers come from code only; label outputs "possible", never "confirmed"; time-box (>50% over estimate → take the simpler option); daily `LOG.md` entry (done / blocked / next).

## Evaluation Metrics

- Classifier: **validation macro F1** + **physical-damage recall** for model selection; held-out test accuracy, macro F1, per-class P/R, confusion matrix reported once.
- Detector: **mAP@50** primary (target ≥ 0.85), mAP@50-95 secondary, on the held-out test split.
- Output-gap engine: ≥ 90% detection on planted synthetic faults; false-alarm rate on healthy and outage runs.
- Report faithfulness: every number in a report matches the input JSON (planned `verify.py`, 30 reports).

## Completed Work

| Area | Work | Status |
|---|---|---|
| Data | Kaggle download, 6→4 label mapping, perceptual-hash dedup, split report | ✓ |
| Classifier | ResNet-18 baseline + robust run on Colab, resumable checkpoints, test metrics | ✓ (epoch 8 selected) |
| PV model | NASA POWER client with disk cache, NOCT expected yield, inverter CSV parser | ✓ |
| Anomaly + loss | Pattern rules, synthetic fault generator, monthly PKR loss + cleaning break-even | ✓ |
| GenAI | Curated knowledge base, retrieval, report builder, optional hosted LLM guidance selection | ✓ (hosted path untested live) |
| App | Stdlib HTTPS web app + `report` CLI, upload flow, chart | ✓ |
| Colab | Notebook with Drive checkpoints, GitHub/ZIP checkout, emergency export/restore | ✓ |
| Detection | YOLOv8m trained and evaluated: held-out test mAP@50 0.954 / mAP@50-95 0.822 (no `bird_drop` in test split) | ✓ (not yet wired into the app) |
| Local setup | RTX 3080 `.venv`, restartable logged runner `vision.run_stages`, fsynced checkpoints, Colab artifacts in `runs/week-1/` and `checkpoints/` | ✓ |

## Remaining Work

- **Wire YOLO into the app** — load `best.pt` once, return panel/defect boxes + confidence, compute approximate affected area (defect box ÷ panel box), show in report; tests for missing model, no detections, multiple defects.
- **Classifier benchmark** — `train_classifier_benchmarks(epochs=12)` (ResNet18 vs EfficientNetV2-S vs MobileNetV2) not yet reported.
- Reviewed pixel masks (SAM drafts + manual review) — only if precise coverage is needed.
- Plan items not started: Grad-CAM, photo quality checks, Urdu, `verify.py` faithfulness audit, domain-shift eval on CC rooftop photos, India generation-data eval, write-up and demo scenarios.
- **Week 1 leftovers** — real end-to-end run (real panel photo + real inverter CSV in one web session, the Day 8 "done when"); live hosted-LLM report check, or record that the local fallback ships; customer-validation outreach (5–8 owners, 2 installers; nothing recorded yet, fallback is a short questionnaire); optional glare augmentation if the classifier is retrained.
- **Classifier at 0.712 macro F1** vs the 0.85 target — run `python -m vision.run_stages benchmarks` locally, then a panel-grouped re-split; report honestly if still below.
