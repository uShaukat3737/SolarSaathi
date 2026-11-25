"""Build a leakage-resistant proxy grouped split from visual similarity.

The source dataset has no panel or owner IDs. This module therefore groups
highly similar images using frozen ImageNet ResNet embeddings and assigns whole
groups to splits. It is a proxy for panel grouping, not ground-truth metadata.
"""
from collections import Counter, defaultdict
import argparse
import json
from pathlib import Path
import random
from shutil import copyfile
from tempfile import TemporaryDirectory

from PIL import Image, ImageOps
import torch
import torch.nn.functional as F
from torchvision.models import ResNet18_Weights, resnet18

from vision.dataset_prep import IMAGE_SUFFIXES, LABELS

SPLITS = ("train", "val", "test")
SPLIT_FRACTIONS = {"train": 0.70, "val": 0.15, "test": 0.15}


def assign_group_splits(records: list[tuple[str, str, str]], *, seed: int = 42) -> dict[str, str]:
    """Assign complete groups to stratified splits deterministically.

    Records are ``(record_id, label, group_id)``. Groups are placed greedily
    against per-label and total-size targets, with a seeded stable tie-break.
    """
    if not records:
        raise ValueError("At least one image is required.")
    labels = sorted({label for _, label, _ in records})
    totals = Counter(label for _, label, _ in records)
    targets = {split: {label: totals[label] * SPLIT_FRACTIONS[split] for label in labels} for split in SPLITS}
    groups: dict[str, list[tuple[str, str]]] = defaultdict(list)
    for record_id, label, group_id in records:
        groups[group_id].append((record_id, label))
    rng = random.Random(seed)
    grouped = list(groups.items())
    rng.shuffle(grouped)
    grouped.sort(key=lambda item: (-len(item[1]), item[0]))
    current = {split: Counter() for split in SPLITS}
    assignment = {}
    for group_id, members in grouped:
        counts = Counter(label for _, label in members)
        scores = {}
        for split in SPLITS:
            label_ratio = sum(
                (current[split][label] + counts[label]) / max(targets[split][label], 1.0)
                for label in labels
            )
            size_ratio = (sum(current[split].values()) + len(members)) / max(
                sum(totals.values()) * SPLIT_FRACTIONS[split], 1.0
            )
            scores[split] = label_ratio + 0.25 * size_ratio
        chosen = min(SPLITS, key=lambda split: (scores[split], SPLITS.index(split)))
        for record_id, label in members:
            assignment[record_id] = chosen
            current[chosen][label] += 1
    return assignment


def _embedding_groups(paths: list[Path], *, threshold: float, batch_size: int) -> list[int]:
    if not 0.0 < threshold <= 1.0:
        raise ValueError("Embedding threshold must be between 0 and 1.")
    weights = ResNet18_Weights.DEFAULT
    model = resnet18(weights=weights)
    model.fc = torch.nn.Identity()
    model.eval()
    transform = weights.transforms()
    embeddings = []
    with torch.inference_mode():
        for start in range(0, len(paths), batch_size):
            images = []
            for path in paths[start:start + batch_size]:
                with Image.open(path) as image:
                    images.append(transform(ImageOps.exif_transpose(image).convert("RGB")))
            embeddings.append(F.normalize(model(torch.stack(images)), dim=1))
    matrix = torch.cat(embeddings)
    parent = list(range(len(paths)))

    def find(index):
        while parent[index] != index:
            parent[index] = parent[parent[index]]
            index = parent[index]
        return index

    def union(left, right):
        left, right = find(left), find(right)
        if left != right:
            parent[right] = left

    similarities = matrix @ matrix.T
    for left in range(len(paths)):
        for right in range(left):
            if float(similarities[left, right]) >= threshold:
                union(left, right)
    return [find(index) for index in range(len(paths))]


def build_grouped_dataset(source: Path, output: Path, report_path: Path, *, threshold: float = 0.95, seed: int = 42, batch_size: int = 32) -> dict:
    if output.exists() or output.is_symlink() or output.resolve().is_relative_to(source.resolve()):
        raise ValueError("Choose a new output folder outside the source dataset.")
    paths = sorted(path for path in source.glob("*/*/*") if path.is_file() and path.suffix.lower() in IMAGE_SUFFIXES)
    if not paths:
        raise ValueError("The source has no supported images.")
    labels = [path.parent.name for path in paths]
    if any(label not in LABELS.values() for label in labels):
        raise ValueError("The source must contain the four prepared classifier labels.")
    roots = _embedding_groups(paths, threshold=threshold, batch_size=batch_size)
    group_names = {root: f"visual-group-{number:04d}" for number, root in enumerate(sorted(set(roots)))}
    records = [(path.as_posix(), label, group_names[root]) for path, label, root in zip(paths, labels, roots)]
    split_for = assign_group_splits(records, seed=seed)
    counts = {split: Counter() for split in SPLITS}
    with TemporaryDirectory(dir=output.parent) as staging_dir:
        staged = Path(staging_dir) / output.name
        for path, label, _ in records:
            split = split_for[path]
            destination = staged / split / label / Path(path).name
            destination.parent.mkdir(parents=True, exist_ok=True)
            copyfile(path, destination)
            counts[split][label] += 1
        staged.rename(output)
    report = {
        "method": "ResNet18 ImageNet embedding connected components",
        "threshold": threshold,
        "seed": seed,
        "proxy_warning": "The source has no panel IDs; visual groups approximate same-panel views.",
        "group_count": len(set(roots)),
        "split_sizes": {split: sum(counts[split].values()) for split in SPLITS},
        "class_counts": {split: dict(counts[split]) for split in SPLITS},
    }
    report_path.parent.mkdir(parents=True, exist_ok=True)
    report_path.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    return report


def main() -> None:
    parser = argparse.ArgumentParser(description="Build a visual-grouped classifier split.")
    parser.add_argument("source", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("report", type=Path)
    parser.add_argument("--threshold", type=float, default=0.95)
    parser.add_argument("--seed", type=int, default=42)
    args = parser.parse_args()
    try:
        build_grouped_dataset(args.source, args.output, args.report, threshold=args.threshold, seed=args.seed)
    except (OSError, ValueError) as error:
        parser.error(str(error))


if __name__ == "__main__":
    main()
