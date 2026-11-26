from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass
from datetime import date
from decimal import Decimal
from typing import TYPE_CHECKING, Callable

from genai.report import MaintenanceReport, build_report
from pvmodel.anomaly import Assessment, DailyOutput, assess_pattern
from pvmodel.expected_yield import PAKISTAN_TIME, PVProfile, WeatherHour, expected_daily_kwh
from pvmodel.loss import LossEstimate, calculate_loss

if TYPE_CHECKING:
    from vision.classifier import Prediction
    from vision.detection import DetectionSummary

HOURS_PER_DAY = 24


@dataclass(frozen=True)
class Analysis:
    days: list[DailyOutput]
    assessment: Assessment
    loss: LossEstimate
    report: MaintenanceReport
    missing_weather_days: tuple[date, ...]
    detection: DetectionSummary | None = None
    gradcam_png: bytes | None = None
    demo_csv_used: bool = False
    history_csv_used: bool = False
    vlm_observation: object | None = None


def summarize(
    days: list[DailyOutput],
    *,
    tariff: Decimal,
    cleaning_cost: Decimal | None,
    prediction: Prediction | None = None,
    select: Callable[[dict], list[str]] | None = None,
    missing_weather_days: tuple[date, ...] = (),
    detection: DetectionSummary | None = None,
    demo_csv_used: bool = False,
    history_csv_used: bool = False,
    language: str = "en",
    writer: Callable[[dict], object] | None = None,
    vlm_observation: object | None = None,
) -> Analysis:
    assessment = assess_pattern(days)
    loss = calculate_loss(days, assessment, tariff=tariff, cleaning_cost=cleaning_cost)
    label, confidence = (prediction.label, prediction.confidence) if prediction else (None, None)
    report = build_report(
        assessment,
        loss,
        label=label,
        confidence=confidence,
        detector_has_defects=bool(detection and detection.defects),
        select=select,
        language=language,
        writer=writer,
        vlm_observation=vlm_observation.as_dict() if hasattr(vlm_observation, "as_dict") else vlm_observation,
    )
    gradcam_png = getattr(prediction, "gradcam_png", None) if prediction else None
    return Analysis(
        days, assessment, loss, report, missing_weather_days, detection, gradcam_png,
        demo_csv_used, history_csv_used, vlm_observation,
    )


def analyze_output(
    actual: dict[date, float],
    profile: PVProfile,
    weather: list[WeatherHour],
    *,
    tariff: Decimal,
    cleaning_cost: Decimal | None,
    prediction: Prediction | None = None,
    select: Callable[[dict], list[str]] | None = None,
    detection: DetectionSummary | None = None,
    demo_csv_used: bool = False,
    history_csv_used: bool = False,
    language: str = "en",
    writer: Callable[[dict], object] | None = None,
    vlm_observation: object | None = None,
) -> Analysis:
    weather_by_day: dict[date, dict[int, WeatherHour]] = defaultdict(dict)
    for reading in weather:
        local = reading.timestamp.astimezone(PAKISTAN_TIME)
        weather_by_day[local.date()][local.hour] = reading
    days, missing = [], []
    for day, actual_kwh in sorted(actual.items()):
        hourly = list(weather_by_day.get(day, {}).values())
        if len(hourly) != HOURS_PER_DAY:
            missing.append(day)
            continue
        potential = sum(reading.clear_sky_ghi for reading in hourly)
        clarity = sum(reading.ghi for reading in hourly) / potential if potential > 0 else 0
        expected = expected_daily_kwh(profile, hourly)[day]
        days.append(DailyOutput(day, actual_kwh, expected, clarity))
    return summarize(
        days, tariff=tariff, cleaning_cost=cleaning_cost, prediction=prediction, select=select,
        missing_weather_days=tuple(missing), detection=detection,
        demo_csv_used=demo_csv_used, history_csv_used=history_csv_used,
        language=language,
        writer=writer, vlm_observation=vlm_observation,
    )
