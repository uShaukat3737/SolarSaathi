import unittest


class OutputGapEvaluationTest(unittest.TestCase):
    def test_synthetic_evaluation_meets_week_two_targets(self):
        from eval.output_gap_eval import run_evaluation

        report = run_evaluation(repetitions=20)
        cases = report["cases"]
        self.assertGreaterEqual(cases["soiling"]["detection_rate"], 0.9)
        self.assertGreaterEqual(cases["step"]["detection_rate"], 0.9)
        self.assertGreaterEqual(cases["uniform"]["detection_rate"], 0.9)
        self.assertEqual(cases["healthy"]["false_alarm_rate"], 0.0)
        self.assertEqual(cases["outage"]["false_alarm_rate"], 0.0)


if __name__ == "__main__":
    unittest.main()
