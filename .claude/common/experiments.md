# Experiments & Datasets

Record every Colab run here: data, settings, validation numbers, held-out numbers, and the decision taken.

## Datasets in use

| Dataset | Where | Used for | Notes |
|---|---|---|---|
| Kaggle PV Panel Defect (`alicjalena`), `archive.zip` | Drive + `data/raw` | 4-label classifier | Kaggle card says 14,999 images; actual download had **1,574**. CC BY-NC-SA 4.0 |
| Roboflow Panel Solar v1 (`panel solar.v1i.coco.zip`) | Drive + `~/Downloads` | YOLO detection | 6,493 images, COCO boxes, 614 masks. `bird_drop` sparse (~81 instances) |
| Roboflow “bird droppings area on Panel” v5 | `data/raw/external/roboflow_bird_droppings_v5` | Supplementary bird-drop stress test | 219 COCO-segmentation images, CC BY 4.0; 20 unrotated filename source groups, 196 annotated rotated variants, 3 unannotated images |
| Roboflow `solarpanel.v1i.coco.zip` | `~/Downloads` | — | Boxes only; physical-damage images all duplicated existing splits |
| NASA POWER hourly API | live + cache | Expected yield | Free, cite project |
| Kaggle Solar Power Generation Data (India, 2 plants) | `~/Downloads` | Planned anomaly eval | Tests detection only, not Pakistan conditions |

## Classifier data after preparation

1,574 → excluded 487 (snow, electrical) → removed 531 perceptual duplicates → **556 images**, **201 in training**.

| Physical damage | Original | After dedup |
|---|---:|---:|
| Train | 132 | **13** |
| Validation | 78 | 40 |
| Test | 15 | 15 |

## Run 1 — ResNet-18 (ImageNet), Colab GPU, 2026-11-12

| Stage | Epochs | Best val macro F1 |
|---|---|---|
| Baseline | 5 | 0.6386 |
| Robust (augmented) | 8 | **0.7015** (epoch 8) |
| Extended from epoch 8 | 9–12 | 0.6748 → 0.6215 (damage recall 45% → 25%) — **rejected, overfit** |

**Selected: epoch 8.** Validation: 72.7% accuracy (213/293), macro F1 0.7015, damage recall 50% (20/40; 14 of 20 misses → bird droppings).

**Held-out test (epoch 8):** 71.0% accuracy (44/62), **macro F1 0.7124**.

| Class | Precision | Recall | F1 | Support |
|---|---:|---:|---:|---:|
| Bird droppings | 0.524 | 0.786 | 0.629 | 14 |
| Clean | 0.765 | 0.722 | 0.743 | 18 |
| Dusty | 0.846 | 0.733 | 0.786 | 15 |
| Physical damage | 0.818 | 0.600 | 0.692 | 15 |

Main weakness: physical damage confused with bird droppings. Preliminary — same-panel views may cross splits. Below the plan's 0.85 target; report honestly.

## Run 2 — YOLOv8m detection, Colab GPU, 2026-11-12/13

Data: `panel solar.v1i.coco.zip`, classes `panel`, `bird_drop`, `cracked`, `dusty`; 1 exact train/test duplicate quarantined → train 4,546 / val 1,299 / test 647 images. Settings: `yolov8m.pt`, imgsz 640, up to 100 epochs, patience 20, mosaic 1.0.

Stopped at epoch 95/100 (GPU quota); resumed from `last.pt` on 2026-11-24 and finished epochs 97-100 (`YOLO(last).train(resume=True)`; note `train_yolo_detection` itself has no resume logic).

Final validation (`best.pt`, 1,299 images): **mAP@50 0.936, mAP@50-95 0.794, P 0.893, R 0.912**.

**Held-out test (`best.pt`, 647 images): mAP@50 0.9537, mAP@50-95 0.8219, P 0.934, R 0.915.**

