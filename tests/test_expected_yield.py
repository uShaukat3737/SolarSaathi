from datetime import date, datetime, timezone
import unittest


class ExpectedYieldTest(unittest.TestCase):
    def test_flat_panel_matches_noct_calculation_and_groups_in_pakistan_time(self):
        from pvmodel.expected_yield import PVProfile, WeatherHour, expected_daily_kwh

        with self.assertRaisesRegex(ValueError, "Tilt"):
            PVProfile(5, 33.7, 73.1, tilt=120)
        profile = PVProfile(5, 33.7, 73.1, tilt=0)
        daylight = WeatherHour(datetime(2025, 6, 1, 7, tzinfo=timezone.utc), 800, 750, 100, 25, 900)
        night = WeatherHour(datetime(2025, 6, 1, 19, tzinfo=timezone.utc), 0, 0, 0, 25, 0)

        energy = expected_daily_kwh(profile, [daylight, night])

        self.assertAlmostEqual(energy[date(2025, 6, 1)], 2.952)
        self.assertEqual(energy[date(2025, 6, 2)], 0)
