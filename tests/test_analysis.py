from datetime import date, datetime, timedelta, timezone
from decimal import Decimal
import unittest

from pvmodel.expected_yield import PVProfile, WeatherHour


class AnalysisTest(unittest.TestCase):
    def test_uses_complete_weather_days_and_reports_missing_weather_dates(self):
        from app.analysis import analyze_output

        first_day = date(2025, 6, 1)
        second_day = date(2025, 6, 2)
        start = datetime(2025, 5, 31, 19, tzinfo=timezone.utc)
        weather = [WeatherHour(start + timedelta(hours=index), 500, 0, 500, 25, 500) for index in range(25)]
        profile = PVProfile(1, 33.7, 73.1, tilt=0)
        actual = {first_day: 1, second_day: 20}

        analysis = analyze_output(actual, profile, weather, tariff=Decimal("20"), cleaning_cost=None)

        self.assertEqual(analysis.missing_weather_days, (second_day,))
        self.assertEqual(len(analysis.days), 1)
        self.assertAlmostEqual(analysis.days[0].expected_kwh, 9.225)
        self.assertEqual(round(analysis.report.loss_pkr, 2), Decimal("164.50"))
        self.assertEqual(analysis.assessment.pattern, "insufficient_data")
