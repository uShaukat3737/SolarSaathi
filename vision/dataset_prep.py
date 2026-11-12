import argparse
from collections import Counter
import json
from pathlib import Path
from shutil import copyfile
from tempfile import TemporaryDirectory

import imagehash
from PIL import Image, ImageOps, UnidentifiedImageError

from vision.dataset_dedup import SPLIT_PRIORITY, find_cross_split_duplicates

LABELS = {
    "bird-drop": "Bird droppings",
    "clean": "Clean",
    "dusty": "Dusty",
    "physical-damage": "Physical damage",
}
EXCLUDED_CLASSES = {"electrical-damage", "snow-covered"}
IMAGE_SUFFIXES = {".jpg", ".jpeg", ".png", ".webp"}
DEFAULT_HASH_DISTANCE = 4


def scan_split(split_path: Path, excluded: Counter, unreadable: list[str]) -> dict[str, int]:
    hashes = {}
    for class_path in sorted(split_path.iterdir()):
        if not class_path.is_dir() or class_path.is_symlink():
            continue
        label = class_path.name.casefold()
        for image_path in sorted(class_path.iterdir()):
            if not image_path.is_file() or image_path.is_symlink() or image_path.suffix.lower() not in IMAGE_SUFFIXES:
                continue
            relative = image_path.relative_to(split_path.parent).as_posix()
            if label in EXCLUDED_CLASSES:
                excluded[label] += 1
                continue
            if label not in LABELS:
                raise ValueError(f"Unknown dataset class: {class_path.name}")
            try:
                with Image.open(image_path) as image:
                    hashes[relative] = int(str(imagehash.phash(ImageOps.exif_transpose(image))), 16)
            except (UnidentifiedImageError, OSError, Image.DecompressionBombError):
                unreadable.append(relative)
    return hashes


def prepare_dataset(source: Path, output: Path, *, max_distance: int = DEFAULT_HASH_DISTANCE) -> dict:
    if not 0 <= max_distance <= 64:
        raise ValueError("Hash distance must be between 0 and 64.")
    if output.exists() or output.is_symlink() or output.resolve().is_relative_to(source.resolve()):
        raise ValueError("Choose a new output folder outside the source dataset.")
    if any(not (source / split).is_dir() or (source / split).is_symlink() for split in SPLIT_PRIORITY):
        raise ValueError("The source must contain test, val, and train folders.")

    excluded: Counter = Counter()
    unreadable: list[str] = []
    hashes = {split: scan_split(source / split, excluded, unreadable) for split in SPLIT_PRIORITY}
    duplicates = find_cross_split_duplicates(hashes, max_distance=max_distance, within_split=True)
    output.parent.mkdir(parents=True, exist_ok=True)
    counts = {split: dict.fromkeys(LABELS.values(), 0) for split in SPLIT_PRIORITY}
    with TemporaryDirectory(dir=output.parent) as staging:
        staged = Path(staging) / "processed"
        for split, split_hashes in hashes.items():
            (staged / split).mkdir(parents=True)
            for relative in split_hashes.keys() - duplicates:
                source_path = Path(relative)
                label = LABELS[source_path.parent.name.casefold()]
                destination = staged / split / label / source_path.name
                destination.parent.mkdir(exist_ok=True)
                copyfile(source / relative, destination)
                counts[split][label] += 1
        staged.rename(output)

    return {
        "hash_distance": max_distance,
        "duplicates_removed": len(duplicates),
        "excluded_classes": dict(excluded),
        "unreadable_images": unreadable,
        "split_sizes": {split: sum(by_class.values()) for split, by_class in counts.items()},
        "class_counts": counts,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Prepare labelled PV panel images for training.")
    parser.add_argument("source", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("report", type=Path)
    parser.add_argument("--max-distance", type=int, default=DEFAULT_HASH_DISTANCE)
    args = parser.parse_args()
    if args.report.resolve().is_relative_to(args.source.resolve()) or args.report.exists():
        parser.error("Choose a new report file outside the source dataset.")
    try:
        report = prepare_dataset(args.source, args.output, max_distance=args.max_distance)
        args.report.parent.mkdir(parents=True, exist_ok=True)
        with args.report.open("x", encoding="utf-8") as stream:
            json.dump(report, stream, indent=2)
            stream.write("\n")
    except (OSError, ValueError) as error:
        parser.error(str(error))


if __name__ == "__main__":
    main()