| Class | Test images | Test instances | mAP@50 | mAP@50-95 |
|---|---:|---:|---:|---:|
| panel | 523 | 614 | 0.989 | 0.936 |
| cracked | 370 | 942 | 0.926 | 0.743 |
| dusty | 16 | 32 | 0.946 | 0.787 |
| bird_drop | 0 | 0 | not measured | not measured |

Validation per class: panel 0.992, dusty 0.988, cracked 0.942, **bird_drop 0.821** (only 3 images / 24 instances).

**Caveat:** the test split has no `bird_drop` instances, so the headline test mAP covers 3 of 4 classes and `bird_drop` is only weakly validated (24 val instances). `dusty` has just 32 test instances. Report these limits honestly. Weights: `runs/week-1/yolo/detect/weights/best.pt` on Drive.

## Pending runs

- Panel-grouped re-split + rerun baseline (fairer test estimate).
- SAM mask drafts → human review → YOLO segmentation (only if precise coverage is needed).

## Run 6 — output-gap synthetic evaluation, 2026-11-25

One hundred seeded runs per planted scenario are recorded in `eval/results/output_gap_eval.json`. Soiling, step-drop, and uniform-low detection each achieved **100% detection**. Healthy and outage runs each had **0% false alarms**; outage runs correctly retained two excluded zero-output days. This meets the ≥90% planted-fault target on the synthetic generator, not on field data.

## Run 7 — report faithfulness audit, 2026-11-25

`genai.verify` checked numeric report fields and numeric recommendation text against code-approved values across 150 generated reports (30 seeds × 5 scenarios): **150/150 passed**. Guidance text and ISO dates are excluded from numeric comparison; hosted-provider selection cannot alter figures because Python composes them.

## Run 8 — Week 2 demo scenarios, 2026-11-25

The reproducible demos in `eval/results/demo_scenarios.json` all passed: gradual soiling produced a cleaning recommendation and PKR loss, sudden output drop produced a technician recommendation, and two outage days were excluded from loss/fault classification.

## Run 9 — responsive UI and photo interpretability, 2026-11-25

Added a 224 x 224 minimum-size check and Laplacian variance blur check before classifier inference. Added Grad-CAM overlays using the last convolutional feature map for ResNet18, EfficientNetV2-S, and MobileNetV2 checkpoints. Mobile layouts keep the upload/actions usable and scroll wide output tables horizontally. The Grad-CAM and quality behavior are covered by 40 passing tests.

## Run 10 — domain-shift evaluation setup, 2026-11-25

Added a reproducible licensed-manifest evaluator. It verifies 4-class labels, Creative Commons provenance, source URLs, image files, accuracy, macro F1, per-class P/R/F1, confusion, and drops from both production-test and visual-grouped-test estimates. Direct Wikimedia Commons requests are blocked. The existing Roboflow Panel Solar v1 archive is CC BY 4.0 and has bird-drop labels, but its 6 train / 3 validation entries reduce to only 3 distinct scenes; it has no bird-drop test examples, and the photos are staged/panel-on-floor with annotation boxes baked in. A second Roboflow project, “bird droppings area on Panel,” is CC BY 4.0. Its 219-image v5 export was obtained and screened: all images are in its train split, 216 have bird-drop annotations, and 3 do not. Although the README reports no export-time augmentations, filenames reveal 20 unrotated source groups and 196 additional annotated rotated variants. Twelve preview thumbnails had no pHash matches against classifier raw images at threshold 4 (nearest distances 16-22); the full export also had no pHash matches at that threshold. Its rooftop-array framing makes it a supplementary test only. Another 154-image CC BY project was rejected because 11/12 preview thumbnails matched or nearly matched Kaggle classifier photos; a 264-image project was rejected as thermal.

## Run 11 — Roboflow rooftop-array bird-drop stress test, 2026-11-25

