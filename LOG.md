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
