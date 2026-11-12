import json
from pathlib import Path
import unittest


class ColabNotebookTest(unittest.TestCase):
    def test_notebook_targets_gpu_and_keeps_held_out_evaluation_in_final_run(self):
        path = Path(__file__).resolve().parents[1] / "notebooks/train_classifier.ipynb"
        notebook = json.loads(path.read_text(encoding="utf-8"))
        self.assertEqual(notebook["metadata"]["accelerator"], "GPU")
        code = "\n".join("".join(cell["source"]) for cell in notebook["cells"] if cell["cell_type"] == "code")
        compile(code, str(path), "exec")
        self.assertIn('"--device", "cuda"', code)
        self.assertEqual(code.count('"--test"'), 1)
        self.assertIn('"--robust", "--test"', code)
        self.assertIn('/content/drive/MyDrive/', code)
        self.assertIn('files.download', code)
        self.assertIn('restore_session', code)
        self.assertIn('"--resume"', code)

    def test_notebook_uses_drive_archive_and_supports_private_git_pull(self):
        path = Path(__file__).resolve().parents[1] / "notebooks/train_classifier.ipynb"
        notebook = json.loads(path.read_text(encoding="utf-8"))
        cells = {cell["id"]: "".join(cell["source"]) for cell in notebook["cells"]}
        self.assertIn("/content/drive/MyDrive/solarSathi", cells["setup"])
        self.assertIn('DRIVE_PROJECT / "archive.zip"', cells["setup"])
        self.assertIn('userdata.get("SOLARSAATHI_GITHUB_TOKEN")', cells["checkout"])
        self.assertIn('"pull", "--ff-only"', cells["checkout"])
        self.assertIn('"clone", "--branch"', cells["checkout"])