The v5 export was checked against the COCO labels and CC BY 4.0 metadata: 219 images, 1,818 annotations, 216 annotated positives, and 3 images without annotations. COCO category IDs 0 and 1 are both named `birddrop`; only ID 1 is used by annotations. Full-export pHash screening against all 1,574 classifier raw images found no matches at threshold 4 (nearest distance 12). The 20 unrotated filename source images were evaluated with the production EfficientNetV2-S checkpoint; 196 rotated variants and 3 unannotated images were excluded, with no remaining pHash duplicates. The classifier predicted **1/20** positives as bird droppings (**5% positive-class recall**); 19/20 were classified as Clean. Visual review suggests the retained photos share one rooftop installation, so the 20 files are not treated as independent samples and the result is not report-ready. It is a positive-only array stress test, not four-class macro F1 and not representative of the app's close-up input.

## Run 12 — retrieval relevance and responsive browser check, 2026-11-26

The `retrieve()` output was reviewed for 10 combinations of photo label, output pattern, and outage status. Seven cases were fully relevant and three partially relevant; none returned wholly irrelevant or unsafe guidance. Partial matches were: cleaning instructions were conditional when the photo looked clean, two monitoring passages were generic when the output data were insufficient, and bird-specific recurrence guidance was omitted in the outage-dominated bird-deposit case. The exact inputs and returned passage IDs are recorded in `eval/results/retrieval_relevance_audit.json`. This was a single-reviewer qualitative check, not a user study.

The sample app and sample report were visually inspected in a browser at 320 px, 390 px, and 1366 px widths. No page-level horizontal overflow remained; the output table scrolls within its container on narrow viewports. The inspection exposed and fixed a CSS grid min-width issue in the results section; the regression assertion in `tests/test_web.py` failed before the fix and passes after it. These were emulated browser sizes, not physical-device tests.

## Run 3 — initial local classifier benchmark, 2026-11-24 (diagnostic only)

Same deduplicated split, robust augmentation, 12 epochs, CUDA server. Model selection remains based on validation macro F1 and physical-damage recall.

| Backbone | Best validation macro F1 | Physical-damage recall | Decision |
|---|---:|---:|---|
| ResNet-18 | **0.7060** | **0.500** | Keep the existing ResNet-18 checkpoint |
| MobileNetV2 | 0.6080 | 0.300 | Reject |
| EfficientNetV2-S | 0.3909 | 0.075 | Reject |

This run was not a fair architecture comparison: only ResNet18's final feature stage was trainable, while the other two backbones trained only their heads. It is retained as a diagnostic, not as evidence that the other architectures are worse.

## Run 4 — corrected fair local classifier benchmark, 2026-11-24

Same deduplicated split, 224×224 inputs, robust augmentation, class weighting, AdamW, and 12 epochs. Every backbone trained its final feature stage plus classifier. Results are from `runs/week-1/fair-benchmark/`.

| Backbone | Best validation macro F1 | Validation physical-damage recall | Held-out test macro F1 | Test physical-damage recall | Decision |
|---|---:|---:|---:|---:|---|
| **EfficientNetV2-S** | **0.7958** | **0.825** | **0.8376** | **0.6667** | Best corrected benchmark |
| ResNet-18 | 0.7491 | 0.650 | 0.7334 | 0.6000 | Baseline |
| MobileNetV2 | 0.7288 | 0.475 | 0.8173 | 0.6000 | Smaller alternative; lower validation score |

The corrected comparison shows that EfficientNetV2-S was previously penalized by the training protocol. It now leads validation and test macro F1, while the target 0.85 test macro F1 remains just out of reach. EfficientNetV2-S is promoted to the app checkpoint; CPU inference measured approximately 0.051 seconds per image on the server.

## Run 5 — visual-grouped leakage check, 2026-11-24

The source has no panel IDs, so `vision.grouped_split` used frozen ImageNet ResNet18 embeddings at cosine threshold 0.95 to form 520 visual groups, then assigned complete groups to 389 train / 83 validation / 84 test images. This is a proxy for same-panel grouping, not ground-truth metadata; report it with that limitation.

