from datetime import date, timedelta
from decimal import Decimal, InvalidOperation
from email import policy
from email.parser import BytesParser
from io import BytesIO
import json
import logging
from pathlib import Path
from urllib.error import URLError
from urllib.parse import parse_qs, urlsplit
from uuid import uuid4

from app.analysis import analyze_output, summarize
from app.pdf_report import build_pdf
from app.views import render_page
from pvmodel.expected_yield import PVProfile, SOUTH_AZIMUTH
from pvmodel.inverter_csv import parse_inverter_csv
from pvmodel.synthetic import generate_output
from vision.photo_quality import check_photo_quality

LOGGER = logging.getLogger(__name__)
MAX_FORM_BYTES = 12 * 1024 * 1024
MAX_FIELD_LENGTH = 100
SAMPLE_DAYS = 30
SAMPLE_DAILY_KWH_PER_KW = 4.5
SAMPLE_TARIFF = Decimal("35")
MIN_WEATHER_YEAR = 2001
MAX_WEATHER_CHUNK_DAYS = 61
LOCAL_ORIGIN_HOSTS = frozenset({"localhost", "127.0.0.1", "::1"})
STATIC_DIR = Path(__file__).with_name("static")
DEMO_CSV_PATH = Path(__file__).resolve().parent.parent / "demo" / "inverter_gradual_soiling.csv"
ASSETS = {"/static/dashboard.css": "text/css", "/static/dashboard.js": "text/javascript"}
DEMO_CSV_ROUTE = "/demo/inverter_gradual_soiling.csv"
DEFAULTS = {"city": "Islamabad", "capacity": "5", "panels": "", "latitude": "33.7", "longitude": "73.1", "tilt": "", "azimuth": "", "tariff": "", "cleaning_cost": "", "language": "en"}
SECURITY_HEADERS = (
    ("Content-Security-Policy", "default-src 'self'; img-src 'self' data:; base-uri 'none'; object-src 'none'; frame-ancestors 'none'; form-action 'self'"),
    ("X-Frame-Options", "DENY"),
    ("X-Content-Type-Options", "nosniff"),
    ("Strict-Transport-Security", "max-age=31536000"),
    ("Referrer-Policy", "no-referrer"),
    ("Cache-Control", "no-store"),
)


def _is_local_https_origin(origin: str, host: str, server_port: str, fetch_site: str) -> bool:
    try:
        request_url = urlsplit(f"//{host}")
        server_port_number = int(server_port)
    except ValueError:
        return False
    if (
        request_url.hostname not in LOCAL_ORIGIN_HOSTS
        or (request_url.port is not None and request_url.port != server_port_number)
        or request_url.username is not None
        or request_url.password is not None
        or request_url.path
        or request_url.query
        or request_url.fragment
    ):
        return False
    if origin == "null":
        return fetch_site == "same-origin"
    try:
        origin_url = urlsplit(origin)
        origin_port = origin_url.port if origin_url.port is not None else 443
    except ValueError:
        return False
    return (
        origin_url.scheme == "https"
        and origin_url.hostname in LOCAL_ORIGIN_HOSTS
        and origin_port == server_port_number
        and origin_url.username is None
        and origin_url.password is None
        and not origin_url.path
        and not origin_url.query
        and not origin_url.fragment
    )


def read_form(environ) -> tuple[dict[str, str], dict[str, bytes]]:
    content_type = environ.get("CONTENT_TYPE", "")
    try:
        length = int(environ.get("CONTENT_LENGTH", "0"))
    except ValueError as error:
        raise ValueError("Invalid upload length.") from error
    if not 0 < length <= MAX_FORM_BYTES:
        raise ValueError("Choose an upload under 12 MB.")
    if not content_type.lower().startswith("multipart/form-data;") or "\r" in content_type or "\n" in content_type:
        raise ValueError("Use the upload form to submit files.")
    payload = environ["wsgi.input"].read(length)
    message = BytesParser(policy=policy.default).parsebytes(f"Content-Type: {content_type}\r\n\r\n".encode() + payload)
    if not message.is_multipart() or message.defects or len(payload) != length:
        raise ValueError("The upload could not be read.")
    fields, files = {}, {}
    for part in message.iter_parts():
        name = part.get_param("name", header="content-disposition")
        if name not in DEFAULTS and name not in ("mode", "csv", "photo", "history_csv"):
            continue
        if name in fields or name in files:
            raise ValueError("The upload contains repeated form fields.")
        value = part.get_payload(decode=True)
        if value is None or part.defects:
            raise ValueError("The upload contains an invalid field.")
        if name in ("csv", "photo"):
            files[name] = value
            continue
        if name == "history_csv":
            if len(value) > MAX_FORM_BYTES:
                raise ValueError("Saved inverter history is too large.")
            files[name] = value
            continue
        if len(value) > MAX_FIELD_LENGTH:
            raise ValueError("A profile field is too long.")
        fields[name] = value.decode("utf-8").strip()
    return fields, files


