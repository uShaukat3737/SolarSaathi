- Done — Replaced tag-only RAG retrieval with a persistent local SQLite vector database (`genai/vector_store.py`, `data/rag/solar_knowledge.sqlite3`). The report now visibly says “local SQLite vector knowledge base”; retrieval remains limited to approved Canadian Solar, DOE, and NREL passages, with scenario checks for damage, dust, bird soiling, outages, and monitoring. Added persistence/relevance regression coverage; all 68 tests pass.
- Blocked — This is a local deterministic hashed-text vector index, not a hosted semantic-embedding service; it is chosen for offline reliability and no extra database dependency.
- Next — If the demo needs more breadth, add approved source packs for tariff/billing, warranty/maintenance records, weather interpretation, and installer handoff—not synthetic technical claims.

- Done — Added the proposal's English/Urdu report choice. The web form now includes a language selector; Urdu reports render right-to-left with translated photo findings, output-pattern findings, PKR explanations, and recommended actions, while all loss arithmetic and source selection remain code-controlled. Added regression coverage and verified a live Urdu photo submission. The full suite passes with 66 tests.
- Blocked — Retrieved maintenance-source excerpts remain in their original English wording; the core report narrative and recommendation are translated.
- Next — Finish the write-up and demo recording, showing both language options.

- Done — Verified the local `.env` Groq configuration with `openai/gpt-oss-20b`. Fixed Groq rejecting Python's default user agent, updated the hosted client to identify itself, and changed the fallback model to the current Groq model. Restarted the HTTPS server and completed a live dusty-panel photo + July CSV submission; the browser report returned inverter output/loss results and explicitly showed hosted RAG mode. The full suite passes with 64 tests.
- Blocked — The classifier/detector still need stronger independent close-up domain-shift evidence; the live demo verification does not change the grouped-split accuracy limitation.
- Next — Finish the write-up and demo recording, and document detector false positives and the absence of a report-ready external four-class evaluation.

- Done — Added automatic local `.env` loading with `.env.example`, Git exclusion for the real secret file, and regression coverage. Groq/NASA settings can now be configured in `.env`; the full suite passes with 64 tests.
- Blocked — The actual Groq key is not present yet.
- Next — Copy `.env.example` to `.env`, add the Groq key, restart the app, and verify hosted guidance mode.

- Done — Made the RAG layer visible in the browser report: it now states the number of approved passages retrieved from `genai/kb.py`, the guidance mode, and keeps source links visible. Added Groq defaults for `llama-3.3-70b-versatile`; setting `SOLARSAATHI_LLM_API_KEY` activates hosted source selection. All 63 tests pass.
- Blocked — The Groq key has not been configured in this environment, and the key must remain outside Git. Urdu narrative output is not enabled yet; the current report remains English and deterministic.
- Next — Set the Groq key on the server, restart SolarSaathi, and verify the report changes from local guidance mode to hosted guidance mode.

- Done — Fixed multi-month inverter analysis: NASA POWER requests are now chunked for histories longer than its 62-day limit, and the July/August demo CSVs are weather-shaped for the Islamabad 5 kW profile. June → July → August now produces `possible_soiling` with an estimated demo loss of about PKR 18,271. All 63 tests pass.
- Blocked — The shaped July/August values are synthetic presentation data, not real household meter readings; changing the demo city/profile can change the pattern.
- Next — Restart the server, clear old SolarSaathi browser history if needed, then upload the three demo CSVs in order.

- Done — Corrected the workflow so a photo-only homeowner submission no longer receives synthetic demo meter readings. The photo remains primary; real CSV readings add output trends and PKR loss, while the three demo CSVs are uploaded explicitly for presentations.
- Blocked — RGB imagery alone cannot establish a causal PKR loss; without meter readings the report must stay visual and label findings as possible.
- Next — Verify photo-only visual output, then run the explicit June → July → August CSV demo sequence.

