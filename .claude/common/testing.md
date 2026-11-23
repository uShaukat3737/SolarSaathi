# Testing Approach

Tests use the standard-library `unittest` runner (no pytest). They use synthetic fixtures — hand-made hashes, tiny images, fixture CSVs, recorded NASA POWER payloads, mocked HTTP — so no dataset, GPU, network or trained checkpoint is needed.

```bash
python3 -B -m unittest discover -s tests -v
```

## Environment caveat

`test_classifier`, `test_dataset_prep`, `test_training`, `test_training_state` import `torch`/`PIL`. With bare system Python they error with `ModuleNotFoundError` (5 errors out of 22 as of 2026-11-23). Install `requirements.txt` plus torch/torchvision into a `.venv` to run them. Report these as environment errors, not regressions.

`tests/test_downloaded_training_notebook.py` reads the **live notebook at `~/Downloads/train_classifier (1).ipynb`**. It only passes on this Mac. Notebook tests check that cells contain required code (paths, logging, resume, duplicate quarantine, headings), since Colab itself can't run in CI.

---

## Rule: Red → Green → Review

1. Write one failing test that names the behaviour (`test: require ...`). Run it, confirm it fails for the right reason, commit.
2. Write the minimum implementation (`feat: ...`). Run the **full** suite, commit.
3. Review the diff before moving on.

Cover non-happy paths alongside the happy path: missing files/models, empty or malformed CSVs, outage days, partial weather days, unavailable GPU, interrupted training, duplicate images across splits, no detections.

## Rule: Validation vs test

Never select models, epochs or thresholds on the held-out test split. Record validation and test numbers separately in `.claude/common/experiments.md`.

## Rule: Log first-run failures

If something fails on first run (in Colab or locally), add it to `LOG.md` under Blocked/Done with the observed error and the fix. These feed the write-up's limitations section.
