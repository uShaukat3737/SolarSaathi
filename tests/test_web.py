from datetime import datetime, timedelta, timezone
from io import BytesIO
from types import SimpleNamespace
import unittest
from wsgiref.util import setup_testing_defaults

from PIL import Image

from pvmodel.expected_yield import WeatherHour


class WebTest(unittest.TestCase):
    def test_profile_photo_and_csv_return_a_safe_grounded_report(self):
        from app.web import create_app

        start = datetime(2025, 5, 31, 19, tzinfo=timezone.utc)
        hours = [WeatherHour(start + timedelta(hours=index), 500, 0, 500, 25, 500) for index in range(24)]
        application = create_app(
            weather=lambda *_: hours,
            predict=lambda _: SimpleNamespace(label="Physical damage", confidence=0.86),
        )
        fields = {"capacity": "1", "city": "<script>", "latitude": "33.7", "longitude": "73.1", "tilt": "0", "tariff": "20"}
        parts = [(f'--fixture\r\nContent-Disposition: form-data; name="{name}"\r\n\r\n{value}\r\n').encode() for name, value in fields.items()]
        photo = BytesIO()
        Image.effect_noise((224, 224), 50).convert("RGB").save(photo, format="PNG")
        photo_bytes = photo.getvalue()
        parts.extend([
            b'--fixture\r\nContent-Disposition: form-data; name="csv"; filename="output.csv"\r\n\r\ndate,kwh\n2025-06-01,1\n\r\n',
            b'--fixture\r\nContent-Disposition: form-data; name="photo"; filename="panel.png"\r\n\r\n' + photo_bytes + b'\r\n',
            b'--fixture--\r\n',
        ])
        body = b"".join(parts)
        environment = {}
        setup_testing_defaults(environment)
        environment.update(REQUEST_METHOD="POST", CONTENT_TYPE="multipart/form-data; boundary=fixture", CONTENT_LENGTH=str(len(body)))
        environment["wsgi.input"] = BytesIO(body)
        status = []

        response = b"".join(application(environment, lambda code, headers: status.append((code, dict(headers))))).decode()

        self.assertEqual(status[0][0], "200 OK")
        self.assertIn("frame-ancestors 'none'", status[0][1]["Content-Security-Policy"])
        self.assertIn("PKR 164.50", response)
        self.assertIn("qualified solar technician", response)
        self.assertIn("86.0%", response)
        self.assertIn("&lt;script&gt;", response)
        self.assertNotIn("<script>", response)

    def test_browser_script_is_served_for_profile_storage_and_chart(self):
        from app.web import create_app

        environment = {"PATH_INFO": "/static/dashboard.js"}
        setup_testing_defaults(environment)
        status = []
        script = b"".join(create_app()(environment, lambda code, headers: status.append((code, dict(headers)))))

        self.assertEqual(status[0][0], "200 OK")
        self.assertEqual(status[0][1]["Content-Type"], "text/javascript")
        self.assertIn(b"localStorage", script)
        self.assertIn(b"output-chart", script)

    def test_mobile_styles_keep_forms_actions_and_tables_usable(self):
        from app.web import create_app

        environment = {"PATH_INFO": "/static/dashboard.css"}
        setup_testing_defaults(environment)
        status = []
        styles = b"".join(create_app()(environment, lambda code, headers: status.append((code, dict(headers)))))

        self.assertEqual(status[0][0], "200 OK")
        self.assertIn(b"@media (max-width: 42rem)", styles)
        self.assertIn(b"@media (max-width: 26rem)", styles)
        self.assertIn(b".results > * { min-width: 0; }", styles)
        self.assertIn(b".actions button", styles)
        self.assertIn(b"width: 100%", styles)
