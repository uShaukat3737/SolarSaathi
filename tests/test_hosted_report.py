import json
import unittest


class HostedReportTest(unittest.TestCase):
    def test_uses_structured_selection_and_rejects_insecure_provider_endpoint(self):
        from genai.hosted import HostedGuidance

        with self.assertRaisesRegex(ValueError, "HTTPS"):
            HostedGuidance("http://example.test", "llama", "placeholder")

        def reply(request):
            self.assertEqual(request.get_header("Authorization"), "Bearer placeholder")
            payload = json.loads(request.data)
            self.assertEqual(payload["response_format"], {"type": "json_object"})
            self.assertIn("select", payload["messages"][0]["content"].lower())
            return json.dumps({"choices": [{"message": {"content": '{"source_ids":["one","two"]}'}}]}).encode()

        guidance = HostedGuidance("https://example.test/chat", "llama", "placeholder", fetch=reply)
        self.assertEqual(guidance({"passages": []}), ["one", "two"])

    def test_report_writer_returns_structured_narrative(self):
        from genai.hosted import HostedReportWriter

        def reply(request):
            payload = json.loads(request.data)
            self.assertIn("allowed_action", payload["messages"][1]["content"])
            return json.dumps({"choices": [{"message": {"content": json.dumps({
                "source_ids": ["one", "two"], "action": "monitor",
                "finding": "The visible condition is not linked to a clear output issue.",
                "why_it_matters": "Continued records help reveal a sustained change.",
                "recommended_steps": ["Review the inverter record.", "Compare the next clear readings."],
                "urgency": "monitor",
                "escalation": "Contact the installer if the shortfall persists.",
                "summary": "The panel can be monitored.",
                "recommendation": "Continue monitoring.",
                "safety_note": "Do not work on electrical equipment yourself.",
            })}}]}).encode()

        writer = HostedReportWriter("https://example.test/chat", "llama", "placeholder", fetch=reply)
        result = writer({"allowed_action": "monitor", "passages": []})
        self.assertEqual(result.action, "monitor")
        self.assertEqual(result.source_ids, ("one", "two"))

    def test_vlm_parses_allowlisted_observation(self):
        from genai.vlm import HostedVLM

        def reply(request):
            payload = json.loads(request.data)
            self.assertEqual(payload["response_format"], {"type": "json_object"})
            self.assertIn("image_url", json.dumps(payload["messages"]))
            return json.dumps({"choices": [{"message": {"content": json.dumps({
                "panel_visible": True, "quality": "usable", "possible_condition": "dusty",
                "visible_observations": ["Possible surface deposits"], "agreement": "agrees",
                "limitations": ["Image cannot confirm electrical faults"],
            })}}]}).encode()

        vlm = HostedVLM("https://example.test/chat", "qwen/qwen3.8-27b", "placeholder", fetch=reply)
        result = vlm(b"\xff\xd8photo", "Dusty", ["dusty"])
        self.assertEqual(result.possible_condition, "dusty")
        self.assertEqual(result.agreement, "agrees")
