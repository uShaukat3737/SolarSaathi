from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from PIL import Image


class DatasetPreparationTest(unittest.TestCase):
    def test_reports_dropped_classes_and_duplicates_without_mutating_source(self):
        from vision.dataset_prep import prepare_dataset

        with TemporaryDirectory() as directory:
            root = Path(directory)
            source = root / "raw"
            for relative in ("train/Clean/a.png", "test/Clean/b.png", "val/Snow-Covered/c.png"):
                path = source / relative
                path.parent.mkdir(parents=True, exist_ok=True)
                Image.new("RGB", (32, 32), "white").save(path)

            report = prepare_dataset(source, root / "processed")

            self.assertEqual(report["duplicates_removed"], 1)
            self.assertEqual(report["excluded_classes"], {"snow-covered": 1})
            self.assertEqual(report["split_sizes"], {"test": 1, "val": 0, "train": 0})
            self.assertTrue((root / "processed/test/Clean/b.png").is_file())
            self.assertTrue((source / "train/Clean/a.png").is_file())

    def test_collapses_exact_duplicates_within_the_same_split(self):
        from vision.dataset_prep import prepare_dataset

        with TemporaryDirectory() as directory:
            root = Path(directory)
            source = root / "raw"
            for split in ("train", "val", "test"):
                (source / split / "Clean").mkdir(parents=True)
            for name in ("a.png", "b.png"):
                Image.new("RGB", (32, 32), "white").save(source / "train/Clean" / name)

            report = prepare_dataset(source, root / "processed")

            self.assertEqual(report["duplicates_removed"], 1)
            self.assertEqual(report["split_sizes"]["train"], 1)
