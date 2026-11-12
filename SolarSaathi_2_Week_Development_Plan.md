# SolarSaathi: 2-Week Development Plan (Solo)

**Author:** Muhammad Usman Shaukat | **Duration:** 14 days | **Stack:** Python, PyTorch/timm, Streamlit, NASA POWER API, pvlib, a vector index (FAISS or Chroma), Llama 3.3 70B via hosted API, hosted VLM

## Ground rules

- **Work in tiers.** Core must be finished before Additional work starts. Future work is not touched.
- **Build end-to-end early.** A rough working pipeline by Day 8 beats a polished classifier with nothing around it.
- **Numbers come from code only.** The LLM never computes or changes a rupee or kWh figure.
- **Daily habit (15 min):** commit to Git, write 3 lines in a `LOG.md` (done / blocked / next). These feed the write-up.
- **Time-box:** if a task runs more than 50% over its estimate, take the simpler option and move on.

## Priority tiers

| Tier | Contents |
|---|---|
| **Core** | Fine-tuned classifier (4 labels), NASA POWER client and PV model, inverter CSV analysis, rupee loss, RAG-grounded English report, Streamlit app, evaluation |
| **Additional** | Urdu reports, Grad-CAM, photo quality checks, VLM description |
| **Future work** | Thermal detection, installer dashboard, PDF export |

**Cut order if behind:** Grad-CAM, then Urdu, then photo quality checks.

## Suggested repo layout

```
solarsaathi/
  app/                 # Streamlit pages
  vision/              # dataset prep, training, inference, gradcam
  pvmodel/             # nasa_power.py, expected_yield.py, anomaly.py, loss.py
  genai/               # kb/ (documents), retriever.py, report.py, verify.py
  data/                # raw/, processed/, synthetic/
  eval/                # scripts + results/
  LOG.md
```

---

## Week 1: Build the core

### Day 1: Data and baseline

- Set up repo, environment, Colab notebook, and a `requirements.txt`.
- Download the Kaggle PV Panel Defect Dataset; inspect the 6 classes and decide the mapping to the 4 user-facing labels (Clean, Dusty, Bird droppings, Physical damage). Document what is merged or dropped.
- Run perceptual-hash deduplication (e.g. `imagehash`) across train/val/test; record how many images were removed and the new split sizes.
- Quick class-balance check.

**Done when:** deduplicated, relabelled dataset exists with a split report saved to `eval/results/`.

### Day 2: Train the first classifier

- Fine-tune an EfficientNet or ResNet (via `timm`) on Colab with basic augmentation.
- Train a YOLOv8-cls baseline for comparison if time allows (skip if it costs more than an hour).
- Log macro F1 and per-class precision/recall on the validation set; save the best checkpoint.

**Done when:** a checkpoint with val macro F1 recorded, and a `predict(image)` function returns label and confidence.

### Day 3: Robustness and evaluation

- Add domain augmentation: random perspective, brightness/contrast jitter, blur, synthetic glare overlay.
- Retrain, then evaluate once on the held-out test split. Save confusion matrix and per-class recall.
- Stop tuning after this day unless macro F1 is far below 0.85.

**Done when:** final classifier checkpoint plus test metrics saved. Export weights for CPU inference.

### Day 4: NASA POWER and PV model

- Build the NASA POWER client: request daily (or hourly) irradiance and temperature by latitude/longitude; **cache responses on disk** to respect fair use.
- Implement expected yield: `E = P_rated x (G_poa / G_stc) x [1 - gamma(T_cell - 25)] x eta_system`.
  - Use pvlib for plane-of-array transposition from tilt/azimuth (defaults: tilt near site latitude, south-facing).
  - Cell temperature from a NOCT-based estimate.
  - Defaults: gamma about 0.4%/degC; eta_system about 0.80-0.85.
- Unit-test with a hand-calculated example.

**Done when:** `expected_daily_kwh(profile, dates)` returns sensible values for Islamabad (check against typical specific yield, a few kWh/kWp/day).

### Day 5: CSV parser, synthetic data, anomaly detection

- Write the inverter CSV parser: accept daily or hourly kWh, flexible column names, date parsing, and clear error messages. (Adjust later using formats you learn in interviews.)
- Build the synthetic fault generator from the model's expected output plus noise, with planted cases:
  - gradual soiling drift (about 0.5-1%/day, reset by "cleaning"),
  - step drop (string or inverter fault),
  - uniformly low output,
  - zero-export outage days (must not be flagged as faults).
- Implement anomaly rules on the actual/expected ratio with a tolerance band (start at 12%): clear-day filter, trend detection, step-change detection, uniform-low detection. Label outputs "possible", never "confirmed".

**Done when:** detector runs on all synthetic cases and prints the correct pattern for each.

### Day 6: Loss engine, knowledge base, report pipeline

- Loss engine: `Loss_PKR = (E - A) x tariff` per month; add a cleaning break-even rule (cleaning cost vs accumulated loss) producing "clean now / clean in N days / call a technician".
- Build the knowledge base: 15-25 short documents (manufacturer cleaning guidance, public O&M guidance, safety notes such as avoiding cold water on hot glass). Record the source of each. Embed and index.
- Retriever: query by detected fault and output pattern; return top 2-3 passages with source IDs.
- Report generator: structured JSON (label, confidence, pattern, kWh/rupee figures, retrieved passages) into Llama 3.3 70B with a strict system prompt: use only given numbers, cite guidance used, recommend a technician for suspected electrical issues, never tell the user to climb onto the roof.

