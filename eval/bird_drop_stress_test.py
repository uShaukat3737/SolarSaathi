"""Evaluate bird-dropping recall on a labeled, single-class external dataset."""
import argparse
from collections import Counter
import json
from pathlib import Path
import re
from typing import Callable

import imagehash
from PIL import Image, ImageOps

from vision.dataset_dedup import find_cross_split_duplicates
from vision.dataset_prep import LABELS

CLASSIFIER_LABELS = tuple(sorted(LABELS.values()))
BIRD_DROP_LABEL = "Bird droppings"
SOURCE_URL = "https://universe.roboflow.com/birddropping/bird-droppings-area-on-panel"
LICENSED_SOURCE = "CC "
LICENSE_URL_DOMAIN = "creativecommons.org"
HASH_DISTANCE = 4


def _source_group(filename: str) -> str | None:
    # The export keeps the original bdNN stem in filenames for rotated variants.
    match = re.search(r"(?:^|_)(bd\d+)_jpg(?:\.|$)", Path(filename).name)
    return match.group(1) if match else None


def run_evaluation(
    dataset_root: Path,
    *,
    predictor: Callable[[Path], object],
    source_url: str = SOURCE_URL,
    max_hash_distance: int = HASH_DISTANCE,
) -> dict:
    dataset_root = Path(dataset_root)
    image_dir = dataset_root / "train"
    annotation_path = image_dir / "_annotations.coco.json"
    if not annotation_path.is_file():
        raise FileNotFoundError(f"COCO annotations not found: {annotation_path}")
    if not 0 <= max_hash_distance <= 64:
        raise ValueError("Hash distance must be between 0 and 64.")
    if not source_url.startswith("https://"):
        raise ValueError("The dataset source URL must use HTTPS.")

    coco = json.loads(annotation_path.read_text(encoding="utf-8"))
    categories = {category["id"]: category["name"] for category in coco.get("categories", [])}
    bird_category_ids = {
        category_id
        for category_id, name in categories.items()
        if str(name).strip().casefold().replace("_", "").replace("-", "").replace(" ", "")
        in {"birddrop", "birddropping", "birddroppings"}
    }
    if not bird_category_ids:
        raise ValueError("COCO annotations have no bird-dropping category.")

    images = coco.get("images", [])
    image_by_id = {image["id"]: image for image in images}
    if len(image_by_id) != len(images):
        raise ValueError("COCO image IDs must be unique.")

    positive_ids = set()
    for annotation in coco.get("annotations", []):
        image_id = annotation["image_id"]
        category_id = annotation["category_id"]
        if image_id not in image_by_id:
            raise ValueError(f"Annotation references unknown image ID: {image_id}")
        if category_id not in categories:
            raise ValueError(f"Annotation references unknown category ID: {category_id}")
        if category_id in bird_category_ids:
            positive_ids.add(image_id)
    if not positive_ids:
        raise ValueError("COCO annotations contain no bird-dropping-positive images.")

    licenses = {license_row["id"]: license_row for license_row in coco.get("licenses", [])}
    positive_rows = [image for image in images if image["id"] in positive_ids]
    source_groups = {}
    for image in positive_rows:
        filename = image.get("file_name")
        if not isinstance(filename, str) or not filename:
            raise ValueError("Every positive image needs a file_name.")
        group = _source_group(filename) or f"file:{filename}"
        source_groups.setdefault(group, []).append(image)

    selected_rows = []
    derived_images_excluded = 0
    for group, variants in source_groups.items():
        originals = [
            image for image in variants
            if not Path(image["file_name"]).name.startswith("rotated_")
        ]
        if len(originals) > 1:
            raise ValueError(f"Multiple unrotated source images found for group {group}.")
        selected_rows.append(originals[0] if originals else sorted(variants, key=lambda row: row["file_name"])[0])
        derived_images_excluded += len(variants) - 1

    hashes = {}
    image_paths = {}
    licenses_by_path = {}
    for image in positive_rows:
        filename = image["file_name"]
        image_path = (image_dir / filename).resolve()
        if not image_path.is_relative_to(image_dir.resolve()):
            raise ValueError(f"Image path escapes the dataset folder: {filename}")
        if not image_path.is_file():
            raise FileNotFoundError(f"COCO image not found: {image_path}")

        license_row = licenses.get(image.get("license"))
        if not license_row:
            raise ValueError(f"Image has no declared license: {filename}")
        license_name = str(license_row.get("name", ""))
        license_url = str(license_row.get("url", ""))
        if LICENSED_SOURCE not in license_name.upper() or LICENSE_URL_DOMAIN not in license_url.lower():
            raise ValueError(f"Image lacks a Creative Commons license: {filename}")
        licenses_by_path[Path(filename).as_posix()] = {
            "license": license_name,
            "license_url": license_url,
        }

    for image in selected_rows:
        filename = image["file_name"]
        image_path = (image_dir / filename).resolve()
        try:
            with Image.open(image_path) as source_image:
                image_hash = imagehash.phash(ImageOps.exif_transpose(source_image).convert("RGB"))
        except (OSError, ValueError, Image.DecompressionBombError) as error:
            raise ValueError(f"Could not read dataset image: {filename}") from error
        key = Path(filename).as_posix()
        hashes[key] = int(str(image_hash), 16)
        image_paths[key] = image_path

    duplicate_paths = find_cross_split_duplicates(
        {"train": hashes},
        max_distance=max_hash_distance,
        within_split=True,
    )
    unique_paths = [path for path in hashes if path not in duplicate_paths]
    predictions = Counter()
    provenance = []
    for relative_path in unique_paths:
        prediction = predictor(image_paths[relative_path])
        predicted_label = prediction.label
        if predicted_label not in CLASSIFIER_LABELS:
            raise ValueError(f"Predictor returned unknown label: {predicted_label}")
        predictions[predicted_label] += 1
        provenance.append({
            "path": f"train/{relative_path}",
            "source_url": source_url,
            **licenses_by_path[relative_path],
        })

    sample_size = len(unique_paths)
    correct = predictions[BIRD_DROP_LABEL]
    return {
        "status": "complete",
        "evaluation_type": "positive-only bird-dropping stress test",
        "sample_size": sample_size,
        "ready_for_reporting": False,
        "reportability_reason": "Visual review suggests the source photos share one rooftop installation; independent panels or sites cannot be confirmed.",
        "positive_class": BIRD_DROP_LABEL,
        "correct": correct,
        "recall": correct / sample_size if sample_size else 0.0,
        "predicted_label_counts": {
            label: predictions[label] for label in CLASSIFIER_LABELS
        },
        "dataset": {
            "source_url": source_url,
            "attribution": "Roboflow Universe project 'bird droppings area on Panel' (user: birddropping)",
            "version": "v5 (2024-04-10)",
            "license": "CC BY 4.0",
            "image_count": len(images),
            "annotated_positive_images": len(positive_ids),
            "unannotated_images_excluded": len(images) - len(positive_ids),
            "source_groups": len(source_groups),
            "source_group_method": "Roboflow filename stem",
            "derived_images_excluded": derived_images_excluded,
            "duplicates_removed_by_phash": len(duplicate_paths),
            "phash_max_distance": max_hash_distance,
        },
        "provenance": provenance,
        "limitations": [
            "This is a positive-only, single-class stress test; it does not measure four-class macro F1 or false positives.",
            "All images come from the source dataset's training partition, which was not used to train this classifier.",
            "Images show rooftop arrays and are not representative single-panel close-up inputs.",
            "Filename-based source grouping and perceptual-hash deduplication reduce repeated variants but do not guarantee distinct physical panels.",
            "This descriptive result is not a population estimate or a replacement for the held-out test evaluation.",
        ],
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Evaluate bird-dropping recall on the Roboflow v5 export.")
    parser.add_argument("dataset_root", type=Path)
    parser.add_argument("--checkpoint", type=Path, default=Path("checkpoints/classifier.pt"))
    parser.add_argument("--model", choices=("resnet18", "efficientnet_v2_s", "mobilenet_v2"), default="efficientnet_v2_s")
    parser.add_argument("--output", type=Path, default=Path("eval/results/bird_drop_stress_test.json"))
    args = parser.parse_args(argv)
    if not args.checkpoint.is_file():
        raise FileNotFoundError(f"Classifier checkpoint not found: {args.checkpoint}")

    from vision.classifier import load_classifier

    classifier = load_classifier(args.checkpoint, model_name=args.model)
    report = run_evaluation(
        args.dataset_root,
        predictor=lambda path: classifier.predict(path),
    )
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(report, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
