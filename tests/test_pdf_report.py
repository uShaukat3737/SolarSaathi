from decimal import Decimal
from io import BytesIO
import re
import unittest
from pathlib import PurePath
from unittest import mock
from wsgiref.util import setup_testing_defaults

from app.analysis import summarize
from app import pdf_report
from app.pdf_report import build_pdf


class PdfReportTest(unittest.TestCase):
    def test_pdf_contains_a_valid_pdf_header_and_report_content(self):
        analysis = summarize([], tariff=Decimal("35"), cleaning_cost=None)

        payload = build_pdf(analysis)

        self.assertTrue(payload.startswith(b"%PDF-"))
        self.assertIn(b"%%EOF", payload)
        self.assertGreater(len(payload), 1_000)

    def test_analysis_page_exposes_downloadable_report_token(self):
        from app.web import create_app

        application = create_app()
        body = b"--fixture\r\nContent-Disposition: form-data; name=\"mode\"\r\n\r\nsample\r\n--fixture--\r\n"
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
        html = b"".join(application(environment, lambda code, headers: status.append((code, dict(headers))))).decode()
        match = re.search(r'href="/report\.pdf\?token=([a-f0-9]+)"', html)
        self.assertEqual(status[0][0], "200 OK")
        self.assertIsNotNone(match)

        pdf_environment = {}
        setup_testing_defaults(pdf_environment)
        pdf_environment.update(
            PATH_INFO="/report.pdf",
            QUERY_STRING=f"token={match.group(1)}",
            REQUEST_METHOD="GET",
        )
        pdf_status = []
        payload = b"".join(application(pdf_environment, lambda code, headers: pdf_status.append((code, dict(headers)))))
        self.assertEqual(pdf_status[0][0], "200 OK")
        self.assertEqual(pdf_status[0][1]["Content-Type"], "application/pdf")
        self.assertIn("attachment", pdf_status[0][1]["Content-Disposition"])
        self.assertTrue(payload.startswith(b"%PDF-"))


class FontFallbackTest(unittest.TestCase):
    def _register_with_files(self, existing):
        """Run _register_fonts with only the given font paths 'present'; return (result, registered paths)."""
        registered = []
        present = {PurePath(path).as_posix() for path in existing}
        with mock.patch.object(pdf_report.Path, "is_file", lambda self: PurePath(self).as_posix() in present),                 mock.patch.object(pdf_report.pdfmetrics, "getRegisteredFontNames", return_value=[]),                 mock.patch.object(pdf_report.pdfmetrics, "registerFont"),                 mock.patch.object(pdf_report, "TTFont", side_effect=lambda name, path: registered.append(path)):
            return pdf_report._register_fonts(), registered

    def test_windows_fonts_are_still_preferred(self):
        result, registered = self._register_with_files([
            "C:/Windows/Fonts/tahoma.ttf", "C:/Windows/Fonts/tahomabd.ttf",
            "/System/Library/Fonts/Supplemental/Arial.ttf", "/System/Library/Fonts/Supplemental/Arial Bold.ttf",
        ])
        self.assertEqual(result, ("SolarSaathiSans", "SolarSaathiSans-Bold"))
        self.assertTrue(registered[0].endswith("tahoma.ttf"))

    def test_macos_arial_is_used_when_windows_fonts_are_missing(self):
        result, registered = self._register_with_files([
            "/System/Library/Fonts/Supplemental/Arial.ttf", "/System/Library/Fonts/Supplemental/Arial Bold.ttf",
        ])
        self.assertEqual(result, ("SolarSaathiSans", "SolarSaathiSans-Bold"))
        self.assertTrue(registered[0].endswith("Arial.ttf"))

    def test_helvetica_remains_the_last_resort(self):
        result, registered = self._register_with_files([])
        self.assertEqual(result, ("Helvetica", "Helvetica-Bold"))
        self.assertEqual(registered, [])

