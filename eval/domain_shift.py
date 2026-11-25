"""Evaluate the classifier on a documented domain-shift photo manifest."""
import argparse
import json
from pathlib import Path
from typing import Callable

from vision.dataset_prep import LABELS

CLASSIFIER_LABELS = tuple(sorted(LABELS.values()))
PRODUCTION_TEST_MACRO_F1 = 0.8376
GROUPED_TEST_MACRO_F1 = 0.8066


def _macro_f1(confusion: dict[str, dict[str, int]], labels: tuple[str, ...]) -> float:
    scores = []
    for label in labels:
        tp = confusion[label][label]
        fp = sum(confusion[actual][label] for actual in labels if actual != label)
        fn = sum(confusion[label][predicted] for predicted in labels if predicted != label)
        denominator = 2 * tp + fp + fn
        scores.append((2 * tp / denominator) if denominator else 0.0)
    return sum(scores) / len(labels)


def run_evaluation(
    manifest: Path,
    *,
    predictor: Callable[[Path], object],
) -> dict:
    manifest = Path(manifest)
    if not manifest.is_file():
        raise FileNotFoundError(f"Domain-shift manifest not found: {manifest}")
    rows = json.loads(manifest.read_text(encoding="utf-8"))
    if not isinstance(rows, list) or not rows:
        raise ValueError("The manifest must be a non-empty JSON list.")

    confusion = {actual: {predicted: 0 for predicted in CLASSIFIER_LABELS} for actual in CLASSIFIER_LABELS}
    provenance = []
    for row in rows:
        label = row.get("label")
        if label not in CLASSIFIER_LABELS:
            raise ValueError(f"Unknown label: {label}")
        license_name = str(row.get("license", ""))
        license_url = str(row.get("license_url", ""))
        source_url = str(row.get("source_url", ""))
        if "CC " not in license_name.upper() or "creativecommons.org" not in license_url.lower():
            raise ValueError("Every image needs a Creative Commons license and license URL.")
        if not source_url.startswith("https://"):
            raise ValueError("Every image needs an HTTPS source URL.")

        image_path = manifest.parent / row["path"]
        if not image_path.is_file():
            raise FileNotFoundError(f"Manifest image not found: {image_path}")
        prediction = predictor(image_path)
        predicted = prediction.label
        if predicted not in CLASSIFIER_LABELS:
            raise ValueError(f"Predictor returned unknown label: {predicted}")
        confusion[label][predicted] += 1
        provenance.append({
            "path": row["path"],
            "source_url": source_url,
            "license": license_name,
            "license_url": license_url,
        })

    per_class = {}
    for label in CLASSIFIER_LABELS:
        tp = confusion[label][label]
        fp = sum(confusion[actual][label] for actual in CLASSIFIER_LABELS if actual != label)
        fn = sum(confusion[label][predicted] for predicted in CLASSIFIER_LABELS if predicted != label)
        support = sum(confusion[label].values())
        per_class[label] = {
            "precision": tp / (tp + fp) if tp + fp else 0.0,
            "recall": tp / (tp + fn) if tp + fn else 0.0,
            "f1": (2 * tp / (2 * tp + fp + fn)) if 2 * tp + fp + fn else 0.0,
            "support": support,
        }

    macro_f1 = _macro_f1(confusion, CLASSIFIER_LABELS)
    correct = sum(confusion[label][label] for label in CLASSIFIER_LABELS)
    sample_size = len(rows)
    return {
        "status": "complete",
        "sample_size": sample_size,
        "ready_for_reporting": sample_size >= 20,
        "accuracy": correct / sample_size,
        "macro_f1": macro_f1,
        "drop_from_production_test": PRODUCTION_TEST_MACRO_F1 - macro_f1,
        "drop_from_grouped_test": GROUPED_TEST_MACRO_F1 - macro_f1,
        "per_class": per_class,
        "confusion": confusion,
        "provenance": provenance,
        "limitations": [
            "The manifest must contain close-up whole-panel RGB photos.",
            "Licenses and source URLs are recorded for every image.",
            "A 20-30 image CC sample is a small domain-shift estimate, not a robust benchmark.",
            "Consented local photos may be added under a separate manifest.",
        ],
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Evaluate classifier domain shift.")
    parser.add_argument("manifest", type=Path)
    parser.add_argument("--checkpoint", type=Path, default=Path("checkpoints/classifier.pt"))
    parser.add_argument("--model", choices=("resnet18", "efficientnet_v2_s", "mobilenet_v2"), default="efficientnet_v2_s")
    parser.add_argument("--output", type=Path, default=Path("eval/results/domain_shift_eval.json"))
    args = parser.parse_args(argv)
    if not args.checkpoint.is_file():
        raise FileNotFoundError(f"Classifier checkpoint not found: {args.checkpoint}")

    from vision.classifier import load_classifier

    classifier = load_classifier(args.checkpoint, model_name=args.model)

    def predictor(path: Path):
        with path.open("rb") as image:
            return classifier.predict(image)

    report = run_evaluation(args.manifest, predictor=predictor)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(report, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
