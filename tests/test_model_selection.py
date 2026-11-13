import unittest
from pathlib import Path


class ModelSelectionTest(unittest.TestCase):
    def test_training_module_exposes_three_classifier_backbones(self):
        source = Path("vision/train.py").read_text(encoding="utf-8")
        models = Path("vision/models.py").read_text(encoding="utf-8")
        self.assertIn("def build_model(", source)
        self.assertIn('"resnet18"', models)
        self.assertIn('"efficientnet_v2_s"', models)
        self.assertIn('"mobilenet_v2"', models)
        self.assertIn('parser.add_argument("--model"', source)
