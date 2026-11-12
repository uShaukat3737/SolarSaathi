from datetime import date, timedelta
import unittest


class AnomalyTest(unittest.TestCase):
    def test_detects_step_drop_without_treating_outages_or_cloudy_days_as_faults(self):
        from pvmodel.anomaly import DailyOutput, assess_pattern

        start = date(2025, 6, 1)
        ratios = [1.0, 0.98, 0, 1.02, 0.68, 0.66, 0.67, 0.15, 0.68]
        days = [
            DailyOutput(start + timedelta(days=index), 20 * ratio, 20, 0.45 if index == 7 else 0.92)
            for index, ratio in enumerate(ratios)
        ]

        assessment = assess_pattern(days)

        self.assertEqual(assessment.pattern, "possible_step_drop")
        self.assertEqual(assessment.outage_days, (start + timedelta(days=2),))
        self.assertEqual(assessment.compared_days, 7)
        self.assertEqual(assess_pattern([days[2], days[7]]).pattern, "insufficient_data")