- Done — Normal Analyze submissions now use the documented NASA POWER endpoint by default when `SOLARSAATHI_NASA_POWER_URL` is not set, so the web workflow no longer depends on the launcher having exported that variable. Sample mode remains network-free.
- Blocked — The server must still be restarted after this change, and live analysis still needs outbound access to NASA POWER unless the requested dates are already cached.
- Next — Restart the server and click Analyze system with a photo only; confirm the demo inverter trend and photo result render.

- Done — Fixed photo-only submissions so a YOLO panel-verification miss no longer hides the saved/demo inverter trend. Photo classification is skipped when the detector cannot verify a panel, while inverter analysis continues. All 62 tests pass.
- Blocked — The weather-adjusted trend still requires the NASA POWER endpoint; start the app with `start-demo.bat` or configure `SOLARSAATHI_NASA_POWER_URL`.
- Next — Restart the server and retry the panel-only upload; verify the demo trend is visible even if the detector reports no panel.

- Done — Added browser-local inverter history. The web app initializes history from `demo/inverter_gradual_soiling.csv`, sends saved history with each submission, merges uploaded readings by date, and shows the combined trend. Uploaded readings replace an older copy of the same date. Added regression coverage; all 62 tests pass in `.venv`.
- Blocked — History is stored per browser and is not synchronized across browsers or servers. NASA POWER access is still required for live weather-adjusted estimates.
- Next — Restart the local app, submit without a CSV to confirm the demo trend, then upload a later-month CSV and confirm the chart includes both periods.

- Done — Updated the normal web Analyze flow to use `demo/inverter_gradual_soiling.csv` when no inverter CSV is uploaded, while prioritizing an uploaded CSV and clearly labeling the fallback in the report. Added regression coverage; the full 61-test suite passes in `.venv`.
- Blocked — No blockers for the fallback behavior. The system still needs NASA POWER access to calculate weather-adjusted results.
- Next — Restart the local app and verify a photo-only submission shows the bundled demo readings, then upload a real CSV to confirm it overrides the fallback.

- Done — Verified the downloaded image splits, built the resumable Colab workflow, and checked the Week 1 web and CLI flows with synthetic output and live NASA POWER weather.
- Blocked — The final Colab checkpoint and held-out metrics are pending. The optional hosted guidance client has fixture coverage and still needs a live provider run.
- Next — Load the finished Colab checkpoint and verify a real photo and inverter CSV in the same web session.

## 2026-11-24
- Done — Resumed YOLOv8m from epoch 96 and finished 100 epochs. Held-out test mAP@50 0.954, mAP@50-95 0.822 (panel 0.989, cracked 0.926, dusty 0.946). Validation mAP@50 0.936.
- Blocked — The test split has no bird_drop instances and validation has only 24, so that class is weakly evidenced. The classifier is still at macro F1 0.712 (target 0.85).
- Next — Copy `best.pt` and `classifier.pt` into `checkpoints/`, then verify a real photo and inverter CSV in the same web session.
- Done — Local setup on the RTX 3080: `.venv` (Python 3.13) reusing CUDA torch 2.11+cu128, all 27 tests pass. Colab artifacts moved into `runs/week-1/`, `checkpoints/classifier.pt`, `checkpoints/yolo_best.pt` and `data/archives/`. Added `vision.run_stages` (restartable, logged) and fsync in `atomic_save` for power-cut safety.
- Blocked (fixed) — Colab: `ImportError: cannot import name '_Ink' from 'PIL._typing'` on `import ultralytics` after a Pillow upgrade; fixed by reinstalling Pillow and restarting the runtime. Local: Windows Application Control blocked the `opencv-python` DLL (`DLL load failed while importing cv2`); fixed with `opencv-python-headless`. Global Python 3.13 and another project's venv only have CPU torch.

