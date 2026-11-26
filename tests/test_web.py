from datetime import datetime, timedelta, timezone
from decimal import Decimal
from io import BytesIO
from types import SimpleNamespace
import unittest
from wsgiref.util import setup_testing_defaults

from PIL import Image, ImageDraw

from pvmodel.expected_yield import WeatherHour


class WebTest(unittest.TestCase):
    def test_urdu_report_is_rtl_and_has_language_selector(self):
        from app.analysis import summarize
        from app.views import render_page

        analysis = summarize(
            [], tariff=Decimal("35"), cleaning_cost=None,
            prediction=SimpleNamespace(label="Dusty", confidence=0.8), language="ur",
        )
        html = render_page({"language": "ur", "city": "Islamabad", "capacity": "5", "panels": "", "latitude": "33.7", "longitude": "73.1", "tilt": "", "azimuth": "", "tariff": "", "cleaning_cost": ""}, analysis, sample=False, error="")

        self.assertIn('<html lang="en" dir="ltr">', html)
        self.assertIn('<section class="card report urdu-report" lang="ur" dir="rtl"', html)
        self.assertIn('name="language"', html)
        self.assertIn("نگرانی جاری رکھیں", html)

    def test_report_identifies_local_vector_rag(self):
        from app.analysis import summarize
        from app.views import render_page

        analysis = summarize([], tariff=Decimal("35"), cleaning_cost=None)
        html = render_page({"language": "en", "city": "Islamabad", "capacity": "5", "panels": "", "latitude": "33.7", "longitude": "73.1", "tilt": "", "azimuth": "", "tariff": "", "cleaning_cost": ""}, analysis, sample=False, error="")

        self.assertIn("local SQLite vector knowledge base", html)

    def test_photo_only_does_not_inject_demo_meter_readings(self):
        from app.web import DEFAULTS, analyze_form

        start = datetime(2025, 5, 31, 19, tzinfo=timezone.utc)
        hours = [
            WeatherHour(start + timedelta(hours=index), 500, 0, 500, 25, 500)
            for index in range(24 * 30)
        ]
        fields = {
            "capacity": "5", "latitude": "33.7", "longitude": "73.1",
            "tilt": "", "azimuth": "", "tariff": "35", "cleaning_cost": "",
        }

        image = BytesIO()
        panel = Image.new("RGB", (448, 448), (20, 38, 58))
        draw = ImageDraw.Draw(panel)
        for coordinate in range(0, 449, 56):
            draw.line((coordinate, 0, coordinate, 448), fill=(190, 200, 205), width=3)
            draw.line((0, coordinate, 448, coordinate), fill=(190, 200, 205), width=3)
        panel.save(image, format="PNG")
        analysis, sample = analyze_form(
            fields, {"photo": image.getvalue()}, lambda *_: hours,
            lambda _: SimpleNamespace(label="Clean", confidence=0.9), None, None,
        )

        self.assertFalse(sample)
        self.assertFalse(analysis.demo_csv_used)
        self.assertEqual(analysis.days, [])
        self.assertEqual(analysis.report.label, "Clean")
        from app.views import render_page
        html = render_page({**DEFAULTS, **fields}, analysis, sample=False, error="")
        self.assertIn("No inverter readings were uploaded", html)

    def test_uploaded_csv_extends_saved_history_by_date(self):
        import json
        from app.web import analyze_form

        start = datetime(2025, 5, 31, 19, tzinfo=timezone.utc)
        hours = [
            WeatherHour(start + timedelta(hours=index), 500, 0, 500, 25, 500)
            for index in range(24 * 2)
        ]
        fields = {
            "capacity": "5", "latitude": "33.7", "longitude": "73.1",
            "tilt": "", "azimuth": "", "tariff": "35", "cleaning_cost": "",
        }
        history = json.dumps(["date,kwh\n2025-06-01,10\n"]).encode()
        uploaded = b"date,kwh\n2025-06-02,12\n"

        analysis, sample = analyze_form(
            fields, {"history_csv": history, "csv": uploaded},
            lambda *_: hours, None, None, None,
        )

        self.assertFalse(sample)
        self.assertTrue(analysis.history_csv_used)
        self.assertFalse(analysis.demo_csv_used)
        self.assertEqual([row.actual_kwh for row in analysis.days], [10.0, 12.0])

    def test_long_saved_history_is_fetched_in_weather_chunks(self):
        import json
        from app.web import analyze_form

        fields = {
            "capacity": "5", "latitude": "33.7", "longitude": "73.1",
            "tilt": "", "azimuth": "", "tariff": "35", "cleaning_cost": "",
        }
        june = "date,kwh\n" + "\n".join(
            f"2025-06-{day:02d},10" for day in range(1, 31)
        ) + "\n"
        july = "date,kwh\n" + "\n".join(
            f"2025-07-{day:02d},10" for day in range(1, 32)
        ) + "\n"
        august = "date,kwh\n" + "\n".join(
            f"2025-08-{day:02d},10" for day in range(1, 32)
        ) + "\n"
        calls = []

        def weather(latitude, longitude, start, end):
            calls.append((start, end))
            return []

        analysis, sample = analyze_form(
            fields, {"history_csv": json.dumps([june, july, august]).encode()},
            weather, None, None, None,
        )

        self.assertFalse(sample)
        self.assertEqual(analysis.days, [])
        self.assertGreaterEqual(len(calls), 2)
        self.assertTrue(all((end - start).days < 62 for start, end in calls))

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
        panel = Image.new("RGB", (448, 448), (20, 38, 58))
        draw = ImageDraw.Draw(panel)
        for coordinate in range(0, 449, 56):
            draw.line((coordinate, 0, coordinate, 448), fill=(190, 200, 205), width=3)
            draw.line((0, coordinate, 448, coordinate), fill=(190, 200, 205), width=3)
        panel.save(photo, format="PNG")
        photo_bytes = photo.getvalue()
        parts.extend([
            b'--fixture\r\nContent-Disposition: form-data; name="csv"; filename="output.csv"\r\n\r\ndate,kwh\n2025-06-01,1\n\r\n',
            b'--fixture\r\nContent-Disposition: form-data; name="photo"; filename="panel.png"\r\n\r\n' + photo_bytes + b'\r\n',
            b'--fixture--\r\n',
        ])
        body = b"".join(parts)
        environment = {}
        setup_testing_defaults(environment)
        environment.update(
            REQUEST_METHOD="POST",
            CONTENT_TYPE="multipart/form-data; boundary=fixture",
            CONTENT_LENGTH=str(len(body)),
            HTTP_HOST="127.0.0.1",
            HTTP_ORIGIN="https://localhost:8765",
            SERVER_PORT="8765",
        )
        environment["wsgi.input"] = BytesIO(body)
        status = []

        response = b"".join(application(environment, lambda code, headers: status.append((code, dict(headers))))).decode()

        self.assertEqual(status[0][0], "200 OK")
        self.assertIn("frame-ancestors 'none'", status[0][1]["Content-Security-Policy"])
        self.assertIn("img-src 'self' data:", status[0][1]["Content-Security-Policy"])
        self.assertIn("PKR 164.50", response)
        self.assertIn("qualified solar technician", response)
        self.assertIn("86.0%", response)
        self.assertIn("&lt;script&gt;", response)
        self.assertNotIn("<script>", response)

    def test_rejects_non_local_or_insecure_upload_origins(self):
        from app.web import create_app

        payload = b'--fixture\r\nContent-Disposition: form-data; name="mode"\r\n\r\nsample\r\n--fixture--\r\n'
        for origin in (
            "https://attacker.example:8765",
            "https://localhost:8443",
            "http://localhost:8765",
            "null",
        ):
            with self.subTest(origin=origin):
                environment = {}
                setup_testing_defaults(environment)
                environment.update(
                    REQUEST_METHOD="POST",
                    CONTENT_TYPE="multipart/form-data; boundary=fixture",
                    CONTENT_LENGTH=str(len(payload)),
                    HTTP_HOST="127.0.0.1",
                    HTTP_ORIGIN=origin,
                    HTTP_SEC_FETCH_SITE="cross-site",
                    SERVER_PORT="8765",
                )
                environment["wsgi.input"] = BytesIO(payload)
                status = []

                response = b"".join(
                    create_app()(environment, lambda code, headers: status.append(code))
                ).decode()

                self.assertEqual(status[0], "400 Bad Request")
                self.assertIn("Open the app directly before submitting a file.", response)

    def test_accepts_null_origin_only_with_same_origin_fetch_metadata(self):
        from app.web import create_app

        payload = b'--fixture\r\nContent-Disposition: form-data; name="mode"\r\n\r\nsample\r\n--fixture--\r\n'
        environment = {}
        setup_testing_defaults(environment)
        environment.update(
            REQUEST_METHOD="POST",
            CONTENT_TYPE="multipart/form-data; boundary=fixture",
            CONTENT_LENGTH=str(len(payload)),
            HTTP_HOST="localhost:8765",
            HTTP_ORIGIN="null",
            HTTP_SEC_FETCH_SITE="same-origin",
            SERVER_PORT="8765",
        )
        environment["wsgi.input"] = BytesIO(payload)
        status = []

        response = b"".join(
            create_app()(environment, lambda code, headers: status.append(code))
        ).decode()

        self.assertEqual(status[0], "200 OK")
        self.assertIn("Sample report using simulated inverter readings", response)

    def test_rejects_noise_before_calling_classifier_or_detector(self):
        from app.web import analyze_form

        image = BytesIO()
        Image.effect_noise((224, 224), 30).convert("RGB").save(image, format="PNG")
        calls = []

        def predict(_):
            calls.append("classifier")

        class FakeDetector:
            def detect(self, _):
                calls.append("detector")

        fields = {
            "capacity": "5", "latitude": "33.7", "longitude": "73.1",
            "tilt": "", "azimuth": "", "tariff": "", "cleaning_cost": "",
        }

        with self.assertRaisesRegex(ValueError, "could not identify a solar panel"):
            analyze_form(fields, {"photo": image.getvalue()}, None, predict, FakeDetector(), None)

        self.assertEqual(calls, [])

    def test_detector_miss_keeps_inverter_analysis_available(self):
        from app.web import analyze_form
        from vision.detection import DetectionSummary

        image = BytesIO()
        panel = Image.new("RGB", (448, 448), (20, 38, 58))
        draw = ImageDraw.Draw(panel)
        for coordinate in range(0, 449, 56):
            draw.line((coordinate, 0, coordinate, 448), fill=(190, 200, 205), width=3)
            draw.line((0, coordinate, 448, coordinate), fill=(190, 200, 205), width=3)
        panel.save(image, format="PNG")
        calls = []

        def predict(_):
            calls.append("classifier")
            return SimpleNamespace(label="Clean", confidence=0.9)

        class FakeDetector:
            def detect(self, _):
                calls.append("detector")
                return DetectionSummary(None, (), None)

        fields = {
            "capacity": "5", "latitude": "33.7", "longitude": "73.1",
            "tilt": "", "azimuth": "", "tariff": "", "cleaning_cost": "",
        }

        start = datetime(2025, 5, 31, 19, tzinfo=timezone.utc)
        hours = [
            WeatherHour(start + timedelta(hours=index), 500, 0, 500, 25, 500)
            for index in range(24 * 30)
        ]
        analysis, sample = analyze_form(
            fields, {"photo": image.getvalue()}, lambda *_: hours, predict, FakeDetector(), None
        )

        self.assertFalse(sample)
        self.assertEqual(calls, ["detector"])
        self.assertEqual(analysis.days, [])
        self.assertIsNone(analysis.report.label)

    def test_photo_defect_area_is_linked_cautiously_to_inverter_loss(self):
        from app.analysis import summarize
        from app.views import PROFILE_FIELDS, render_page
        from pvmodel.synthetic import generate_output
        from vision.detection import DetectionBox, DetectionSummary

        start = datetime(2025, 6, 1, tzinfo=timezone.utc).date()
        expected = {start + timedelta(days=index): 20.0 for index in range(31)}
        detection = DetectionSummary(
            DetectionBox("panel", 0.95, 0, 0, 100, 100),
            (DetectionBox("bird_drop", 0.82, 10, 10, 50, 60),),
            20.0,
            b"\xff\xd8test-overlay",
        )
        analysis = summarize(
            generate_output(expected, "soiling"),
            tariff=Decimal("35"),
            cleaning_cost=None,
            prediction=SimpleNamespace(label="Bird droppings", confidence=0.9, gradcam_png=b"fake-image"),
            detection=detection,
        )

        html = render_page({name: "" for name, *_ in PROFILE_FIELDS}, analysis, sample=False, error="")

        self.assertIn("does not show the full extent of dust or damage", html)
        self.assertIn("data:image/jpeg;base64,", html)
        self.assertIn("Possible bird droppings", html)
        self.assertIn("20.0% of the panel area", html)
        self.assertIn("possible gradual soiling", html.lower())
        self.assertIn("cannot confirm", html.lower())
        self.assertIn("does not mean", html.lower())
        visuals_start = html.index('<details class="photo-visuals">')
        visuals_end = html.index("</details>", visuals_start)
        visuals = html[visuals_start:visuals_end]
        self.assertIn("<summary>Photo visualizations</summary>", visuals)
        self.assertNotIn("<details class=\"photo-visuals\" open>", visuals)
        self.assertIn("data:image/jpeg;base64,", visuals)
        self.assertIn("data:image/png;base64,", visuals)
        self.assertNotIn("data:image/jpeg;base64,", html[:visuals_start])
        self.assertNotIn("data:image/png;base64,", html[:visuals_start])

    def test_disagreeing_photo_models_hide_detector_boxes(self):
        from app.analysis import summarize
        from app.views import PROFILE_FIELDS, render_page
        from pvmodel.synthetic import generate_output
        from vision.detection import DetectionBox, DetectionSummary

        start = datetime(2025, 6, 1, tzinfo=timezone.utc).date()
        expected = {start + timedelta(days=index): 20.0 for index in range(31)}
        analysis = summarize(
            generate_output(expected, "soiling"),
            tariff=Decimal("35"),
            cleaning_cost=None,
            prediction=SimpleNamespace(label="Bird droppings", confidence=0.9),
            detection=DetectionSummary(
                DetectionBox("panel", 0.95, 0, 0, 100, 100),
                (DetectionBox("cracked", 0.82, 10, 10, 50, 60),),
                20.0,
            ),
        )

        html = render_page({name: "" for name, *_ in PROFILE_FIELDS}, analysis, sample=False, error="")

        self.assertIn("classifier suggests bird droppings", html.lower())
        self.assertIn("detector marked possible cracking", html.lower())
        self.assertIn("location could not be reliably marked", html.lower())
        self.assertIn("no defect boxes are shown", html.lower())
        self.assertNotIn("data:image/jpeg;base64,", html)
        self.assertNotIn("bounding boxes cover approximately", html.lower())
        self.assertNotIn("20.0% of the panel", html)
        self.assertNotIn("visible cracking could be a contributor", html.lower())

    def test_photo_only_does_not_invent_an_output_loss(self):
        from app.analysis import summarize
        from app.views import PROFILE_FIELDS, render_page
        from vision.detection import DetectionBox, DetectionSummary

        analysis = summarize(
            [],
            tariff=Decimal("35"),
            cleaning_cost=None,
            prediction=SimpleNamespace(label="Bird droppings", confidence=0.9),
            detection=DetectionSummary(
                None,
                (DetectionBox("bird_drop", 0.82, 10, 10, 50, 60),),
                None,
                b"\xff\xd8test-overlay",
            ),
        )

        html = render_page({name: "" for name, *_ in PROFILE_FIELDS}, analysis, sample=False, error="")

        self.assertNotIn("Estimated loss over uploaded days", html)
        self.assertNotIn("Estimated loss over uploaded days", html)

    def test_clean_photo_with_panel_only_detection_says_all_is_good(self):
        from app.analysis import summarize
        from app.views import PROFILE_FIELDS, render_page
        from vision.detection import DetectionBox, DetectionSummary

        analysis = summarize(
            [],
            tariff=Decimal("35"),
            cleaning_cost=None,
            prediction=SimpleNamespace(label="Clean", confidence=0.99),
            detection=DetectionSummary(
                DetectionBox("panel", 0.96, 0, 0, 100, 100), (), None, b"\xff\xd8test-overlay"
            ),
        )

        html = render_page({name: "" for name, *_ in PROFILE_FIELDS}, analysis, sample=False, error="")

        self.assertIn("The panel looks clean. All is good; no maintenance action is needed based on this photo.", html)
        self.assertIn("Panel found; no visible defects were detected.", html)
        self.assertNotIn("no panel box was detected", html.lower())

    def test_clean_photo_with_possible_detector_defect_does_not_say_all_is_good(self):
        from app.analysis import summarize
        from app.views import PROFILE_FIELDS, render_page
        from vision.detection import DetectionBox, DetectionSummary

        analysis = summarize(
            [],
            tariff=Decimal("35"),
            cleaning_cost=None,
            prediction=SimpleNamespace(label="Clean", confidence=0.74),
            detection=DetectionSummary(
                DetectionBox("panel", 0.96, 0, 0, 100, 100),
                (DetectionBox("cracked", 0.42, 30, 30, 60, 60),),
                9.0,
            ),
        )

        html = render_page({name: "" for name, *_ in PROFILE_FIELDS}, analysis, sample=False, error="")

        self.assertIn("The models disagree", html)
        self.assertNotIn("All is good; no maintenance action is needed based on this photo.", html)

    def test_missing_weather_does_not_claim_inverter_data_was_missing(self):
        from app.analysis import summarize
        from app.views import PROFILE_FIELDS, render_page

        day = datetime(2025, 6, 1, tzinfo=timezone.utc).date()
        analysis = summarize(
            [],
            tariff=Decimal("35"),
            cleaning_cost=None,
            prediction=SimpleNamespace(label="Bird droppings", confidence=0.9),
            missing_weather_days=(day,),
        )

        html = render_page({name: "" for name, *_ in PROFILE_FIELDS}, analysis, sample=False, error="")

        self.assertIn("Weather-adjusted inverter comparisons were unavailable", html)
        self.assertNotIn("No inverter readings were uploaded", html)

    def test_photo_finding_is_not_linked_when_inverter_pattern_is_unclear(self):
        from app.analysis import summarize
        from app.views import PROFILE_FIELDS, render_page
        from pvmodel.anomaly import DailyOutput
        from vision.detection import DetectionBox, DetectionSummary

        start = datetime(2025, 6, 1, tzinfo=timezone.utc).date()
        days = [DailyOutput(start + timedelta(days=index), 20.0, 20.0, 0.92) for index in range(7)]
        analysis = summarize(
            days,
            tariff=Decimal("35"),
            cleaning_cost=None,
            prediction=SimpleNamespace(label="Bird droppings", confidence=0.9),
            detection=DetectionSummary(
                DetectionBox("panel", 0.95, 0, 0, 100, 100),
                (DetectionBox("bird_drop", 0.82, 10, 10, 50, 60),),
                20.0,
            ),
        )

        html = render_page({name: "" for name, *_ in PROFILE_FIELDS}, analysis, sample=False, error="")

        self.assertIn("do not show a clear output pattern", html)
        self.assertNotIn("could be a contributor", html)

    def test_notification_sidebar_summarizes_analysis_and_offers_routine_reminders(self):
        from app.analysis import summarize
        from app.views import PROFILE_FIELDS, render_page
        from pvmodel.synthetic import generate_output
        from vision.detection import DetectionBox, DetectionSummary

        start = datetime(2025, 6, 1, tzinfo=timezone.utc).date()
        expected = {start + timedelta(days=index): 20.0 for index in range(31)}
        analysis = summarize(
            generate_output(expected, "soiling"),
            tariff=Decimal("35"),
            cleaning_cost=None,
            prediction=SimpleNamespace(label="Dusty", confidence=0.8),
            detection=DetectionSummary(
                DetectionBox("panel", 0.95, 0, 0, 100, 100),
                (DetectionBox("dusty", 0.82, 10, 10, 50, 60),),
                16.0,
            ),
        )

        html = render_page({name: "" for name, *_ in PROFILE_FIELDS}, analysis, sample=False, error="")

        self.assertIn('<aside class="notification-sidebar"', html)
        self.assertIn("Notifications", html)
        self.assertIn("RAG guidance:", html)
        self.assertIn("approved maintenance passage", html)
        self.assertIn("Possible gradual soiling", html)
        self.assertIn("PKR", html)
        self.assertIn('id="reminder-form"', html)
        self.assertIn('id="reminder-interval"', html)
        self.assertIn('id="last-checkup-date"', html)
        self.assertIn('id="mark-checkup-done"', html)

    def test_browser_script_is_served_for_profile_storage_and_chart(self):
        from app.web import create_app

        environment = {"PATH_INFO": "/static/dashboard.js"}
        setup_testing_defaults(environment)
        status = []
        script = b"".join(create_app()(environment, lambda code, headers: status.append((code, dict(headers)))))

        self.assertEqual(status[0][0], "200 OK")
        self.assertEqual(status[0][1]["Content-Type"], "text/javascript")
        self.assertIn(b"localStorage", script)
        self.assertIn(b"inverter-history", script)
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
        self.assertIn(b".dashboard-layout", styles)
        self.assertIn(b"@media (max-width: 62rem)", styles)
        self.assertIn(b".results > * { min-width: 0; }", styles)
        self.assertIn(b".actions button", styles)
        self.assertIn(b".detection-overlay { margin-block: .75rem; margin-inline: 0; max-width: 100%; }", styles)
        self.assertIn(b"width: 100%", styles)
