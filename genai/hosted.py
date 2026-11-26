import json
from typing import Callable
from urllib.parse import urlsplit
from urllib.request import HTTPRedirectHandler, Request, build_opener

TIMEOUT_SECONDS = 12
MAX_RESPONSE_BYTES = 32 * 1024
SYSTEM_PROMPT = (
    'Select two or three source IDs from the supplied maintenance passages for this case. '
    'Return a JSON object with a single field, "source_ids", containing the selected IDs in priority order. '
    'Use only supplied sources. Favor technician guidance for possible electrical problems. '
    'Return no prose, numbers, diagnoses, or instructions to access a roof.'
)


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, request, response, code, message, headers, newurl):
        return None


def fetch_completion(request: Request) -> bytes:
    with build_opener(NoRedirect()).open(request, timeout=TIMEOUT_SECONDS) as response:
        return response.read(MAX_RESPONSE_BYTES + 1)


class HostedGuidance:
    def __init__(self, endpoint: str, model: str, api_key: str, *, fetch: Callable[[Request], bytes] = fetch_completion):
        parsed = urlsplit(endpoint)
        if parsed.scheme != "https" or not parsed.hostname or parsed.username or parsed.fragment or parsed.query:
            raise ValueError("Configure an HTTPS chat-completions endpoint.")
        if not model or not api_key or "\r" in api_key or "\n" in api_key:
            raise ValueError("Configure the hosted report model and API key.")
        self.endpoint, self.model, self.api_key, self.fetch = endpoint, model, api_key, fetch

    def __call__(self, context: dict) -> list[str]:
        payload = {
            "model": self.model,
            "messages": [{"role": "system", "content": SYSTEM_PROMPT}, {"role": "user", "content": json.dumps(context)}],
            "response_format": {"type": "json_object"},
            "temperature": 0,
        }
        request = Request(self.endpoint, data=json.dumps(payload).encode(), headers={
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
            "User-Agent": "SolarSaathi/1.0",
        })
        data = self.fetch(request)
        if len(data) > MAX_RESPONSE_BYTES:
            raise ValueError("Hosted report response exceeded the limit.")
        try:
            content = json.loads(data)["choices"][0]["message"]["content"]
            ids = json.loads(content)["source_ids"]
        except (IndexError, KeyError, TypeError, ValueError) as error:
            raise ValueError("Hosted report response was invalid.") from error
        if not isinstance(ids, list) or not all(isinstance(id, str) for id in ids):
            raise ValueError("Hosted report response did not contain source IDs.")
        return ids
