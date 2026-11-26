# SolarSaathi

SolarSaathi checks panel photos and compares inverter generation against a weather-adjusted PV estimate. The report can be selected in English or Urdu and summarizes possible output patterns, estimated loss in PKR, and sourced maintenance guidance.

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

The fair benchmark uses 224×224 inputs and fine-tunes the final feature stage plus classifier for every backbone. Its results are stored under `runs/week-1/fair-benchmark/`. The app now uses the corrected EfficientNetV2-S checkpoint by default; pass `--model resnet18` or `--model mobilenet_v2` when using another compatible checkpoint.

The leakage-reduced check uses `vision.grouped_split` to cluster visually similar images because the source has no panel IDs. Its EfficientNetV2-S held-out macro F1 is 0.807, so the 0.85 target is not claimed as robust.

When `checkpoints/yolo_best.pt` and Ultralytics are available, photo reports show the detected panel and possible defects in a labeled image overlay, plus an approximate bounding-box area. The report explains that this image area is not an estimate of lost electricity. If the classifier and detector disagree, defect boxes and area estimates are hidden because the location is not reliable. If inverter readings are also available, the report describes the observed output pattern and PKR estimate separately; it does not claim the photo proves the cause. Detection is optional; classifier reports still work without the detector.

Uploaded photos must be at least 224 x 224 pixels and pass blur and image-structure checks. Noise-like images are rejected before classifier or detector inference; when YOLO is available but cannot verify a panel, photo classification is skipped while inverter history analysis continues. The web and CLI reports generate a Grad-CAM overlay when image inference succeeds. In web reports, Grad-CAM and detector images are hidden under the collapsed **Photo visualizations** section until expanded. The overlay indicates areas that influenced the classifier, not the full extent of dust or damage.

The web dashboard includes a sidebar with alerts from the latest analysis and a user-configurable routine check-up reminder. The interval and last completed date are saved in the current browser only; the reminder is shown when the app is opened and does not send notifications while it is closed. The default 30-day interval is editable and is not a maintenance recommendation.

Run the synthetic output-gap evaluation with `python -m eval.output_gap_eval`; results are written to `eval/results/output_gap_eval.json`.

Run the numeric faithfulness audit with `python -m eval.faithfulness_eval`; it checks 150 generated reports against code-approved values and writes `eval/results/faithfulness_eval.json`.

Generate the three Week 2 demos with `python -m eval.demo_scenarios`; outputs are saved to `eval/results/demo_scenarios.json`.

The 10-case retrieval relevance review is recorded in `eval/results/retrieval_relevance_audit.json`: 7 cases were fully relevant and 3 partially relevant, with no irrelevant or unsafe guidance. The review is qualitative, not a user study.

The sample app was visually checked in a browser at 320 px, 390 px, and 1366 px viewport widths. It has no page-level horizontal overflow; the wide inverter table scrolls within its own container on narrow screens.

Evaluate a strict four-class domain-shift photo set with `python -m eval.domain_shift path/to/manifest.json`. The manifest must list close-up RGB images with their 4-class label, HTTPS source, Creative Commons licence name, and licence URL. The result remains pending until suitable independently sourced photos are available.

The separate Roboflow CC BY 4.0 bird-dropping export can be evaluated as a positive-only rooftop-array stress test with `python -m eval.bird_drop_stress_test data/raw/external/roboflow_bird_droppings_v5`. It keeps one unrotated image per filename source group, removes perceptual duplicates, and writes `eval/results/bird_drop_stress_test.json`. The current descriptive result is 1/20 bird-dropping recall (5%). Visual review suggests the photos share one rooftop installation, so this is not considered an independent, report-ready estimate; it is not four-class macro F1 and does not replace the primary domain-shift evaluation.

Logs and checkpoints go to `runs/week-1/` (gitignored). The app reads `checkpoints/classifier.pt` as EfficientNetV2-S by default and `checkpoints/yolo_best.pt` for the future detector.

## Run the app

The browser app, CSV analysis, and sample report use Python’s standard library. Photo inference uses a Colab checkpoint, PyTorch, torchvision, and the approved packages in `requirements.txt`. The local sample works with Python alone.

Completed analyses expose a **Download PDF report** link. The PDF is generated from the same validated analysis object as the browser result and includes the recommendation, VLM evidence, loss summary, daily output table, and retrieved maintenance sources. The download token is short-lived and kept in the local server process.

```sh
python3 -m app report --sample
```

### One-command Windows demo

