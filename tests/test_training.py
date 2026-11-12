import unittest
from unittest.mock import patch


class TrainingMetricsTest(unittest.TestCase):
    def test_metrics_include_unseen_classes_and_match_hand_calculation(self):
        import torch

        from vision.train import evaluate

        logits = torch.tensor([[1.0, 0, 0, 0], [0, 1.0, 0, 0], [0, 1.0, 0, 0]])
        truth = torch.tensor([0, 0, 1])

        metrics = evaluate(torch.nn.Identity(), [(logits, truth)])

        self.assertAlmostEqual(metrics["macro_f1"], 1 / 3)
        self.assertEqual(metrics["per_class"]["Bird droppings"]["recall"], 0.5)
        self.assertEqual(metrics["per_class"]["Physical damage"]["recall"], 0)
        self.assertEqual(metrics["confusion_matrix"][0], [1, 1, 0, 0])

    def test_explicit_cuda_request_fails_clearly_when_gpu_is_unavailable(self):
        from vision.train import resolve_device

        with patch("vision.train.torch.cuda.is_available", return_value=False):
            with self.assertRaisesRegex(ValueError, "GPU runtime"):
                resolve_device("cuda")
