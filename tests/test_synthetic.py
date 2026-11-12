from datetime import date, timedelta
import unittest


class SyntheticOutputTest(unittest.TestCase):
    def test_generated_faults_and_outage_produce_the_expected_assessments(self):
        from pvmodel.anomaly import assess_pattern
        from pvmodel.synthetic import generate_output

        start = date(2025, 6, 1)
        expected = {start + timedelta(days=offset): 20.0 for offset in range(31)}
        cases = ("soiling", "step", "uniform", "outage", "healthy")
        assessments = [assess_pattern(generate_output(expected, case)) for case in cases]

        self.assertEqual([item.pattern for item in assessments], [
            "possible_soiling", "possible_step_drop", "possible_uniform_low", "no_pattern", "no_pattern",
        ])
        self.assertEqual(len(assessments[3].outage_days), 2)
