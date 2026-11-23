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

## Training (Colab GPU only — the notebook calls these)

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

```bash
python3 -m app report --sample                                        # offline sample report (stdlib only)
python3 -m app report --csv /path/inverter.csv --capacity 5 --tariff 35 [--photo img.jpg]
python3 -m app serve --port 8443 --tls-cert localhost.crt --tls-key localhost.key
```

Environment (never hardcode, never commit):

| Variable | Purpose |
|---|---|
| `SOLARSAATHI_NASA_POWER_URL` | NASA POWER hourly point endpoint |
| `SOLARSAATHI_LLM_URL`, `SOLARSAATHI_LLM_MODEL`, `SOLARSAATHI_LLM_API_KEY` | Optional hosted guidance selection |
| `SOLARSAATHI_GITHUB_TOKEN` | Colab secret for private checkout (read-only Contents) |

Photo inference needs `checkpoints/classifier.pt` (epoch 8 from `MyDrive/solarSathi/runs/week-1/`).
