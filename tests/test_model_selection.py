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

    def test_all_backbones_unfreeze_final_feature_stage_and_head(self):
        from vision.models import MODEL_NAMES, build_model
        from vision.train import configure_fine_tuning

        for name in MODEL_NAMES:
            model = build_model(name, num_classes=4, pretrained=False)
            modules = configure_fine_tuning(name, model)
            trainable = [parameter for parameter in model.parameters() if parameter.requires_grad]
            self.assertGreater(len(trainable), 0, name)
            self.assertGreater(len(trainable), sum(parameter.numel() for parameter in modules[-1].parameters()) // 1000, name)
            self.assertTrue(any(parameter.requires_grad for parameter in modules[0].parameters()), name)