**Done when:** a command-line run turns a sample photo plus synthetic CSV into an English report.

### Day 7: Streamlit app (part 1)

- System profile page (kW, panels, city, tariff, optional tilt/azimuth), saved in session or a local JSON file.
- Photo check page: upload, show label and confidence, simple framing instructions.
- Wire the classifier into the page.

**Done when:** a user can set up a profile and get a photo result in the browser.

### Day 8: Streamlit app (part 2) and first full run

- Output check page: CSV upload, actual vs expected chart, pattern flags.
- Report page: generate and display the English report plus the rupee loss figure.
- Run the full flow end to end; fix integration bugs. **This is the Core MVP checkpoint.**
- Start customer-validation outreach: contact 5-8 rooftop owners and 2 installers/EPCs; book 30-minute calls for Days 8-10.

**Done when:** profile, photo, CSV, and report all work in one session. Core is functionally complete.

---

## Week 2: Evaluate, extend, and write up

### Day 9: Additional features (Grad-CAM and quality checks)

- Grad-CAM overlay on the classifier's last convolutional block; show it next to the photo.
- Photo quality check: blur (variance of Laplacian), minimum size, aspect ratio; optionally a VLM prompt ("is this a close-up of a solar panel?").
- Optional VLM description that cross-checks the classifier (flag disagreement to the user).
- Hold interviews as scheduled; take notes in a shared template: willingness to act on rupee reports, branded-report interest, inverter export formats.

**Done when:** overlays and rejection messages work in the app, or are consciously cut.

### Day 10: Evaluation runs

- **Domain shift:** collect 20-30 Creative Commons rooftop photos (Wikimedia Commons; note licence per image). Add 10-15 consented local photos if you can get them. Evaluate and report the drop vs the test split.
- **Output-gap engine:** run on synthetic cases (target at least 90% detection) and report the false-alarm rate on fault-free and outage runs; run the open Solar Power Generation Data and note it is from India, so it tests detection only.
- Finish remaining interviews.

**Done when:** result tables and plots saved in `eval/results/`.

### Day 11: Faithfulness audit and end-to-end tests

- Write `verify.py`: parse every number in a generated report and match it to the input JSON. Run on 30 reports across varied scenarios. Target 100% match; if not, tighten the prompt and move numbers into code-filled slots.
- Spot-check retrieval relevance on 10 test scenarios.
- Test edge cases: bad CSV, missing columns, blurry photo, no photo, no CSV, outage days.

**Done when:** faithfulness result recorded; known bugs fixed or listed.

### Day 12: Urdu and demo scenarios

- Add Urdu report option. Keep numbers in Latin digits so `verify.py` still works. Ask a native speaker (or yourself plus one reviewer) to check clarity and tone.
- Prepare three demo scenarios: (1) dusty panel with gradual drift, (2) clean panel with sudden string drop, (3) outage days correctly ignored.
- Responsive check on phone and laptop widths.

**Done when:** demo scenarios run reliably from saved sample files.

### Day 13: Write-up and demo recording

- Fill in results honestly, including misses and limitations (small domain-shift set, non-commercial dataset, generation data indicates only possible faults).
- Add customer-validation findings and any changes they caused.
- Record a screencast of the three scenarios; tidy the README with setup steps.

### Day 14: Buffer and submission

- Fix anything broken; re-run the full app from a clean environment.
- Final proof of the proposal and write-up against the requirements; confirm page limits.
- Submit.

---

## Milestone checklist

| Checkpoint | Day | Check |
|---|---|---|
| Deduplicated data and splits | 1 | Split report saved |
| Classifier with test metrics | 3 | Macro F1 and per-class recall recorded |
| PV model and anomaly detector | 5 | Correct patterns on all synthetic cases |
| English grounded report from CLI | 6 | Numbers match input JSON |
| **Core MVP in Streamlit** | **8** | Photo + CSV + report in one session |
| Evaluation tables | 10 | Domain shift, anomaly detection, false alarms |
| Faithfulness audit | 11 | 30 reports checked |
| Urdu and demos | 12 | Three scenarios run cleanly |
| Submission | 14 | Write-up, demo, code |

## Risk watch

| Risk | Early sign | Response |
|---|---|---|
| Classifier below 0.85 macro F1 | Val F1 stuck on Day 3 | Report honestly; check class mapping and dedup before more tuning |
| PV model off for local conditions | Expected yield far from typical Islamabad values | Calibrate eta_system on cleanest days; widen tolerance; state limits |
| LLM alters numbers | verify.py failures | Fill numbers via templated slots in code; shorten prompt |
| Interviews hard to schedule | No replies by Day 8 | Switch to a short questionnaire sent to owners and installers |
| Time pressure | Core MVP not working by Day 8 | Cut Grad-CAM, then Urdu, then quality checks |
| Dataset licence limits | Unclear licence on a Roboflow set | Do not use it; note as "to be checked" |

## Hours guide (about 6-8 focused hours per day)

| Phase | Share of time |
|---|---|
| Vision model (Days 1-3, 9) | 25% |
| PV model, anomaly, loss (Days 4-6) | 25% |
| GenAI and RAG (Day 6, 11-12) | 15% |
| App (Days 7-8, 12) | 15% |
| Evaluation and interviews (Days 8-11) | 10% |
| Write-up and buffer (Days 13-14) | 10% |
