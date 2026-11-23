import json
import unittest
from pathlib import Path


NOTEBOOK = Path(__file__).resolve().parents[1] / "notebooks" / "train_classifier.ipynb"


class DownloadedNotebookTest(unittest.TestCase):
    def test_declares_and_validates_detection_archive(self):
        notebook = json.loads(NOTEBOOK.read_text(encoding="utf-8"))
        code = "\n".join(
            "".join(cell.get("source", []))
            for cell in notebook["cells"]
            if cell["cell_type"] == "code"
        )
        self.assertIn('DETECTION_ZIP = DRIVE_PROJECT / "panel solar.v1i.coco.zip"', code)
        self.assertIn("DETECTION_ZIP.is_file()", code)
        self.assertIn("DETECTION_DIR", code)
        self.assertIn("[detection] ready:", code)
        self.assertIn('"ultralytics"', code)
        self.assertIn("train_yolo_detection", code)
        self.assertIn("efficientnet_v2_s", code)
        self.assertIn("mobilenet_v2", code)
        headings = "\n".join(
            "".join(cell.get("source", []))
            for cell in notebook["cells"]
            if cell["cell_type"] == "markdown"
        )
        self.assertIn("Reviewed pixel masks", headings)
        self.assertIn("Optional training runs", headings)
        self.assertIn("yolo_bbox2segment", code)
        self.assertIn("train_classifier_benchmarks(epochs=12)", code)
        self.assertIn("CROSS_SPLIT_DUPLICATES", code)
        self.assertIn("Skipping exact duplicate", code)
        self.assertIn("last.pt", code)
        self.assertIn("resume=resume_training", code)
