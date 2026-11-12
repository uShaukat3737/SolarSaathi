from datetime import date
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import Mock


class NasaPowerTest(unittest.TestCase):
    def test_skips_fill_values_and_recovers_from_a_damaged_cache(self):
        from pvmodel.nasa_power import NasaPowerClient, PARAMETERS

        payload = {"properties": {"parameter": {
            key: {"2025060107": 25 if key == "T2M" else 100, "2025060108": -999}
            for key in PARAMETERS
        }}}
        fetch = Mock(return_value=json.dumps(payload).encode())
        with TemporaryDirectory() as directory:
            cache = Path(directory)
            client = NasaPowerClient("https://example.test/hourly", cache, fetch=fetch)
            arguments = (33.7, 73.1, date(2025, 6, 1), date(2025, 6, 1))
            result = client.weather_hours(*arguments)
            self.assertEqual(len(result), 1)
            self.assertEqual(result[0].ambient_c, 25)
            self.assertIn("time-standard=UTC", fetch.call_args.args[0])
            self.assertEqual(client.weather_hours(*arguments), result)
            self.assertEqual(fetch.call_count, 1)
            next(cache.glob("*.json")).write_text("invalid json")
            self.assertEqual(client.weather_hours(*arguments), result)
            self.assertEqual(fetch.call_count, 2)
