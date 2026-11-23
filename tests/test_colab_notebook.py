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
        # final classifier run plus the backbone benchmark; the baseline never touches test
        self.assertEqual(code.count('"--test"'), 2)
        self.assertIn('train_stage("baseline", 5)', code)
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
        # colab renames cell ids on save, so find the checkout cell by its content
        checkout = next(source for source in cells.values() if "SOURCE_MODE" in source)
        self.assertIn('userdata.get("SOLARSAATHI_GITHUB_TOKEN")', checkout)
        self.assertIn('"pull", "--ff-only"', checkout)
        self.assertIn('"clone", "--branch"', checkout)