Double-click `start-demo.bat` in the repository folder, or run:

```powershell
.\start-demo.bat
```

The script checks `.venv` and both model checkpoints, creates a local self-signed TLS certificate if needed, configures the NASA POWER hourly endpoint, starts the app, and opens it in your browser at `https://localhost:8765/`. Press Ctrl+C in the script window to stop the server. A browser certificate warning may appear because the certificate is local and self-signed; the script does not add it to the Windows trust store. Server logs and the certificate are kept under `%LOCALAPPDATA%\SolarSaathi`.

The web app remains loopback-only; uploads require an HTTPS localhost/loopback origin on the server port (`localhost` and `127.0.0.1` are treated as aliases). If a browser sends an opaque `Origin: null`, its `Sec-Fetch-Site` must be `same-origin`. **Run sample** works without network access; live inverter CSV analysis needs internet access to NASA POWER. Hosted guidance remains optional and uses the local fallback unless its environment variables are configured.

### Manual server command

For other environments, start the loopback web app with a localhost TLS certificate and matching key. Use a certificate trusted by your browser and open the HTTPS address printed at startup. Select **Run sample** for a simulated soiling scenario, or upload a close-up photo and an inverter CSV.

```sh
python3 -m app serve --port 8443 --tls-cert /path/to/localhost.crt --tls-key /path/to/localhost.key
```

For live CSV analysis, the app uses the documented NASA POWER hourly point endpoint by default; you can override it with `SOLARSAATHI_NASA_POWER_URL`. Weather responses are cached under `data/cache/nasa`. The panel photo is the primary input. A CSV is optional: without one, the app reports the possible visible condition and any reliable detector area only; with meter readings, it adds weather-adjusted trends and PKR loss estimates. Uploaded CSVs are saved in that browser and merged by date on later submissions, so a new month extends the existing trend. [NASA POWER API documentation](https://power.larc.nasa.gov/docs/tutorials/service-data-request/api/)

```sh
export SOLARSAATHI_NASA_POWER_URL=https://power.larc.nasa.gov/api/temporal/hourly/point
python3 -m app report --csv /path/to/inverter.csv --capacity 5 --tariff 35
```

```csv
date,energy_kwh
2025-06-02,18.4
2025-06-03,16.9
```

The local report retrieves up to five richer, approved maintenance passages from `genai/kb.py` through a persistent SQLite vector database at `data/rag/solar_knowledge.sqlite3`, using the photo label, output pattern, and outage state. Tag-aware ranking adds case-specific safety and maintenance relevance. The report presents the retrieved sources and structured sections for what was found, why it matters, next steps, urgency, and escalation. To enable hosted mode through Groq, copy `.env.example` to `.env` and set `SOLARSAATHI_LLM_API_KEY`; the default endpoint is `https://api.groq.com/openai/v1/chat/completions` and the default report model is `openai/gpt-oss-20b`. Set `SOLARSAATHI_VLM_MODEL` to enable the optional VLM photo cross-check (the default is `qwen/qwen3.8-27b`), using `SOLARSAATHI_VLM_API_KEY` or the report key. You may override the endpoint and models with the corresponding environment variables. The VLM only describes visible evidence; deterministic Python code calculates every figure and approves the action. The report LLM writes only the language narrative from supplied facts and retrieved source IDs; schema, source, urgency, number, language, and safety guardrails reject unsafe or unsupported output and fall back locally. [Groq API documentation](https://console.groq.com/docs/api-reference)

For a reproducible local integration check, use `data/examples/week1_inverter.csv` with a close-up panel image from `data/processed/test/`; the test suite exercises photo inference, cached NASA weather, CSV analysis, loss calculation, and report generation together. The [demo/](demo/README.md) folder contains four ready-to-upload photos with matching classifier/detector example outputs, plus an example inverter CSV. A clean photo gets an all-clear only when no detector defects, output issue, or calculated loss are present; inverter warnings remain visible if the uploaded readings indicate a concerning pattern. The demo images are CC BY 4.0 copies from the Roboflow Panel Solar v1 dataset and are examples, not an accuracy evaluation. Customer-validation fallback questions are in `docs/customer-validation-questionnaire.md`.

## Verify

With the project’s image and PyTorch dependencies available, run `python3 -m unittest discover -s tests -v`. The suite covers split deduplication, checkpoint recovery, output patterns, monthly loss, report fallback, and the upload flow. The local HTTPS server is for development and binds only to loopback.
