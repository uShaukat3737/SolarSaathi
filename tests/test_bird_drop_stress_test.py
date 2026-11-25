import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from PIL import Image, ImageDraw


class BirdDropStressTest(unittest.TestCase):
    def test_reports_positive_recall_and_excludes_unannotated_and_duplicate_images(self):
        from eval.bird_drop_stress_test import run_evaluation

        with TemporaryDirectory() as directory:
            root = Path(directory)
            train = root / "train"
            train.mkdir()

            first = Image.new("RGB", (64, 64), "white")
            draw = ImageDraw.Draw(first)
            draw.rectangle((0, 0, 30, 63), fill="black")
            first.save(train / "a.png")
            first.save(train / "a-copy.png")

            second = Image.new("RGB", (64, 64), "white")
            draw = ImageDraw.Draw(second)
            draw.rectangle((0, 0, 63, 30), fill="black")
            second.save(train / "b.png")
            Image.new("RGB", (64, 64), "gray").save(train / "unannotated.png")

            coco = {
                "licenses": [{
                    "id": 1,
                    "name": "CC BY 4.0",
                    "url": "https://creativecommons.org/licenses/by/4.0/",
                }],
                "categories": [{"id": 1, "name": "birddrop"}],
                "images": [
                    {"id": 1, "file_name": "a.png", "license": 1},
                    {"id": 2, "file_name": "a-copy.png", "license": 1},
                    {"id": 3, "file_name": "b.png", "license": 1},
                    {"id": 4, "file_name": "unannotated.png", "license": 1},
                ],
                "annotations": [
                    {"id": 1, "image_id": 1, "category_id": 1},
                    {"id": 2, "image_id": 2, "category_id": 1},
                    {"id": 3, "image_id": 3, "category_id": 1},
                ],
            }
            (train / "_annotations.coco.json").write_text(json.dumps(coco), encoding="utf-8")

            def predictor(path):
                label = "Dusty" if path.name == "b.png" else "Bird droppings"
                return type("Prediction", (), {"label": label})()

            report = run_evaluation(root, predictor=predictor)

            self.assertEqual(report["sample_size"], 2)
            self.assertEqual(report["recall"], 0.5)
            self.assertEqual(report["dataset"]["annotated_positive_images"], 3)
            self.assertEqual(report["dataset"]["unannotated_images_excluded"], 1)
            self.assertEqual(report["dataset"]["duplicates_removed_by_phash"], 1)
            self.assertFalse(report["ready_for_reporting"])
            self.assertEqual(report["provenance"][0]["license"], "CC BY 4.0")


    def test_keeps_unrotated_source_instead_of_its_generated_rotation(self):
        from eval.bird_drop_stress_test import run_evaluation

        with TemporaryDirectory() as directory:
            root = Path(directory)
            train = root / "train"
            train.mkdir()
            image = Image.new("RGB", (64, 64), "white")
            ImageDraw.Draw(image).ellipse((20, 20, 42, 42), fill="black")
            image.save(train / "bd1_jpg.source.png")
            image.save(train / "rotated_12_3_bd1_jpg.variant.png")

            coco = {
                "licenses": [{
                    "id": 1,
                    "name": "CC BY 4.0",
                    "url": "https://creativecommons.org/licenses/by/4.0/",
                }],
                "categories": [{"id": 1, "name": "birddrop"}],
                "images": [
                    {"id": 1, "file_name": "bd1_jpg.source.png", "license": 1},
                    {"id": 2, "file_name": "rotated_12_3_bd1_jpg.variant.png", "license": 1},
                ],
                "annotations": [
                    {"id": 1, "image_id": 1, "category_id": 1},
                    {"id": 2, "image_id": 2, "category_id": 1},
                ],
            }
            (train / "_annotations.coco.json").write_text(json.dumps(coco), encoding="utf-8")

            report = run_evaluation(
                root,
                predictor=lambda path: type("Prediction", (), {"label": "Bird droppings"})(),
            )

            self.assertEqual(report["sample_size"], 1)
            self.assertEqual(report["dataset"]["derived_images_excluded"], 1)
            self.assertEqual(report["provenance"][0]["path"], "train/bd1_jpg.source.png")


if __name__ == "__main__":
    unittest.main()