## 2026-11-24 (end of day)
- Done — Reviewed Week 1 against the plan: Days 1-6 complete; Days 7-8 built as a stdlib web app (not Streamlit); `timm`/`pvlib`/Streamlit substitutions recorded in design-decisions. Docs synced (project-scope, design-decisions, README local section).
- Blocked — Classifier macro F1 0.712 vs 0.85 target. Real photo + CSV end-to-end run not done. Hosted LLM path never run live. Customer outreach not started or recorded.
- Next (tomorrow) — 1) `.\.venv\Scripts\python.exe -m vision.run_stages benchmarks` (3 models x 12 epochs; close Chrome/Steam/Discord first; after any power cut rerun the same command). 2) While it trains: real photo + inverter CSV through the web app. 3) Start outreach (questionnaire fallback). 4) Then wire YOLO (`checkpoints/yolo_best.pt`) into the app.

## 2026-11-24 (Week 1 closeout)
- Done — Completed the local classifier benchmark. Best validation macro F1: ResNet18 0.7060 with 0.500 physical-damage recall; MobileNetV2 0.6080 / 0.300; EfficientNetV2-S 0.3909 / 0.075. Kept the epoch-8 ResNet checkpoint. Added a reproducible held-out-photo + inverter-CSV integration test using cached NASA weather; all tests pass. Local fallback guidance is confirmed as the shipping path when no hosted provider is configured. Added the customer-validation questionnaire fallback.
- Blocked — Live hosted-LLM validation needs provider URL/model/key. Interviews need actual owner and installer respondents. The classifier remains below the 0.85 target; this is recorded rather than hidden.
- Next — Week 2: panel-grouped classifier split, YOLO app wiring, output-gap evaluation, faithfulness audit, and demo scenarios.

## 2026-11-24 (fair classifier benchmark)
- Done — Corrected the backbone comparison: all models now use 224×224 inputs and train their final feature stage plus classifier under the same split, augmentation, class weighting, optimizer, and 12-epoch budget. EfficientNetV2-S led with validation macro F1 0.7958 / damage recall 0.825 and held-out test macro F1 0.8376; ResNet18 scored 0.7491 / 0.650 and 0.7334 test; MobileNetV2 scored 0.7288 / 0.475 and 0.8173 test. Added regression coverage for the fine-tuning policy.
- Blocked — The EfficientNetV2-S result is below the 0.85 test target and has not yet replaced the production ResNet checkpoint; a panel-grouped split is still needed before promotion.
- Next — Review/promote the corrected checkpoint only after the grouped split, then continue YOLO app wiring and Week 2 evaluation.

## 2026-11-24 (production checkpoint)
- Done — Promoted the corrected EfficientNetV2-S checkpoint to `checkpoints/classifier.pt`, made CLI/server loading model-aware with `--model`, verified a real photo-only CLI inference, and measured approximately 0.051 seconds per image on CPU. Full suite remains green at 29 tests.
- Blocked — Grouped-split confirmation and hosted LLM/customer validation remain external or Week 2 work; the held-out test macro F1 is 0.8376, just below the 0.85 target.
- Next — Week 2 starts with grouped-split confirmation, then YOLO app wiring and evaluation/faithfulness work.

## 2026-11-24 (grouped-split confirmation)
- Done — Built the visual-group proxy split with 520 groups and retrained EfficientNetV2-S. On 389 train / 83 validation / 84 test images, best validation macro F1 was 0.9401; held-out test macro F1 was 0.8066 and physical-damage recall 0.6667. The grouped test result is now the honest robustness estimate.
- Blocked — The dataset has no true panel IDs, and the grouped test has only 9 physical-damage images. The 0.85 target is not met on this leakage-reduced estimate; the grouped checkpoint is not promoted.
- Next — Start Week 2 with YOLO app wiring, output-gap evaluation, and faithfulness audit while reporting both split estimates and the grouping limitation.

