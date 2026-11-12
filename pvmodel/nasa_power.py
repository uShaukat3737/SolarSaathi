from datetime import date, datetime, timezone
from hashlib import sha256
import json
import logging
from math import isfinite
from pathlib import Path
from tempfile import NamedTemporaryFile
from typing import Callable
from urllib.parse import urlencode, urlsplit
from urllib.request import HTTPRedirectHandler, build_opener

from pvmodel.expected_yield import WeatherHour

PARAMETERS = (
    "ALLSKY_SFC_SW_DWN", "ALLSKY_SFC_SW_DNI", "ALLSKY_SFC_SW_DIFF", "T2M", "CLRSKY_SFC_SW_DWN",
)
MAX_REQUEST_DAYS = 62
MAX_RESPONSE_BYTES = 4 * 1024 * 1024
REQUEST_TIMEOUT_SECONDS = 25
FILL_VALUE = -999
LOGGER = logging.getLogger(__name__)


class HTTPSRedirectHandler(HTTPRedirectHandler):
    def redirect_request(self, request, response, code, message, headers, newurl):
        if urlsplit(newurl).scheme != "https":
            raise ValueError("Weather service returned an insecure redirect.")
        return super().redirect_request(request, response, code, message, headers, newurl)


def fetch_weather(url: str) -> bytes:
    with build_opener(HTTPSRedirectHandler()).open(url, timeout=REQUEST_TIMEOUT_SECONDS) as response:
        return response.read(MAX_RESPONSE_BYTES + 1)


def parse_weather(data: bytes) -> list[WeatherHour]:
    if len(data) > MAX_RESPONSE_BYTES:
        raise ValueError("Weather response is too large.")
    try:
        columns = json.loads(data)["properties"]["parameter"]
        series = [columns[name] for name in PARAMETERS]
        if any(not isinstance(column, dict) for column in series):
            raise TypeError("Weather parameter must be an object.")
        hours = []
        for key in sorted(set.intersection(*(set(column) for column in series))):
            values = [column[key] for column in series]
            if any(type(value) not in (int, float) or not isfinite(value) or value == FILL_VALUE for value in values):
                continue
            ghi, dni, dhi, ambient_c, clear_sky = values
            if min(ghi, dni, dhi, clear_sky) < 0:
                continue
            timestamp = datetime.strptime(key, "%Y%m%d%H").replace(tzinfo=timezone.utc)
            hours.append(WeatherHour(timestamp, ghi, dni, dhi, ambient_c, clear_sky))
    except (KeyError, TypeError, OverflowError, ValueError) as error:
        raise ValueError("NASA POWER returned an invalid weather response.") from error
    if not hours:
        raise ValueError("NASA POWER has no usable weather hours for these dates.")
    return hours


class NasaPowerClient:
    def __init__(self, endpoint: str, cache: Path, *, fetch: Callable[[str], bytes] = fetch_weather):
        location = urlsplit(endpoint)
        if location.scheme != "https" or not location.hostname or location.username or location.query or location.fragment:
            raise ValueError("Configure a valid HTTPS NASA POWER endpoint.")
        self.endpoint = endpoint
        self.cache = cache
        self.fetch = fetch

    def weather_hours(self, latitude: float, longitude: float, start: date, end: date) -> list[WeatherHour]:
        if not -90 <= latitude <= 90 or not -180 <= longitude <= 180:
            raise ValueError("Invalid weather coordinates.")
        if not 0 <= (end - start).days < MAX_REQUEST_DAYS:
            raise ValueError(f"Weather requests must cover 1 to {MAX_REQUEST_DAYS} days.")
        query = urlencode({
            "parameters": ",".join(PARAMETERS), "community": "RE", "format": "JSON", "time-standard": "UTC",
            "latitude": latitude, "longitude": longitude, "start": start.strftime("%Y%m%d"), "end": end.strftime("%Y%m%d"),
        })
        url = f"{self.endpoint}?{query}"
        key = sha256(url.encode()).hexdigest()
        cached = self.cache / f"{key}.json"
        if cached.is_file():
            try:
                return parse_weather(cached.read_bytes())
            except (OSError, ValueError) as error:
                LOGGER.warning("Rebuilding weather cache key=%s reason_type=%s", key, type(error).__name__)
        data = self.fetch(url)
        hours = parse_weather(data)
        self.cache.mkdir(parents=True, exist_ok=True)
        with NamedTemporaryFile(dir=self.cache, delete=False) as stream:
            temporary = Path(stream.name)
            try:
                stream.write(data)
                stream.close()
                temporary.replace(cached)
            finally:
                temporary.unlink(missing_ok=True)
        return hours
