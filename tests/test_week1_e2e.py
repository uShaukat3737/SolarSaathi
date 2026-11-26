from pathlib import Path
from io import BytesIO
from datetime import datetime, timedelta, timezone
from types import SimpleNamespace
import unittest

from pvmodel.expected_yield import WeatherHour


class WeekOneEndToEndTest(unittest.TestCase):
    def test_held_out_photo_and_inverter_csv_share_one_analysis_flow(self):
        from app.web import analyze_form
        root = Path(__file__).resolve().parents[1]
        photo = next((root / "data" / "processed" / "test" / "Clean").glob("*"))
        start = datetime(2025, 6, 1, 19, tzinfo=timezone.utc)
        weather = [
            WeatherHour(start + timedelta(hours=index), 500, 0, 500, 25, 500)
            for index in range(24 * 2)
        ]
        fields = {
            "city": "Islamabad", "capacity": "5", "panels": "", "latitude": "33.7",
            "longitude": "73.1", "tilt": "", "azimuth": "", "tariff": "35", "cleaning_cost": "",
        }
        csv = b"date,energy_kwh\n2025-06-02,22.4\n2025-06-03,21.8\n"

        analysis, sample = analyze_form(
            fields,
            {"photo": photo.read_bytes(), "csv": csv},
            lambda *_: weather,
            lambda _: SimpleNamespace(label="Clean", confidence=0.9),
            None,
            None,
        )

        self.assertFalse(sample)
        self.assertEqual(len(analysis.days), 2)
        self.assertEqual(analysis.report.label, "Clean")
        self.assertGreaterEqual(sum(month.loss_pkr for month in analysis.loss.months.values()), 0)


if __name__ == "__main__":
    unittest.main()
