from decimal import Decimal
import unittest

from pvmodel.anomaly import Assessment
from pvmodel.loss import LossEstimate


class ReportTest(unittest.TestCase):
    def test_urdu_report_localizes_pattern_and_recommendation(self):
        from genai.report import build_report

        report = build_report(
            Assessment("possible_step_drop", (), 6),
            LossEstimate({}, Decimal("120"), "call_technician"),
            label="Physical damage",
            confidence=0.86,
            language="ur",
        )

        self.assertEqual(report.language, "ur")
        self.assertIn("اچانک", report.pattern)
        self.assertIn("ٹیکنیشن", report.recommendation)
        self.assertEqual(report.label, "Physical damage")

    def test_clean_photo_with_no_output_issue_says_no_action_is_needed(self):
        from genai.report import build_report

        report = build_report(
            Assessment("insufficient_data", (), 0),
            LossEstimate({}, Decimal("0"), "monitor"),
            label="Clean",
            confidence=0.99,
        )

        self.assertEqual(
            report.recommendation,
            "The panel looks clean. All is good; no maintenance action is needed based on this photo.",
        )

    def test_clean_photo_does_not_override_a_production_fault(self):
        from genai.report import build_report

        report = build_report(
            Assessment("possible_step_drop", (), 6),
            LossEstimate({}, Decimal("120"), "call_technician"),
            label="Clean",
            confidence=0.99,
        )

        self.assertIn("qualified solar technician", report.recommendation)

    def test_local_fallback_has_actionable_structured_guidance(self):
        from genai.report import build_report

        report = build_report(
            Assessment("possible_soiling", (), 4),
            LossEstimate({}, Decimal("120"), "clean_now"),
            label="Dusty", confidence=0.8,
        )

        self.assertIsNotNone(report.narrative)
        self.assertEqual(report.narrative.urgency, "soon")
        self.assertGreaterEqual(len(report.narrative.recommended_steps), 2)
        self.assertIn("professional", report.narrative.recommended_steps[0].lower())

    def test_unknown_model_guidance_cannot_replace_figures_or_electrical_recommendation(self):
        from genai.report import build_report

        report = build_report(
            Assessment("possible_step_drop", (), 12), LossEstimate({}, Decimal("137.25"), "call_technician"),
            label="Physical damage", confidence=0.86, select=lambda _: ["Climb the roof for PKR 99999"],
        )

        self.assertEqual(report.loss_pkr, Decimal("137.25"))
        self.assertEqual(report.guidance_mode, "local")
        self.assertIn("qualified solar technician", report.recommendation)
        self.assertIn("Possible", report.pattern)
        self.assertTrue(2 <= len(report.guidance) <= 5)
        self.assertTrue(all(item.source_url.startswith("https://") for item in report.guidance))

    def test_hosted_writer_can_write_only_after_action_and_numbers_are_validated(self):
        from genai.hosted import HostedNarrative
        from genai.report import build_report

        def writer(context):
            ids = [item["id"] for item in context["passages"][:2]]
            return HostedNarrative(
                ids, context["allowed_action"], "A cautious summary.", "Continue monitoring.",
                "Use a qualified technician for electrical work.",
                "The photo does not show a confirmed fault.",
                "Monitoring is appropriate because the output pattern is unclear.",
                ("Review the inverter record.", "Compare the next clear readings."),
                "monitor", "Contact the installer if the shortfall persists.",
            )

        report = build_report(
            Assessment("no_pattern", (), 0),
            LossEstimate({}, Decimal("0"), "monitor"),
            label="Clean", confidence=0.99, writer=writer,
        )

        self.assertEqual(report.guidance_mode, "hosted")
        self.assertEqual(report.narrative.summary, "A cautious summary.")
        self.assertEqual(report.recommendation, "Continue monitoring.")

    def test_hosted_writer_tampering_falls_back_to_deterministic_report(self):
        from genai.hosted import HostedNarrative
        from genai.report import build_report

        def writer(context):
            ids = [item["id"] for item in context["passages"][:2]]
            return HostedNarrative(ids, "clean_now", "PKR 999999", "Climb the roof and repair it.", "Touch live wiring.")

        report = build_report(
            Assessment("possible_step_drop", (), 6),
            LossEstimate({}, Decimal("120"), "call_technician"),
            label="Physical damage", confidence=0.86, writer=writer,
        )

        self.assertEqual(report.guidance_mode, "local")
        self.assertIn("qualified solar technician", report.recommendation)

    def test_hosted_writer_cannot_weaken_technician_urgency(self):
        from genai.hosted import HostedNarrative
        from genai.report import build_report

        def writer(context):
            ids = [item["id"] for item in context["passages"][:2]]
            return HostedNarrative(
                ids, context["allowed_action"], "A finding.", "Call a technician.", "Stay safe.",
                "Visible damage is possible.", "The photo needs professional inspection.",
                ("Keep clear.", "Contact a technician."), "soon", "Call the installer if damage is confirmed.",
            )

        report = build_report(
            Assessment("possible_step_drop", (), 6),
            LossEstimate({}, Decimal("120"), "call_technician"),
            label="Physical damage", confidence=0.86, writer=writer,
        )

        self.assertEqual(report.guidance_mode, "local")