EfficientNetV2-S was retrained with the corrected protocol on this split. Best validation macro F1 was **0.9401** with 100% physical-damage recall, but held-out test macro F1 was **0.8066** with **66.7% physical-damage recall** (9 damage images). The 0.85 target therefore does not hold on the leakage-reduced estimate. Do not promote this grouped checkpoint over the current production checkpoint; use the grouped result as the honest robustness number.

## Run 13 — detector overlay and loss explanation, 2026-11-26

Added a bounded labeled JPEG preview of the detected panel and possible-defect boxes, human-readable detector labels, and a report explanation that separates image-space box area from inverter/weather/tariff-based PKR loss. The explanation only describes a defect as a possible contributor when the observed output pattern is consistent; it does not claim causation. No model, dataset, checkpoint, or evaluation metric changed. The 49-test suite passes, and the synthetic 20% example was checked in a browser at 320, 390, and 1366 px.

## Run 14 — noise gate and real-photo app check, 2026-11-26

The app's image-structure gate rejected a generated gray-noise image before classifier or detector callbacks. A real held-out photo (`data/processed/test/Bird droppings/Bird (137).JPG`) passed quality checks and was uploaded through the local app. EfficientNetV2-S predicted **Bird droppings** (99.99% confidence); YOLO found one panel and six possible `cracked` boxes (4.32% combined box-area estimate). The boxes appear inconsistent with the visible bird deposits, so this is a qualitative false-positive example, not an aggregate detector score or model-selection result. The browser loaded both the annotated photo and Grad-CAM after the CSP was updated to allow app-generated `data:` images. No training or dataset changes were made.

## Run 15 — four-class demo inputs and clean-photo all-clear, 2026-11-26

Selected four photos from the Roboflow Panel Solar v1 archive (CC BY 4.0; source URL and attribution are in `demo/README.md`). The clean example is from the detector test split; the dusty, bird-dropping, and physical-damage examples are from validation. With the current checkpoints, all four passed photo-quality checks and the classifier/detector predictions agreed: Clean 0.997 with panel/no defect boxes; Dusty 0.665 with a dusty box at 0.902; Bird droppings 0.607 with candidate bird-drop boxes (top confidence 0.870); Physical damage 1.000 with a cracked box at 0.997. The bird-drop test split has no examples, so these curated demo outputs are not accuracy evidence. The dataset's rooftop framing also differs from the intended single-panel close-up.

Added a Clean-photo all-clear recommendation only for zero-loss cases with no output anomaly or possible detector defects. A clean prediction does not suppress output-gap warnings, a nonzero loss estimate, or a detector warning. Reviewing phone photos exposed that a clean classifier result could otherwise say “all good” while YOLO marked possible cracking; regression coverage now prevents that contradiction.

A separate local-only check of user-provided phone images (not added to the repository) showed domain shift: several correctly labeled photos failed the required YOLO panel check or produced different classifier/detector classes. Two inverter-report screenshots also passed the current photo-quality checks. Treat these as qualitative stress examples, not a scored evaluation or reliable four-class happy-path demo.
## Run 15 — PDF export, 2026-11-26

Added `app/pdf_report.py` with ReportLab rendering from the validated `Analysis` object. The download route was tested through the WSGI app with the sample workflow, and a rendered PDF page was visually inspected for hierarchy, spacing, tables, footer, and source links. The PDF includes the recommendation, VLM evidence when present, loss summaries, daily output rows, and retrieved RAG sources. Urdu shaping uses the installed Windows font plus Arabic reshaping/BiDi support.
## Run 16 — richer grounded reports, 2026-11-26

Expanded the curated maintenance passages, increased retrieval from three to five passages, and added structured report sections for finding, significance, ordered steps, urgency, and escalation. Validation rejects unsupported urgency, invalid step counts, unsafe instructions, numeric leakage, unsupported sources, and language mismatches. Live dusty-panel English and Urdu submissions returned the new sections through hosted mode; all four demo classes then completed the downloader flow with valid PDFs, and the complete suite passed 76 tests.
