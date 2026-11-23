# SolarSaathi

SolarSaathi checks panel photos and compares inverter generation against a weather-adjusted PV estimate. The English report summarizes possible output patterns, estimated loss in PKR, and sourced maintenance guidance.

## Train the classifier in Colab

Open `notebooks/train_classifier.ipynb` in a GPU runtime. Keep the dataset ZIP at `MyDrive/solarSathi/archive.zip`. For GitHub checkout, give the notebook access to the Colab secret `SOLARSAATHI_GITHUB_TOKEN` with read-only Contents permission for the private repository. The ZIP checkout option also works.

Run **Setup**, **Check out source**, **Prepare data**, **Training functions**, and **Train** in order. Use the emergency cells individually to export or restore an interrupted run. The notebook stores checkpoints, validation history, and logs under `MyDrive/solarSathi/runs/week-1`. Download the completed `classifier.pt` to `checkpoints/classifier.pt` and keep `classifier.json` for the evaluation.

The downloaded Kaggle release had 1,574 files. The preprocessing run excluded electrical-damage and snow-covered photos and removed 531 perceptual duplicates with a four-bit threshold. The split report contains the retained class counts and uses test, validation, then training priority. The data and checkpoints are stored locally. [Kaggle data card](https://www.kaggle.com/datasets/alicjalena/pv-panel-defect-dataset) · [Split report](eval/results/dataset_split.json)

## Train locally (RTX 3080, Windows)

Use `.venv` (Python 3.13, CUDA torch); `.claude/skills/commands.md` explains how it is built. Training is restartable after a power cut: run the same command again.

```powershell
.\.venv\Scripts\python.exe -B -m unittest discover -s tests
.\.venv\Scripts\python.exe -m vision.run_stages benchmarks
```

Logs and checkpoints go to `runs/week-1/` (gitignored). The app reads `checkpoints/classifier.pt` and `checkpoints/yolo_best.pt`.

## Run the app

The browser app, CSV analysis, and sample report use Python’s standard library. Photo inference uses a Colab checkpoint, PyTorch, torchvision, and the approved packages in `requirements.txt`. The local sample works with Python alone.

```sh
python3 -m app report --sample
```

Start the loopback web app with a localhost TLS certificate and matching key. Use a certificate trusted by your browser and open the HTTPS address printed at startup. Select **Run sample** for a simulated soiling scenario, or upload a close-up photo and an inverter CSV.

```sh
python3 -m app serve --port 8443 --tls-cert /path/to/localhost.crt --tls-key /path/to/localhost.key
```

For live CSV analysis, set `SOLARSAATHI_NASA_POWER_URL` to the documented hourly point endpoint before starting the app. Weather responses are cached under `data/cache/nasa`. The app uses Pakistan time and accepts daily totals or interval energy readings in kWh. Use the inverter’s energy readings, in a format such as the example below. [NASA POWER API documentation](https://power.larc.nasa.gov/docs/tutorials/service-data-request/api/)

```sh
export SOLARSAATHI_NASA_POWER_URL=https://power.larc.nasa.gov/api/temporal/hourly/point
python3 -m app report --csv /path/to/inverter.csv --capacity 5 --tariff 35
```

```csv
date,energy_kwh
2025-06-02,18.4
2025-06-03,16.9
```

The local report ranks maintenance passages by the photo label and output pattern. To enable hosted guidance selection, configure `SOLARSAATHI_LLM_URL`, `SOLARSAATHI_LLM_MODEL`, and `SOLARSAATHI_LLM_API_KEY` in the runtime environment. The provider receives the report context and retrieved passages. Python calculates every figure and composes the final report from approved guidance. [Chat completions API example](https://console.groq.com/docs/api-reference)

## Verify

With the project’s image and PyTorch dependencies available, run `python3 -m unittest discover -s tests -v`. The suite covers split deduplication, checkpoint recovery, output patterns, monthly loss, report fallback, and the upload flow. The local HTTPS server is for development and binds only to loopback.
