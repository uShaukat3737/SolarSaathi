# Experiments & Datasets

Record every Colab run here: data, settings, validation numbers, held-out numbers, and the decision taken.

## Datasets in use

| Dataset | Where | Used for | Notes |
|---|---|---|---|
| Kaggle PV Panel Defect (`alicjalena`), `archive.zip` | Drive + `data/raw` | 4-label classifier | Kaggle card says 14,999 images; actual download had **1,574**. CC BY-NC-SA 4.0 |
| Roboflow Panel Solar v1 (`panel solar.v1i.coco.zip`) | Drive + `~/Downloads` | YOLO detection | 6,493 images, COCO boxes, 614 masks. `bird_drop` sparse (~81 instances) |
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

Added a reproducible licensed-manifest evaluator. It verifies 4-class labels, Creative Commons provenance, source URLs, image files, accuracy, macro F1, per-class P/R/F1, confusion, and drops from both production-test and visual-grouped-test estimates. Direct Wikimedia Commons requests are blocked, but Openverse search works. Candidate previews showed possible Clean, Dusty, and Physical damage examples, but no suitable close-up Bird droppings example; evaluation remains pending rather than reporting an incomplete four-class score.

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
