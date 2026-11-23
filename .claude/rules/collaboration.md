# How the User Works on This Project

Learned from past Claude Code and Codex sessions. Follow these so the user doesn't have to repeat themselves.

## Development loop

- **TDD, then full auto.** "Write test, check it's red, write implementation, check it's green, review." Within an agreed milestone (e.g. "Week 1"), run that loop without stopping for confirmation and ask questions at the end.
- Commit each step separately: `test: <behaviour required>` then `feat: <behaviour delivered>` (see `git log`). Work on a feature branch, push to the private GitHub repo `uShaukat3737/SolarSaathi`.
- New dependencies still need explicit approval. Approved so far: Pillow, ImageHash, torch/torchvision (Colab + CPU inference), `ultralytics` (installed inside the notebook only).

## Colab instructions

The user runs the notebook **step by step, not Run all**, and pastes Colab output or tracebacks back into chat.

- Refer to cells exactly like this: **Code cell 5 of 18 — Detection data check**. List every cell to run, in order, and which to skip.
- When a cell breaks, give the **full replacement cell** to copy-paste, then say exactly which cells to rerun from there (don't make them rerun Setup unless the runtime restarted).
- Notebook code needs **comments and visible logging** (`print(f"[detection] ...", flush=True)`, `[yolo]`, etc.) so a failure names the step.
- Keep expensive jobs (YOLO, SAM, benchmarks) **commented out** in the "Optional training runs" cell so Run all never starts them.
- When the user pastes metrics, interpret them and give the next concrete action (extend? keep checkpoint? which number to report?).
- If you edit the notebook, keep both copies in mind: the live one is `~/Downloads/train_classifier (1).ipynb`, the repo copy is `notebooks/train_classifier.ipynb` (older — they have drifted).

## Data

- The user **cannot collect photos themselves** and has no time to. Data must be downloadable online.
- Re-read the proposal's input requirement (one close-up RGB phone photo of a panel) **before** recommending a dataset. Look at sample images first; a wasted 15 GB download (SPHERE) happened because of this.
- Check every new archive for overlap with what's already downloaded before calling it "new data".
- Large downloads go to Google Drive `MyDrive/solarSathi/` (note: some notebook cells use `solarSaathi` — check before assuming a path).

## Communication

- Casual, short messages; answer directly. Explain ML choices briefly when asked (e.g. why few epochs for a pretrained model).
- It's a uni project: lead with performance results; mention licensing/commercial caveats once, don't lecture.
- Give terminal or Colab commands ready to paste.
- The Mac is an M1 with 8 GB RAM and tight disk space — never suggest local training or local VLMs.