## 2026-11-25 (Week 2 — detector integration)
- Done — Added optional YOLO inference to the app. It loads `checkpoints/yolo_best.pt` once, returns panel and defect boxes with confidence, estimates affected area from bounding boxes, and renders the result in CLI/web reports. Missing checkpoints, no detections, and multiple defects are covered by tests. Real CLI verification detected one panel and no defects on a held-out clean image.
- Blocked — Detector bounding boxes overestimate irregular defect coverage, and `bird_drop` has no held-out test instances; report these limitations.
- Next — Output-gap evaluation and report-faithfulness audit.

## 2026-11-25 (Week 2 — output-gap evaluation)
- Done — Added a reproducible 100-seed output-gap evaluation. Soiling, step-drop, and uniform-low detection were each 100%; healthy and outage false-alarm rates were both 0%. Outage runs correctly preserved two excluded zero-output days. Results are saved in `eval/results/output_gap_eval.json`.
- Blocked — This validates the synthetic generator only; field/domain-shift evaluation is still pending.
- Next — Implement the report faithfulness audit, then prepare Week 2 demo scenarios.

## 2026-11-25 (Week 2 — faithfulness audit)
- Done — Added `genai.verify` and audited 150 generated reports across 30 seeds and 5 scenarios. All 150 passed numeric faithfulness checks; tampered values are rejected. Results are saved in `eval/results/faithfulness_eval.json`.
- Blocked — The audit covers generated structured reports and local code composition; live hosted-provider validation still needs credentials.
- Next — Prepare the three Week 2 demo scenarios and run the final full test suite.

## 2026-11-25 (Week 2 — demo scenarios)
- Done — Added and ran three reproducible demos: dusty panel/gradual soiling, sudden string drop, and outage days correctly ignored. All passed; outputs are saved in `eval/results/demo_scenarios.json`.
- Blocked — Customer photo/domain-shift validation and hosted LLM validation still require external inputs.
- Next — Run the final full suite and begin domain-shift/photo-quality work if time allows.

## 2026-11-25 (responsive, photo-quality, and Grad-CAM)
- Done — Polished mobile form/button/table behavior, added photo size and blur checks, and added a Grad-CAM PNG overlay for the classifier. Full suite passes at 40 tests.
- Blocked — Visual browser verification, domain-shift data, hosted-provider credentials, and customer responses still require external work or user input.
- Next — Complete the write-up, demo recording, and final submission; record external validation items as limitations.

## 2026-11-25 (domain-shift evaluation setup)
- Done — Added a licensed-manifest evaluator with macro F1, per-class metrics, confusion matrix, split-drop estimates, and provenance checks. Added a pending result file rather than fabricating a score.
- Blocked — The existing Roboflow Panel Solar v1 archive has only 3 distinct bird-drop scenes with visible annotation boxes. The larger CC BY 4.0 source shows rooftop arrays, not single-panel close-ups; a 154-image project mostly duplicates Kaggle, and a 264-image project is thermal.
- Next — Screened the downloaded v5 export and ran its separate bird-drop stress test; continue searching for licensed single-panel close-up photos before attempting the primary four-class evaluation.

## 2026-11-25 (supplementary bird-dropping stress test)
- Done — Added a reproducible COCO evaluator, verified CC BY 4.0 metadata and no pHash matches against the classifier raw set, and retained one unrotated image per filename source group. On 20 source images, EfficientNetV2-S detected 1 bird-dropping image (5% recall); output is in `eval/results/bird_drop_stress_test.json`.
- Blocked — The 219-image export contains only 20 filename source groups (196 rotated variants excluded); visual review suggests those images share one rooftop installation. The result is positive-only, not independent/report-ready, and cannot replace the primary four-class close-up evaluation.
- Next — Seek a licensed, non-overlapping set of single-panel close-up RGB photos for a proper four-class domain-shift estimate.

