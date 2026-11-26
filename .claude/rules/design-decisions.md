# Design Decisions & Rationale

These are load-bearing decisions. Do not change them without understanding the rationale.

---

## Four user-facing labels; electrical-damage and snow dropped

The Kaggle PV Panel Defect set has six classes. The app uses **Clean, Dusty, Bird droppings, Physical damage**. Snow is irrelevant to most of Pakistan, and "electrical damage" in an RGB photo only means visible burn marks — the output-gap check covers real electrical faults. 487 images were excluded. The detector uses the same idea: `panel`, `bird_drop`, `cracked`, `dusty` only (rare classes drag mAP down).

---

## Perceptual-hash deduplication with split priority test → val → train

The Kaggle set is a compilation built from the ~900-image Afroz "Solar Panel Images Clean and Faulty" set plus web scrapes, so near-duplicates were everywhere. ImageHash with a **4-bit threshold** removed **531** duplicates (1,574 → 556 images). When a duplicate crosses splits, the test copy is kept first, then validation; the training copy is dropped. Consequence: only **13 physical-damage images remain in training** — the main reason damage recall is weak.

> **Caveat:** visual review later found different *views of the same panel* across train and test, which hashing does not catch. The 71% test accuracy is a **preliminary** estimate. A panel-grouped split is the fix.

---

## Detector duplicates: exact SHA-256 check, quarantine instead of crash

`panel solar.v1i.coco.zip` contained an exact train/test duplicate. The first version raised `ValueError`; the user wanted to keep going. The detection-check cell now keeps the first copy (train), moves later copies to `quarantined_duplicates/`, removes their COCO annotations, and logs the count. The Drive ZIP is never modified. Near-duplicates and Roboflow augmented copies may still leak — treat validation mAP as optimistic.

---

## All training runs on Google Colab, never locally

The Mac is an M1 with 8 GB RAM and little free disk — too slow for training. Local work is dataset prep, unit tests and CPU inference. Colab writes checkpoints, logs and metrics to Google Drive after every epoch so a disconnect or GPU-quota cutoff loses nothing.

---

## Resumable training everywhere

- Classifier: per-epoch `*.state.pt` (model, optimizer, RNG, history) written atomically by `vision/training_state.py`; `--resume` continues from the last completed epoch.
- YOLO: `train_yolo_detection()` resumes from `runs/.../yolo/detect/weights/last.pt` with Ultralytics `resume=True`. This saved the 100-epoch run when the GPU quota ran out at epoch 95.
- Emergency cells zip `RUN_DIR` for download and restore it into a fresh runtime.

---

## Colab source checkout: private GitHub with ZIP fallback

The notebook clones/pulls the private repo using the Colab secret `SOLARSAATHI_GITHUB_TOKEN` (read-only Contents). Colab's secret service has timed out mid-session, so `SOURCE_MODE = "zip"` with a repo ZIP in Drive is the fallback.

---

## Checkpoint selection by validation macro F1 **and** physical-damage recall

Extending ResNet-18 from 8 to 12 epochs dropped validation macro F1 0.7015 → 0.6215 and damage recall 50% → 25%. Epoch 8 stays the demo checkpoint. Overall F1 alone can hide damage misses, so both numbers decide. The test split is used once, for reporting — never for picking a model.

## Fair backbone benchmark protocol

Backbone comparisons use the same 224×224 input, split, robust augmentation, class weighting, optimizer, and 12-epoch budget. Each model trains its final feature stage plus the four-class classifier; freezing the entire feature extractor for EfficientNetV2-S and MobileNetV2 made the first benchmark unfairly favor ResNet18. The corrected run is saved under `runs/week-1/fair-benchmark/`.

---

## YOLO detection, not segmentation

The downloaded COCO exports are almost entirely bounding boxes (614 non-empty masks, none for bird droppings). Ultralytics segmentation needs polygon masks. So: detect panel + defect boxes, estimate **affected area ≈ defect box area ÷ panel box area × 100**. True pixel coverage needs SAM-drafted masks that a human reviews in Roboflow/CVAT; test-split masks stay untouched until reviewed. Bounding boxes overestimate irregular shapes (dust, droppings) — say so in the report. The photo classifier and detector are independent models; when their predicted labels conflict, the app hides detector boxes and area estimates rather than showing a potentially misleading location or attributing it to an output pattern. The app loads YOLO lazily and continues without detection when `checkpoints/yolo_best.pt` or Ultralytics is unavailable.

---

## Numbers come from code, never the LLM

Every kWh and PKR figure is computed in `pvmodel/`. The hosted LLM (optional, `genai/hosted.py`) writes only the narrative from deterministic facts and retrieved approved passages; Python validates source IDs, action, language, numbers, and safety before accepting it. Patterns are labelled "possible", never "confirmed". The report recommends a technician for suspected electrical issues and never tells users to climb onto the roof.

## PDF export from the validated analysis

The PDF download is generated by `app/pdf_report.py` from the same immutable `Analysis` object rendered in the browser. A short-lived in-memory token avoids putting photos, CSV contents, or report values in a URL. ReportLab is used for stable pagination and embedded Windows fonts; Urdu text is reshaped with `arabic-reshaper` and `python-bidi`. The server keeps at most 12 recent report objects and returns 404 for an expired token.

---

## Rooftop-array bird-drop data is supplementary only

