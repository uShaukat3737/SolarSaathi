from io import BytesIO
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from PIL import Image


class ClassifierTest(unittest.TestCase):
    def test_checkpoint_predicts_one_of_four_labels_and_rejects_invalid_image(self):
        import torch
        from torchvision.models import resnet18

        from vision.classifier import LABELS, load_classifier

        torch.set_num_threads(1)
        with TemporaryDirectory() as directory:
            checkpoint = Path(directory) / "classifier.pt"
            torch.save(resnet18(num_classes=len(LABELS)).state_dict(), checkpoint)
            classifier = load_classifier(checkpoint)

            with self.assertRaisesRegex(ValueError, "valid image"):
                classifier.predict(BytesIO(b"not an image"))

            image = BytesIO()
            Image.new("RGB", (64, 64), "white").save(image, format="PNG")
            image.seek(0)
            prediction = classifier.predict(image)
            self.assertIn(prediction.label, LABELS)
            self.assertGreaterEqual(prediction.confidence, 0.25)
            self.assertLessEqual(prediction.confidence, 1)

    def test_gradcam_returns_a_png_overlay(self):
        import torch
        from torchvision.models import resnet18

        from vision.classifier import LABELS, load_classifier

        torch.set_num_threads(1)
        with TemporaryDirectory() as directory:
            checkpoint = Path(directory) / "classifier.pt"
            torch.save(resnet18(num_classes=len(LABELS)).state_dict(), checkpoint)
            classifier = load_classifier(checkpoint)
            image = BytesIO()
            Image.effect_noise((224, 224), 50).convert("RGB").save(image, format="PNG")
            image.seek(0)

            overlay = classifier.gradcam(image)

            self.assertTrue(overlay.startswith(b"\x89PNG\r\n"))
