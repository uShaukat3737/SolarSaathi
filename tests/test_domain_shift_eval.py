import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from PIL import Image


class DomainShiftEvaluationTest(unittest.TestCase):
    def test_evaluates_manifest_and_records_license_provenance(self):
        from eval.domain_shift import run_evaluation

        with TemporaryDirectory() as directory:
            root = Path(directory)
            rows = []
            for index, label in enumerate(("Clean", "Dusty", "Physical damage", "Bird droppings")):
                image = root / f"{index}.png"
                Image.new("RGB", (224, 224), "white").save(image)
                rows.append({
                    "path": image.name,
                    "label": label,
                    "source_url": f"https://commons.wikimedia.org/wiki/File:{index}",
                    "license": "CC BY 4.0",
                    "license_url": "https://creativecommons.org/licenses/by/4.0/",
                })
            manifest = root / "manifest.json"
            manifest.write_text(json.dumps(rows), encoding="utf-8")

            report = run_evaluation(manifest, predictor=lambda path: type("Prediction", (), {"label": path.stem == "2" and "Physical damage" or "Clean", "confidence": 0.9})())

            self.assertEqual(report["status"], "complete")
            self.assertEqual(report["sample_size"], 4)
            self.assertIn("license", report["provenance"][0])
            self.assertIn("macro_f1", report)

    def test_rejects_unlicensed_or_unknown_labels(self):
        from eval.domain_shift import run_evaluation

        with TemporaryDirectory() as directory:
            root = Path(directory)
            manifest = root / "manifest.json"
            manifest.write_text(json.dumps([{
                "path": "missing.png",
                "label": "Unknown",
                "source_url": "https://example.com",
                "license": "Unknown",
                "license_url": "https://example.com/license",
            }]), encoding="utf-8")

            with self.assertRaisesRegex(ValueError, "Unknown label|Creative Commons"):
                run_evaluation(manifest, predictor=lambda path: None)


if __name__ == "__main__":
    unittest.main()
