from contextlib import redirect_stdout
from io import StringIO
import json
import unittest


class CliTest(unittest.TestCase):
    def test_sample_report_runs_without_network_or_a_classifier_checkpoint(self):
        from app.__main__ import main

        output = StringIO()
        with redirect_stdout(output):
            self.assertEqual(main(["report", "--sample"]), 0)
        report = json.loads(output.getvalue())

        self.assertTrue(report["sample"])
        self.assertEqual(report["pattern"], "Possible gradual soiling")
        self.assertGreater(float(report["loss_pkr"]), 0)
        self.assertEqual(len(report["sources"]), 3)