def form_number(value: str, label: str, *, maximum: int) -> Decimal:
    try:
        number = Decimal(value)
    except InvalidOperation as error:
        raise ValueError(f"Enter a valid {label}.") from error
    if not number.is_finite() or not 0 <= number <= maximum:
        raise ValueError(f"Enter a valid {label}.")
    return number


def load_demo_csv() -> bytes:
    try:
        return DEMO_CSV_PATH.read_bytes()
    except OSError as error:
        raise ValueError("The bundled demo inverter CSV is unavailable.") from error


def weather_for_range(weather, latitude: float, longitude: float, start: date, end: date):
    """Fetch a long inverter history in NASA POWER-sized date chunks."""
    hours = []
    chunk_start = start
    while chunk_start <= end:
        chunk_end = min(end, chunk_start + timedelta(days=MAX_WEATHER_CHUNK_DAYS))
        hours.extend(weather(latitude, longitude, chunk_start, chunk_end))
        chunk_start = chunk_end + timedelta(days=1)
    return hours


def analyze_form(fields, files, weather, predict, detector, select, writer=None, describe=None):
    try:
        profile = PVProfile(
            float(fields["capacity"]), float(fields["latitude"]), float(fields["longitude"]),
            float(fields["tilt"]) if fields["tilt"] else None,
            float(fields["azimuth"]) if fields["azimuth"] else SOUTH_AZIMUTH,
        )
    except (KeyError, ValueError) as error:
        raise ValueError(str(error) if str(error).endswith(".") else "Check the numeric system profile fields.") from error
    if profile.capacity_kw > 10_000:
        raise ValueError("Enter a rooftop system capacity up to 10,000 kW.")
    sample = fields.get("mode") == "sample"
    language = fields.get("language", "en")
    if language not in {"en", "ur"}:
        raise ValueError("Choose English or Urdu for the report.")
    demo_csv_used = False
    history_csv_used = bool(files.get("history_csv"))
    history = {}
    if not sample and files.get("history_csv"):
        try:
            history_payload = json.loads(files["history_csv"].decode("utf-8"))
        except (UnicodeError, json.JSONDecodeError) as error:
            raise ValueError("Saved inverter history could not be read.") from error
        if not isinstance(history_payload, list) or not history_payload or not all(isinstance(item, str) for item in history_payload):
            raise ValueError("Saved inverter history could not be read.")
        for content in history_payload:
            history.update(parse_inverter_csv(content))
    tariff = form_number(fields["tariff"], "tariff", maximum=100_000) if fields["tariff"] else SAMPLE_TARIFF
    cost = form_number(fields["cleaning_cost"], "cleaning cost", maximum=100_000_000) if fields["cleaning_cost"] else None
    if sample:
        expected = {date(2025, 6, 1) + timedelta(days=index): profile.capacity_kw * SAMPLE_DAILY_KWH_PER_KW for index in range(SAMPLE_DAYS)}
        return summarize(generate_output(expected, "soiling"), tariff=tariff, cleaning_cost=cost, language=language), True
    if not files.get("photo") and not files.get("csv") and not history:
        raise ValueError("Upload a panel photo or inverter CSV to analyze your system.")
    prediction = None
    detection = None
    vlm_observation = None
    if files.get("photo"):
        photo = BytesIO(files["photo"])
        quality = check_photo_quality(photo)
        if not quality.acceptable:
            raise ValueError(f"Photo quality: {quality.message}")
        photo.seek(0)
        if detector is not None:
            detection = detector.detect(photo)
            if detection.panel is None:
                LOGGER.info("Panel detector did not verify the uploaded photo; continuing with inverter analysis")
                prediction = None
            else:
                if predict is None:
                    raise ValueError("Photo analysis needs the classifier checkpoint from Colab.")
                photo.seek(0)
                prediction = predict(photo)
        elif predict is None:
            raise ValueError("Photo analysis needs the classifier checkpoint from Colab.")
        elif detector is None:
            photo.seek(0)
            prediction = predict(photo)
        if describe is not None:
            try:
                detector_labels = [item.class_name for item in detection.defects] if detection else []
                vlm_observation = describe(files["photo"], prediction.label if prediction else None, detector_labels)
            except (OSError, ValueError) as error:
                LOGGER.warning("Hosted photo observation unavailable", extra={"reason_type": type(error).__name__})
    actual = dict(history)
    if files.get("csv"):
        actual.update(parse_inverter_csv(files["csv"].decode("utf-8-sig")))
    if not actual:
        return summarize(
            [], tariff=tariff, cleaning_cost=cost, prediction=prediction,
            select=select, detection=detection,
            language=language,
            writer=writer, vlm_observation=vlm_observation,
        ), False
    if weather is None:
        raise ValueError("Configure NASA POWER before analyzing inverter readings.")
    if min(actual).year < MIN_WEATHER_YEAR:
        raise ValueError("Hourly weather is available for dates from 2001 onward.")
    hours = weather_for_range(
        weather, profile.latitude, profile.longitude,
        min(actual) - timedelta(days=1), max(actual),
    )
    return analyze_output(
        actual, profile, hours, tariff=tariff, cleaning_cost=cost,
        prediction=prediction, select=select, detection=detection,
        demo_csv_used=demo_csv_used, history_csv_used=history_csv_used,
        language=language,
        writer=writer, vlm_observation=vlm_observation,
    ), False


