import unittest


class DemoScenarioTest(unittest.TestCase):
    def test_three_demo_scenarios_pass(self):
        from eval.demo_scenarios import build_demos

        demos = build_demos()
        self.assertEqual(set(demos), {"dusty_panel", "sudden_string_drop", "outage_ignored"})
        self.assertTrue(all(item["passed"] for item in demos.values()))
        self.assertEqual(len(demos["outage_ignored"]["outage_days"]), 2)


if __name__ == "__main__":
    unittest.main()
