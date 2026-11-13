import unittest
from pathlib import Path


class ModelSelectionTest(unittest.TestCase):
    def test_training_module_exposes_three_classifier_backbones(self):
        source = Path("vision/train.py").read_text(encoding="utf-8")
        self.assertIn("def build_model(", source)
        self.assertIn('"resnet18"', source)
        self.assertIn('"efficientnet_v2_s"', source)
        self.assertIn('"mobilenet_v2"', source)
        self.assertIn('parser.add_argument("--model"', source)
