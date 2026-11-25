import unittest


class VerifyTest(unittest.TestCase):
    def test_accepts_code_approved_numbers_and_rejects_tampering(self):
        from genai.verify import verify_numeric_faithfulness

        report = {"loss_pkr": "125.00", "months": {"2025-06": {"gap_kwh": "5", "loss_pkr": "125.00"}}, "recommendation": "Clean in 4 days."}
        verify_numeric_faithfulness(report, ["125.00", "5", 4])
        with self.assertRaisesRegex(ValueError, "not code-approved"):
            verify_numeric_faithfulness({**report, "loss_pkr": "999.00"}, ["125.00", "5", 4])


if __name__ == "__main__":
    unittest.main()
