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

- `train_classifier_benchmarks(epochs=12)` — ResNet18 vs EfficientNetV2-S vs MobileNetV2 on the same split; compare val macro F1, damage recall, params, CPU latency.
- Panel-grouped re-split + rerun baseline (fairer test estimate).
- SAM mask drafts → human review → YOLO segmentation (only if precise coverage is needed).
