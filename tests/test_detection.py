from io import BytesIO
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
import unittest

from PIL import Image


def image_bytes():
    stream = BytesIO()
    Image.new("RGB", (100, 100), "white").save(stream, format="PNG")
    stream.seek(0)
    return stream


class DetectionTest(unittest.TestCase):
    def test_missing_checkpoint_is_reported(self):
        from vision.detection import load_detector

        with self.assertRaisesRegex(FileNotFoundError, "not found"):
            load_detector(Path("missing-yolo.pt"))

    def test_no_detections_returns_empty_summary(self):
        from vision.detection import Detector

        model = lambda _: [SimpleNamespace(boxes=None)]
        result = Detector(model).detect(image_bytes())

        self.assertIsNone(result.panel)
        self.assertEqual(result.defects, ())
        self.assertIsNone(result.affected_area_pct)

    def test_multiple_defects_report_area_against_panel(self):
        from vision.detection import Detector

        boxes = SimpleNamespace(
            xyxy=[[0, 0, 100, 100], [10, 10, 30, 30], [50, 50, 70, 80]],
            conf=[0.95, 0.80, 0.70],
            cls=[0, 1, 2],
        )
        result = SimpleNamespace(boxes=boxes, names={0: "panel", 1: "cracked", 2: "dusty"})
        summary = Detector(lambda _: [result]).detect(image_bytes())

        self.assertEqual(summary.panel.class_name, "panel")
        self.assertEqual([item.class_name for item in summary.defects], ["cracked", "dusty"])
        self.assertAlmostEqual(summary.affected_area_pct, 10.0)


if __name__ == "__main__":
    unittest.main()
