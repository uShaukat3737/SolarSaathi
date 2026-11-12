from datetime import date
import unittest


class InverterCsvTest(unittest.TestCase):
    def test_sums_hourly_energy_in_local_days_and_rejects_ambiguous_rows(self):
        from pvmodel.inverter_csv import parse_inverter_csv

        header = "\ufeffDate Time,Energy (kWh)\n"
        rows = "2025-06-01T19:00:00Z,1.5\n2025-06-01T20:00:00Z,2\n2025-06-02T19:00:00Z,0\n"
        self.assertEqual(parse_inverter_csv(header + rows), {date(2025, 6, 2): 3.5, date(2025, 6, 3): 0})
        with self.assertRaisesRegex(ValueError, "duplicate timestamp"):
            parse_inverter_csv(header + rows + "2025-06-02T00:00:00+05:00,1\n")
        with self.assertRaisesRegex(ValueError, "non-negative"):
            parse_inverter_csv(header + "2025-06-01,NaN\n")
