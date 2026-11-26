# Commands

## Tests

```bash
python3 -B -m unittest discover -s tests -v          # full suite
python3 -B -m unittest tests.test_anomaly -v          # single module
```

## Dataset preparation (local, CPU)

```bash
python3 -m vision.dataset_prep data/raw data/processed eval/results/dataset_split.json   # --max-distance 4
```

## Local environment (Windows, RTX 3080)

`.venv` is Python 3.13. CUDA torch/torchvision are reused from `C:\Users\PC\Documents\Codex\vision-env` through a `.pth` file in `.venv\Lib\site-packages`; project packages (Pillow 12.3.0, ImageHash, ultralytics, pandas, opencv-python-headless) are installed in `.venv` only. Use `.\.venv\Scripts\python.exe`; plain `python` is 3.12 without torch.

```powershell
.\.venv\Scripts\python.exe -B -m unittest discover -s tests
.\.venv\Scripts\python.exe -m vision.run_stages benchmarks --run-dir runs/week-1/fair-benchmark   # fair 224 px / final-stage benchmark
.\.venv\Scripts\python.exe -m vision.grouped_split data/processed data/processed-grouped eval/results/dataset_grouped_split.json --threshold 0.95
.\.venv\Scripts\python.exe -m vision.run_stages benchmarks --data data/processed-grouped --run-dir runs/week-2/grouped-benchmark --models efficientnet_v2_s
.\.venv\Scripts\python.exe -m vision.run_stages week1        # baseline + robust (already complete locally)
```

`vision.run_stages` skips finished stages, adds `--resume` when a `.state.pt` exists, and appends fsynced, timestamped lines to `runs/week-1/<stage>.log`. `atomic_save` fsyncs before replacing, so a power cut cannot leave a half-written checkpoint. Local run artifacts live in `runs/week-1/` (gitignored); the app reads `checkpoints/classifier.pt` and `checkpoints/yolo_best.pt`.

## Training (Colab GPU — the notebook calls these)

```bash
python -u -m vision.train <processed> <out>/classifier.pt <out>/classifier.json \
    --device cuda --epochs 8 --robust --test [--resume] [--model resnet18|efficientnet_v2_s|mobilenet_v2]
```

Notebook functions (after cells 2–9 have run):

```python
train_week_one()                                         # baseline 5 + robust 8 epochs
train_classifier_benchmarks(epochs=12)                   # 3-backbone comparison
train_yolo_detection(epochs=100, model_name="yolov8m.pt")  # resumes from last.pt
prepare_yolo_detection(); generate_mask_drafts()         # SAM drafts, need review
```

## App

Windows one-command demo (starts HTTPS, uses the local classifier and YOLO checkpoints, and opens the browser):

```powershell
.\start-demo.bat
```

```bash
python3 -m app report --sample                                        # offline sample report (stdlib only)
python3 -m app report --csv /path/inverter.csv --capacity 5 --tariff 35 [--photo img.jpg]
python3 -m app serve --port 8443 --tls-cert localhost.crt --tls-key localhost.key
```

## Evaluation

```powershell
.\.venv\Scripts\python.exe -B -m eval.bird_drop_stress_test data\raw\external\roboflow_bird_droppings_v5 --model efficientnet_v2_s
```

This is a supplementary positive-only rooftop-array stress test. It does not replace the primary four-class close-up domain-shift evaluation.

Environment (never hardcode, never commit):

| Variable | Purpose |
|---|---|
| `SOLARSAATHI_NASA_POWER_URL` | NASA POWER hourly point endpoint |
| `SOLARSAATHI_LLM_URL`, `SOLARSAATHI_LLM_MODEL`, `SOLARSAATHI_LLM_API_KEY` | Optional hosted guidance selection |
| `SOLARSAATHI_GITHUB_TOKEN` | Colab secret for private checkout (read-only Contents) |

Photo inference needs `checkpoints/classifier.pt` (epoch 8 from `MyDrive/solarSathi/runs/week-1/`).