The Roboflow “bird droppings area on Panel” v5 export is CC BY 4.0, but its images show rooftop arrays rather than the app's single-panel close-up input. Its COCO export has 219 images and 1,818 annotations; category IDs 0 and 1 share the `birddrop` name, but only ID 1 is annotated. The 219 files have no pHash matches against the classifier raw set at threshold 4 (nearest distance 12). The export contains 20 unrotated filename source groups, 196 annotated rotated variants, and 3 images without annotations. The supplementary evaluator retains one unrotated source per group, then applies the four-bit perceptual-hash duplicate check. Visual review suggests the retained photos share one rooftop installation, so panel/site independence is unverified and the result is descriptive only. Its 1/20 positive-only bird-dropping recall is reported separately; it is not a four-class domain-shift score or a replacement for the held-out test.

---

## Stdlib HTTPS web app instead of Streamlit

The plan said Streamlit; the app was built on Python's standard-library server (`app/web.py`) with no new dependency. It binds to loopback only, serves over TLS, sets security headers, caps form size, and escapes user text. Keep it stdlib unless the user approves a framework.

---

## Plan substitutions: torchvision, NOCT model, stdlib web app

The plan named `timm`, `pvlib` and Streamlit. The build uses torchvision ResNet-18 (plus EfficientNetV2-S / MobileNetV2 for the benchmark), a self-written NOCT cell-temperature yield model, and a stdlib HTTPS app. Reason: fewer approved dependencies and nothing extra to install. Cost: no `pvlib` plane-of-array transposition (tilt/azimuth handled by the simple model). State this limitation in the write-up.

---

## Resume YOLO with `resume=True`, never rerun `train_yolo_detection`

`train_yolo_detection` always starts from `yolov8m.pt` into a new `detect2` folder. A cut-off run is finished with `YOLO(last.pt).train(resume=True)` after `prepare_yolo_detection()` rebuilds `data.yaml`, then `YOLO(best.pt).val(split="test")`. Run 2 was finished this way on 2026-11-24. Select on validation; the test split was evaluated once.

---

## Local training must survive power cuts

The machine may lose power. `atomic_save` writes a temp file, fsyncs, then replaces, so a checkpoint is never half-written. `vision.run_stages` skips finished stages, adds `--resume` when a `.state.pt` exists, and appends fsynced timestamped lines to `runs/week-1/<stage>.log`; re-running the same command after a cut continues from the last completed epoch. Known gap: `ultralytics` writes `last.pt` itself (not atomic), so a local YOLO retrain should set `save_period` to keep copies.

---

## Local environment reuses the shared CUDA torch

`.venv` (Python 3.13) links CUDA torch 2.11+cu128 from `C:\Users\PC\Documents\Codex\vision-env` through a `.pth` file; project packages go in `.venv` only. `opencv-python-headless` is used because Windows Application Control blocks the regular `opencv-python` DLL. Global Python 3.12 has no torch; the other global/venv torch builds are CPU-only.

---

## Datasets considered and rejected

| Dataset | Why rejected |
|---|---|
| SPHERE (Kaggle, 14.7 GB) | Grayscale **electroluminescence** images; its notebook's split leaks variants. Not phone RGB. |
| SUPSI damaged PV cells | Lab close-ups of single cells, not whole panels |
| Roboflow `solarpanel.v1i.coco` | All 146 `physical` images duplicated existing splits |
| Roboflow "792-image" copies (FaultDetection, solar panel4, Solarpanels) | Derivatives of the same Afroz corpus |
| InfraredSolarModules | Thermal 24×40 crops — future work only |

Before recommending any new dataset: confirm it is ordinary RGB photos of whole panels, look at sample images, and check overlap with the archives already downloaded.

---

## Photo quality and Grad-CAM

Photo uploads are checked for at least 224 x 224 pixels, Laplacian blur, and local image structure before inference. Noise-like inputs are rejected before either photo model runs. When YOLO is available, its panel box is checked before classifier inference; if no panel is found, the user is asked to upload a clear panel photo. This can reject real panels if the detector misses them, so the message describes an unverified upload rather than claiming no panel exists.

Grad-CAM is an explanatory overlay, not a diagnosis or a localization guarantee. It uses the last convolutional feature map, is added only after successful classification, and highlights image regions influencing the model—not the full extent of dust or damage.

In web reports, Grad-CAM and detector images are grouped under a collapsed native disclosure named **Photo visualizations**. Classification, detector, and production text stays visible without expanding the images.

A Clean photo with no visible detector defects gets an all-clear recommendation only when inverter analysis has no concerning pattern and the calculated loss is zero. A clean-looking photo must not override a possible output fault or a nonzero loss estimate.

---

## Detector overlay and output-loss relationship

The app draws the optional YOLO panel and possible-defect boxes over a bounded JPEG preview so users can see what the detector marked. The displayed box-area percentage is approximate image area; it can include unaffected pixels and is not a percentage of lost generation. PKR loss remains computed only from inverter readings versus weather-adjusted expected output and the tariff. The report may describe a visible issue as a possible contributor when the output pattern is consistent, but it never claims the image proves causation.

---

## Browser-local notification sidebar

The sidebar summarizes alerts from the latest analysis and lets the user set a check-up interval and last completed date. Its schedule is stored in this browser's local storage; it is not linked to an account and does not send notifications while the app is closed. The editable 30-day starting interval is a convenience, not maintenance advice.

---

## Licensing

The Kaggle photo set is **CC BY-NC-SA 4.0** (non-commercial). Fine for the course; a commercial launch would retrain on cleared photos. State it once in reports/write-ups — the user cares about performance, not commercial readiness.
