from dataclasses import dataclass
from datetime import date
from statistics import median

TOLERANCE = 0.12
CLEAR_SKY_FRACTION = 0.75
STEP_WINDOW = 3
STEP_MAX_GAP_DAYS = 3
MIN_TREND_DAYS = 10


@dataclass(frozen=True)
class DailyOutput:
    day: date
    actual_kwh: float
    expected_kwh: float
    clear_sky_fraction: float


@dataclass(frozen=True)
class Assessment:
    pattern: str
    outage_days: tuple[date, ...]
    compared_days: int


def step_drop(ratios: list[tuple[date, float]]) -> bool:
    for index in range(STEP_WINDOW, len(ratios) - STEP_WINDOW + 1):
        previous_day, previous = ratios[index - 1]
        current_day, current = ratios[index]
        if previous - current < TOLERANCE or (current_day - previous_day).days > STEP_MAX_GAP_DAYS:
            continue
        before = [value for _, value in ratios[index - STEP_WINDOW:index]]
        after = [value for _, value in ratios[index:index + STEP_WINDOW]]
        if median(before) - median(after) >= TOLERANCE and max(after) < 1 - TOLERANCE:
            return True
    return False


def classify_pattern(ratios: list[tuple[date, float]]) -> str:
    if len(ratios) < 2 * STEP_WINDOW:
        return "insufficient_data"
    if step_drop(ratios):
        return "possible_step_drop"

    values = [value for _, value in ratios]
    if len(values) >= MIN_TREND_DAYS:
        start = median(values[:STEP_WINDOW])
        end = median(values[-STEP_WINDOW:])
        midpoint = median(values[len(values) // 3:2 * len(values) // 3])
        if start > midpoint > end and start - end >= TOLERANCE and end < 1 - TOLERANCE:
            return "possible_soiling"
    if max(values) < 1 - TOLERANCE and max(values) - min(values) <= TOLERANCE:
        return "possible_uniform_low"
    return "no_pattern"


def assess_pattern(days: list[DailyOutput]) -> Assessment:
    ordered = sorted(days, key=lambda day: day.day)
    outages = tuple(day.day for day in ordered if day.actual_kwh == 0 and day.expected_kwh > 0)
    ratios = [
        (day.day, day.actual_kwh / day.expected_kwh)
        for day in ordered
        if day.actual_kwh > 0 and day.expected_kwh > 0 and day.clear_sky_fraction >= CLEAR_SKY_FRACTION
    ]
    return Assessment(classify_pattern(ratios), outages, len(ratios))
