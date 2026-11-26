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
| **Future work** | Thermal detection (InfraredSolarModules), installer dashboard, advanced monitoring |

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
| Classifier | ResNet-18 baseline, fair three-backbone benchmark, visual-grouped leakage check, resumable checkpoints | ✓ (EfficientNetV2-S promoted; 0.838 ordinary test / 0.807 grouped proxy macro F1) |
| PV model | NASA POWER client with disk cache, NOCT expected yield, inverter CSV parser | ✓ |
| Anomaly + loss | Pattern rules, synthetic fault generator, monthly PKR loss + cleaning break-even | ✓ |
| GenAI | Curated knowledge base, vector retrieval, guarded hosted VLM/LLM reports, English/Urdu output | ✓ (live English and Urdu paths verified) |
| App | Stdlib HTTPS web app + `report` CLI, upload flow, chart, downloadable PDF report | ✓ |
| Colab | Notebook with Drive checkpoints, GitHub/ZIP checkout, emergency export/restore | ✓ |
| Detection | YOLOv8m trained/evaluated and wired into the app: held-out test mAP@50 0.954 / mAP@50-95 0.822 (no `bird_drop` in test split) | ✓ |
| Local setup | RTX 3080 `.venv`, restartable logged runner `vision.run_stages`, fsynced checkpoints, Colab artifacts in `runs/week-1/` and `checkpoints/` | ✓ |
| Photo UX | Mobile-responsive dashboard, size/blur/noise checks, pre-classifier panel verification, Grad-CAM overlays, labeled detector boxes, cautious photo/output explanation, and browser-verified layouts | ✓ |
| Retrieval relevance | 10 scenarios reviewed: 7 fully relevant, 3 partial, none unsafe | ✓ |
| Supplementary domain-shift stress test | Roboflow CC BY 4.0 rooftop-array bird-drop recall: 1/20 (5%), descriptive only because source photos appear to share an installation | ✓ |

## Remaining Work

- Reviewed pixel masks (SAM drafts + manual review) — only if precise coverage is needed.
- Plan items not started: Urdu, strict four-class domain-shift evaluation on single-panel close-up RGB photos (no suitable licensed set found), India generation-data eval (dataset not downloaded), write-up and demo recording.
- **Week 1 external follow-up** — hosted-LLM live check requires provider credentials; customer interviews require respondents. The local fallback is documented in `docs/customer-validation-questionnaire.md` and the local end-to-end path is covered by `tests/test_week1_e2e.py`.
- **Classifier below the 0.85 macro-F1 target** — the visual-grouped leakage check gives EfficientNetV2-S held-out macro F1 0.807 and physical-damage recall 0.667. The source has no panel IDs, so this is a documented visual-group proxy; report both the original and grouped estimates.
