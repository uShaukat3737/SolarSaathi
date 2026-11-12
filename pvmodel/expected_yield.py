from calendar import isleap
from collections import defaultdict
from dataclasses import dataclass
from datetime import date, datetime, timedelta, timezone
from math import cos, isfinite, radians, sin, tau
from typing import Iterable

PAKISTAN_TIME = timezone(timedelta(hours=5))
STANDARD_IRRADIANCE = 1000.0
STANDARD_CELL_TEMPERATURE = 25.0
NOCT_C = 45.0
NOCT_AMBIENT_C = 20.0
NOCT_IRRADIANCE = 800.0
TEMPERATURE_COEFFICIENT = -0.004
SYSTEM_EFFICIENCY = 0.82
GROUND_ALBEDO = 0.25
SOUTH_AZIMUTH = 180.0


@dataclass(frozen=True)
class PVProfile:
    capacity_kw: float
    latitude: float
    longitude: float
    tilt: float | None = None
    azimuth: float = SOUTH_AZIMUTH

    def __post_init__(self) -> None:
        if not isfinite(self.capacity_kw) or self.capacity_kw <= 0:
            raise ValueError("System capacity must be a positive number in kW.")
        if not -90 <= self.latitude <= 90 or not -180 <= self.longitude <= 180:
            raise ValueError("Latitude or longitude is outside its valid range.")
        if self.tilt is not None and not 0 <= self.tilt <= 90:
            raise ValueError("Tilt must be between 0 and 90 degrees.")
        if not 0 <= self.azimuth < 360:
            raise ValueError("Azimuth must be between 0 and 359 degrees.")


@dataclass(frozen=True)
class WeatherHour:
    timestamp: datetime
    ghi: float
    dni: float
    dhi: float
    ambient_c: float
    clear_sky_ghi: float


def sun_vector(timestamp: datetime, latitude: float, longitude: float) -> tuple[float, float, float]:
    """Approximate solar direction as east, north, up using NOAA's equations."""
    utc = timestamp.astimezone(timezone.utc)
    hour = utc.hour + utc.minute / 60
    year_days = 366 if isleap(utc.year) else 365
    year_angle = tau / year_days * (utc.timetuple().tm_yday - 1 + (hour - 12) / 24)
    equation_minutes = 229.18 * (
        0.000075 + 0.001868 * cos(year_angle) - 0.032077 * sin(year_angle)
        - 0.014615 * cos(2 * year_angle) - 0.040849 * sin(2 * year_angle)
    )
    declination = (
        0.006918 - 0.399912 * cos(year_angle) + 0.070257 * sin(year_angle)
        - 0.006758 * cos(2 * year_angle) + 0.000907 * sin(2 * year_angle)
        - 0.002697 * cos(3 * year_angle) + 0.00148 * sin(3 * year_angle)
    )
    hour_angle = radians((hour * 60 + equation_minutes + 4 * longitude) / 4 - 180)
    lat = radians(latitude)
    east = -cos(declination) * sin(hour_angle)
    north = cos(lat) * sin(declination) - sin(lat) * cos(declination) * cos(hour_angle)
    up = sin(lat) * sin(declination) + cos(lat) * cos(declination) * cos(hour_angle)
    return east, north, up


def plane_irradiance(profile: PVProfile, weather: WeatherHour) -> float:
    degrees = profile.tilt if profile.tilt is not None else abs(profile.latitude)
    if degrees == 0 or weather.ghi == 0:
        return weather.ghi
    tilt, azimuth = radians(degrees), radians(profile.azimuth)
    east, north, up = sun_vector(weather.timestamp, profile.latitude, profile.longitude)
    incidence = (east * sin(azimuth) + north * cos(azimuth)) * sin(tilt) + up * cos(tilt)
    beam = weather.dni * max(incidence, 0) if up > 0 else 0
    sky = weather.dhi * (1 + cos(tilt)) / 2
    ground = weather.ghi * GROUND_ALBEDO * (1 - cos(tilt)) / 2
    return beam + sky + ground


def expected_daily_kwh(profile: PVProfile, hours: Iterable[WeatherHour]) -> dict[date, float]:
    daily: dict[date, float] = defaultdict(float)
    for weather in hours:
        irradiance = plane_irradiance(profile, weather)
        cell_c = weather.ambient_c + (NOCT_C - NOCT_AMBIENT_C) * irradiance / NOCT_IRRADIANCE
        temperature_factor = max(0, 1 + TEMPERATURE_COEFFICIENT * (cell_c - STANDARD_CELL_TEMPERATURE))
        day = weather.timestamp.astimezone(PAKISTAN_TIME).date()
        daily[day] += profile.capacity_kw * (irradiance / STANDARD_IRRADIANCE) * temperature_factor * SYSTEM_EFFICIENCY
    return dict(daily)