## 2026-11-25 (session handoff)
- Done — Verified the Roboflow v5 COCO export contains 219 images, 1,818 annotations, 216 annotated positives, and 3 unannotated images. COCO category ID 1 carries all annotations; ID 0 duplicates its `birddrop` name but is unused. Full-export pHash comparison against 1,574 classifier raw images found no matches at threshold 4 (nearest distance 12). The 44-test suite passes; evaluation work was committed as `7dbe8f0` and `6a1e335` and pushed to `week-1-notebook-detection`.
- Blocked — The 20 retained unrotated images visually appear to share one rooftop installation, so 1/20 (5%) recall is descriptive only. The strict four-class close-up evaluation remains pending. The India generation dataset is not present locally; the 10-case retrieval relevance audit and browser visual check remain undone.
- Next — Resume with the retrieval relevance and phone/laptop visual checks (no data download needed); obtain the India dataset only if time permits. Then prioritize the primary domain-shift data search, write-up, demo recording, and final submission.

## 2026-11-26 (retrieval and responsive visual checks)
- Done — Reviewed 10 retrieval scenarios; 7 returned fully relevant guidance, 3 partial, none wholly irrelevant or unsafe. The detailed scenario inputs, returned IDs, sources, and notes are in `eval/results/retrieval_relevance_audit.json`. Visually checked the sample form/report at 320 px, 390 px, and 1366 px in a browser. Fixed a results-grid min-width bug found on mobile; page-level horizontal overflow is gone, while the wide inverter table scrolls internally. The regression test failed before the CSS fix and passed afterward.
- Blocked — The three partial retrieval cases show opportunities to improve conditional-cleaning, insufficient-data, and outage-dominated bird guidance. Browser sizes were emulated, not physical devices. India generation data is not downloaded; the primary four-class external photo evaluation remains pending.
- Next — Resume with the highest-value retrieval improvements only if time permits, then consider the India-data sanity check, finish the write-up/demo, and run a clean-environment final verification.

## 2026-11-26 (detector overlay and loss explanation)
- Done — Added a labeled panel/defect-box image overlay and a plain-language explanation that reports inverter-based PKR loss separately from approximate photo-box area. The report relates visible defects to output patterns cautiously and does not infer causation. All 49 tests pass; the synthetic 20% bird-dropping example was visually checked at 320, 390, and 1366 px with no page overflow.
- Blocked — Detector box coverage remains approximate and can include unaffected pixels; no new model training or accuracy claims were made.
- Next — Resume the remaining Week 2 write-up, demo recording, and external validation work.

## 2026-11-26 (noise rejection and real-photo run)
- Done — Added a noise-like image-structure check before either photo model, plus YOLO panel verification before classifier inference. Uploaded a real held-out bird-droppings panel photo in the app: the classifier predicted Bird droppings; YOLO found a panel and returned six possible-cracking boxes (4.32% combined box area). A noise-only upload displayed a clear re-upload message and did not invoke either model. The real photo, detector overlay, and Grad-CAM loaded in the browser; all 52 tests pass.
- Blocked — The possible-cracking boxes on this bird-droppings example appear to be detector false positives. This single qualitative run is not an accuracy estimate.
- Next — Investigate detector class confusion and continue the Week 2 write-up/demo and remaining external validation.

## 2026-11-26 (notification sidebar)
- Done — Added a responsive sidebar with alerts from the latest analysis and browser-local routine check-up reminders. Browser testing verified a custom interval persists after reload, the next-due date is calculated correctly, and the sidebar works in desktop and mobile layouts. All 54 tests pass.
- Blocked — Reminder schedules are specific to this browser and appear only when the app is opened; there is no push notification or account sync. Alerts summarize only the latest analysis.
- Next — Continue the Week 2 write-up/demo and remaining external validation.

## 2026-11-26 (collapsible photo visualizations)
- Done — Grouped detector and Grad-CAM images under a collapsed **Photo visualizations** disclosure while keeping analysis text visible. Added regression coverage for collapsed-by-default markup and both images inside the disclosure.
- Blocked — None for this UI change.
- Next — Continue the Week 2 write-up/demo and remaining external validation.

