from decimal import Decimal
from io import BytesIO
import re
import unittest
from wsgiref.util import setup_testing_defaults

from app.analysis import summarize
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
