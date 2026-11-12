import unittest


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