## 2026-11-26 (demo inputs)
- Done — Added `demo/panel_photo_dusty.jpg` and `demo/inverter_gradual_soiling.csv` as ready-to-upload inputs, plus instructions with profile settings and observed model output.
- Blocked — The bundled photo is a held-out rooftop-array image, not the intended single-panel close-up; the example CSV is not paired with that photo.
- Next — Use the folder for the live demo, then complete the write-up and demo recording.

## 2026-11-26 (four-class demo and clean all-clear)
- Done — Added clean, dusty, bird-dropping, and physical-damage demo photos from the CC BY 4.0 Roboflow Panel Solar v1 archive. All four passed photo-quality checks and the selected classifier/YOLO predictions agreed. Clean photo-only reports now say no photo-based maintenance action is needed only if no detector defects are marked; panel-only detection no longer incorrectly says the panel box is missing. Regression tests verify detector and inverter warnings are not suppressed. All 58 tests pass.
- Blocked — These are selected examples from rooftop/detector data, not independent accuracy evidence or the intended close-up phone-photo domain. A separate local-only check of user phone photos showed several true-labeled examples fail the YOLO panel gate or produce model disagreements; two inverter-report screenshots also pass the current photo checks. Those personal images were not added to the repository.
- Next — Use the four examples in the demo, then finish the write-up/recording and remaining external validation.

## 2026-11-26 (one-command Windows demo launcher)
- Done — Added `start-demo.bat` and `start-demo.ps1` to validate the local environment/checkpoints, prepare local TLS files, set the NASA POWER endpoint, start the HTTPS app, and open the browser. Smoke-tested the live app with an HTTPS 200 response on port 8765.
- Blocked — The generated localhost certificate is self-signed and may show a browser warning; it is not installed into the Windows trust store. Live CSV analysis still requires internet access to NASA POWER.
- Next — Launch the demo with `start-demo.bat`; continue the write-up, recording, and remaining external validation.

## 2026-11-26 (demo upload origin validation)
- Done — Reproduced the exact-host comparison rejecting an HTTPS localhost origin when the request Host used `127.0.0.1`; a real browser retry then exposed `Origin: null`. Upload validation now accepts HTTPS loopback origins on the WSGI server port, including when `Host` omits that port, and accepts an opaque origin only when browser fetch metadata says `same-origin`. The photo+CSV flow and rejection of remote, insecure, wrong-port, and cross-site opaque origins are covered by tests. Rejected origins are logged with Origin, Host, server port, and fetch-site metadata.
- Blocked — The browser's `Sec-Fetch-Site` value for the opaque-origin request has not yet been captured; the server must be restarted to load the guarded fallback.
- Next — Restart with `start-demo.bat` and retry the photo+CSV upload; if it still fails, inspect the logged fetch-site value before changing the origin policy.
- Done — Added the proposal-aligned hosted report path: Groq Qwen vision performs a bounded photo cross-check, while Groq GPT-OSS writes the English/Urdu narrative from deterministic facts and local vector-RAG passages. Python validates schema, source IDs, action, language, numeric leakage, and unsafe instructions, then falls back to the local report. Live English and Urdu submissions returned VLM evidence, AI-written explanations, RAG mode, and calculated loss; the dashboard keeps its original LTR theme while only Urdu report content is RTL. Full regression suite and browser smoke check passed.
- Blocked — Hosted VLM/LLM behavior depends on the configured Groq key and model availability; local mode remains the safe offline fallback. No customer interview evidence or new domain-shift image set has been added.
- Next — Record the demo and complete proposal evidence/write-up, including the classifier limitation and the VLM/LLM guardrail design.
- Done — Final local demo verification completed on 2026-11-26: `demo/panel_photo_dusty.jpg` + `demo/inverter_july_2025.csv` produced the guarded VLM cross-check, hosted English report, visible vector-RAG mode, and calculated PKR loss; the same submission with `language=ur` produced the Urdu RTL report. The complete suite passed 72/72 tests, and the dashboard was visually checked in Chrome.
- Next — Remaining work is evidence and presentation rather than core implementation: record the demo, capture classifier/domain-shift limitations, document the proposal-to-implementation mapping, and complete customer interviews/validation if required by the proposal.

