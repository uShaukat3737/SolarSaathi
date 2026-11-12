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
