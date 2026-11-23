"""Restartable local training runner.

Every stage is idempotent: finished stages are skipped and interrupted stages
resume from their last completed epoch, so after a power cut re-running the same
command continues where it stopped. All output is also appended to a log file.
"""
import argparse
from datetime import datetime, timezone
import os
from pathlib import Path
from subprocess import PIPE, STDOUT, Popen
import sys

from vision.models import MODEL_NAMES

BENCHMARK_EPOCHS = 12


def append_log(log: Path, message: str) -> None:
    line = f"[{datetime.now(timezone.utc).isoformat()}] {message}\n"
    with log.open("a", encoding="utf-8") as stream:
        stream.write(line)
        stream.flush()
        os.fsync(stream.fileno())


def stage_command(stage, run_dir: Path, data: Path, epochs: int, *, device: str, extra=(), model_name="resnet18"):
    checkpoint = run_dir / f"{stage}.pt"
    metrics = run_dir / f"{stage}.json"
    if checkpoint.is_file() and metrics.is_file():
        return None
    resume = ["--resume"] if checkpoint.with_suffix(".state.pt").is_file() else []
    return [
        sys.executable, "-u", "-m", "vision.train", str(data), str(checkpoint), str(metrics),
        "--device", device, "--epochs", str(epochs), "--model", model_name, *extra, *resume,
    ]


def run_stage(stage, run_dir: Path, data: Path, epochs: int, *, device: str, extra=(), model_name="resnet18") -> None:
    command = stage_command(stage, run_dir, data, epochs, device=device, extra=extra, model_name=model_name)
    log = run_dir / f"{stage}.log"
    if command is None:
        print(f"{stage} is already complete.", flush=True)
        return
    append_log(log, f"{stage} {'resumed' if '--resume' in command else 'started'}")
    with Popen(command, text=True, stdout=PIPE, stderr=STDOUT) as process:
        for line in process.stdout:
            print(line, end="", flush=True)
            append_log(log, line.rstrip("\n"))
        if process.wait():
            append_log(log, f"{stage} stopped with exit code {process.returncode}")
            raise RuntimeError(f"{stage} stopped. Run the same command again to resume. See {log}.")
    append_log(log, f"{stage} finished")


def main() -> None:
    parser = argparse.ArgumentParser(description="Run SolarSaathi classifier training so it can be restarted at any time.")
    parser.add_argument("plan", choices=("week1", "benchmarks"))
    parser.add_argument("--data", type=Path, default=Path("data/processed"))
    parser.add_argument("--run-dir", type=Path, default=Path("runs/week-1"))
    parser.add_argument("--device", choices=("cpu", "cuda"), default="cuda")
    parser.add_argument("--epochs", type=int, default=BENCHMARK_EPOCHS)
    parser.add_argument("--models", nargs="+", choices=MODEL_NAMES, default=list(MODEL_NAMES))
    args = parser.parse_args()
    args.run_dir.mkdir(parents=True, exist_ok=True)
    if args.plan == "week1":
        run_stage("baseline", args.run_dir, args.data, 5, device=args.device)
        run_stage("classifier", args.run_dir, args.data, 8, device=args.device, extra=("--robust", "--test"))
    else:
        for name in args.models:
            run_stage(f"classifier-{name}", args.run_dir, args.data, args.epochs,
                      device=args.device, extra=("--robust", "--test"), model_name=name)


if __name__ == "__main__":
    main()