- Done — Implemented downloadable PDF reports from the validated browser analysis. The report includes findings, recommendation, VLM cross-check, PKR loss and output tables, RAG sources, safety note, page numbering, and Urdu text shaping. The local sample download route passed automated coverage and the rendered PDF page was visually inspected.
- Blocked — PDF export is local-process scoped: links expire when the server restarts or after the bounded in-memory cache rotates. No persistent report archive was requested.
- Next — Finish the demo/write-up; optional future work remains thermal imaging, installer dashboard, and advanced monitoring.
- Done — Deepened the RAG/LLM report: expanded the approved maintenance passages, increased case retrieval to five sources with tag-aware ranking, added structured finding/importance/next-steps/urgency/escalation fields, and rendered the same sections in the browser and PDF. Validation now rejects weak urgency, malformed steps, unsupported source IDs, unsafe claims, numeric leakage, and language violations; deterministic local guidance produces the same richer shape when hosted generation is unavailable. Live dusty-panel English and Urdu demo submissions returned the new sections successfully; the full suite passes 74/74.
- Blocked — Retrieval remains a local hashed-vector index rather than a hosted embedding model; this keeps the app offline-capable but is still less semantically strong than a dedicated embedding service. The source pack is curated guidance, not a complete installer warranty database.
- Next — Use the richer report in the demo/write-up and, if time remains, add a scored report-faithfulness/relevance set for the new section-level claims.
- Done — Verified the complete downloader flow for all four demo classes: clean, dusty, bird droppings, and physical damage. Every case produced a rich hosted report and valid PDF. The physical-damage case correctly requires technician urgency `now`; hosted output that weakens that action or returns an empty escalation is rejected and replaced by deterministic guidance. Final suite: 76/76 tests passed.
- Blocked — The four checks use the bundled demo photos and the July inverter CSV, so they verify application behavior and report grounding, not real-world classifier accuracy on new sites.
- Next — Use the four generated reports in the final demo and write-up; no further core report work is currently required.

## 2026-11-29 (submission package)
- Done — Built `submission/`: 11-slide deck (`SolarSaathi_Presentation.pptx`), Word note on gen-AI requirements, architecture and security (`SolarSaathi_Requirements_Architecture_Security.docx`), and a timed demo script. Generated from `build_deck.js` / `build_doc.js` using pptxgenjs and docx installed outside the repo; every figure is taken from `experiments.md` and `eval/results/`.
- Blocked — No LibreOffice/Office on this machine, so slides and page count were not rendered; layout and the 4-page limit need a visual check in PowerPoint/Word. Walkthrough not yet recorded; hosted-model shots need the Groq env vars.
- Next — Open both files, fix any overflow, record the demo per `submission/DEMO_SCRIPT.md`.

## 2026-12-02 (submission polish)
- Done — Gave the deck a solar theme (sunrise/panel artwork, sun badges, numbered discs), rebuilt the architecture slide as a swim-lane flow, and added the same flow diagram as Figure 1 in the Word note (`submission/make_assets.py`, `make_diagram.py`). `submission/SolarSaathi_Presentation.pptx` is now the hand-edited copy from Google Slides (thermal row, hotspot line and "India" wording changed); `build_deck.js` still holds the pre-edit text.
- Blocked — Still no PowerPoint/LibreOffice here, so slides and the docx page layout were validated structurally but not visually checked. PDF export uses Windows-only font paths, so Urdu PDFs need a font path added before running on macOS.
- Next — Move the project to the MacBook (clone, copy `checkpoints/*.pt` and `.env`, install torch/ultralytics/opencv), then fix the macOS font path.
