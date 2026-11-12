from pathlib import Path
from tempfile import TemporaryDirectory
import unittest


class TrainingStateTest(unittest.TestCase):
    def test_restores_epoch_model_optimizer_and_rng_after_interruption(self):
        import torch

        from vision.training_state import restore_epoch, save_epoch

        with TemporaryDirectory() as directory:
            checkpoint = Path(directory) / "classifier.pt"
            model = torch.nn.Linear(2, 2)
            optimizer = torch.optim.AdamW(model.parameters(), lr=0.01)
            model(torch.ones((1, 2))).sum().backward()
            optimizer.step()
            best_model = {name: tensor.detach().clone() for name, tensor in model.state_dict().items()}
            history = [{"macro_f1": 0.5}]
            save_epoch(checkpoint, model, optimizer, history, best_model, robust=True)
            expected_random = torch.rand(2)

            replacement = torch.nn.Linear(2, 2)
            replacement_optimizer = torch.optim.AdamW(replacement.parameters(), lr=0.2)
            with self.assertRaisesRegex(ValueError, "augmentation"):
                restore_epoch(checkpoint, replacement, replacement_optimizer, robust=False)
            restored = restore_epoch(checkpoint, replacement, replacement_optimizer, robust=True)

            self.assertEqual(restored["history"], history)
            self.assertTrue(torch.equal(replacement.weight, best_model["weight"]))
            self.assertEqual(replacement_optimizer.param_groups[0]["lr"], 0.01)
            self.assertEqual(len(replacement_optimizer.state), 2)
            self.assertTrue(torch.equal(torch.rand(2), expected_random))
            self.assertTrue(torch.equal(torch.load(checkpoint, weights_only=True)["weight"], best_model["weight"]))
