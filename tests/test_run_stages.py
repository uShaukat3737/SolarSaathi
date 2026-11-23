from pathlib import Path
from tempfile import TemporaryDirectory
import unittest


class RunStagesTest(unittest.TestCase):
    def test_skips_a_finished_stage(self):
        from vision.run_stages import stage_command

        with TemporaryDirectory() as directory:
            run_dir = Path(directory)
            (run_dir / "classifier.pt").write_bytes(b"x")
            (run_dir / "classifier.json").write_text("{}")
            self.assertIsNone(stage_command("classifier", run_dir, Path("data"), 8, device="cuda"))

    def test_resumes_when_epoch_state_exists_and_otherwise_starts_fresh(self):
        from vision.run_stages import stage_command

        with TemporaryDirectory() as directory:
            run_dir = Path(directory)
            fresh = stage_command("classifier-mobilenet_v2", run_dir, Path("data"), 12, device="cuda",
                                  extra=("--robust", "--test"), model_name="mobilenet_v2")
            self.assertNotIn("--resume", fresh)
            self.assertIn("mobilenet_v2", fresh)
            (run_dir / "classifier-mobilenet_v2.state.pt").write_bytes(b"x")
            resumed = stage_command("classifier-mobilenet_v2", run_dir, Path("data"), 12, device="cuda",
                                    extra=("--robust", "--test"), model_name="mobilenet_v2")
            self.assertIn("--resume", resumed)

    def test_log_lines_are_timestamped_and_appended(self):
        from vision.run_stages import append_log

        with TemporaryDirectory() as directory:
            log = Path(directory) / "stage.log"
            append_log(log, "first")
            append_log(log, "second")
            lines = log.read_text().splitlines()
            self.assertEqual(len(lines), 2)
            self.assertTrue(lines[0].endswith("first") and lines[1].endswith("second"))


if __name__ == "__main__":
    unittest.main()