def create_app(*, weather=None, predict=None, detector=None, select=None, writer=None, describe=None):
    report_tokens = {}

    def remember_report(analysis, sample):
        token = uuid4().hex
        report_tokens[token] = (analysis, sample)
        while len(report_tokens) > 12:
            report_tokens.pop(next(iter(report_tokens)))
        return token

    def application(environ, start_response):
        path, method = environ.get("PATH_INFO", "/"), environ.get("REQUEST_METHOD", "GET")
        status, content_type = "200 OK", "text/html; charset=utf-8"
        fields, analysis, sample, error = DEFAULTS.copy(), None, False, ""
        if path == DEMO_CSV_ROUTE and method == "GET":
            body = load_demo_csv()
            content_type = "text/csv; charset=utf-8"
        elif path in ASSETS and method == "GET" and (STATIC_DIR / Path(path).name).is_file():
            body = (STATIC_DIR / Path(path).name).read_bytes()
            content_type = ASSETS[path]
        elif path == "/report.pdf" and method == "GET":
            token = parse_qs(environ.get("QUERY_STRING", ""), keep_blank_values=False).get("token", [""])[0]
            saved = report_tokens.get(token)
            if not saved:
                status, content_type, body = "404 Not Found", "text/plain; charset=utf-8", b"Report not found or expired."
            else:
                body = build_pdf(saved[0], sample=saved[1])
                content_type = "application/pdf"
        elif path == "/" and method in ("GET", "POST"):
            if method == "POST":
                try:
                    origin = environ.get("HTTP_ORIGIN")
                    host = environ.get("HTTP_HOST", "")
                    server_port = environ.get("SERVER_PORT", "")
                    fetch_site = environ.get("HTTP_SEC_FETCH_SITE", "")
                    if origin and not _is_local_https_origin(origin, host, server_port, fetch_site):
                        LOGGER.warning(
                            "Rejected upload origin origin=%r host=%r server_port=%r fetch_site=%r",
                            origin[:256],
                            host[:256],
                            server_port[:32],
                            fetch_site[:32],
                        )
                        raise ValueError("Open the app directly before submitting a file.")
                    values, files = read_form(environ)
                    fields.update(values)
                    analysis, sample = analyze_form(fields, files, weather, predict, detector, select, writer, describe)
                except UnicodeError:
                    status, error = "400 Bad Request", "Save your inverter CSV as UTF-8 and upload it again."
                except ValueError as failure:
                    status, error = "400 Bad Request", str(failure)
                except (OSError, URLError) as failure:
                    request_id = uuid4().hex
                    LOGGER.warning("Analysis source unavailable", extra={"request_id": request_id, "reason_type": type(failure).__name__})
                    status, error = "503 Service Unavailable", f"An analysis source is temporarily unavailable. Reference {request_id}."
            pdf_token = remember_report(analysis, sample) if analysis is not None and not error else None
            body = render_page(fields, analysis, sample=sample, error=error, pdf_token=pdf_token).encode("utf-8")
        else:
            status, content_type, body = "404 Not Found", "text/plain; charset=utf-8", b"Page not found."
        headers = [("Content-Type", content_type), ("Content-Length", str(len(body))), *SECURITY_HEADERS]
        if path == "/report.pdf" and status == "200 OK":
            headers.append(("Content-Disposition", 'attachment; filename="solar-saathi-report.pdf"'))
        start_response(status, headers)
        return [body]

    return application
