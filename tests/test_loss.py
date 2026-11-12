from datetime import date
from decimal import Decimal
import unittest

from pvmodel.anomaly import Assessment, DailyOutput


class LossTest(unittest.TestCase):
    def test_monthly_loss_nets_surplus_excludes_outage_and_estimates_break_even(self):
        from pvmodel.loss import calculate_loss

        days = [DailyOutput(date(2025, 6, day), actual, 10, 1) for day, actual in ((1, 8), (2, 11), (3, 0))]
        assessment = Assessment("possible_soiling", (date(2025, 6, 3),), 2)
        result = calculate_loss(days, assessment, tariff=Decimal("25"), cleaning_cost=Decimal("50"))

        self.assertEqual(result.months["2025-06"].gap_kwh, Decimal("1"))
        self.assertEqual(result.total_pkr, Decimal("25"))
        self.assertEqual(result.action, "clean_in_days")
        self.assertEqual(result.days_to_clean, 2)
