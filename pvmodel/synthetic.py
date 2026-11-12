from datetime import date
from random import Random

from pvmodel.anomaly import DailyOutput

CASES = ("soiling", "step", "uniform", "outage", "healthy")
SOILING_LOSS_PER_DAY = 0.008
STEP_RATIO = 0.65
UNIFORM_RATIO = 0.73
NOISE_STANDARD_DEVIATION = 0.012
SIMULATED_CLEAR_SKY_FRACTION = 0.92


def generate_output(
    expected: dict[date, float], case: str, *, seed: int = 42, cleaned_on: date | None = None
) -> list[DailyOutput]:
    if case not in CASES:
        raise ValueError(f"Unknown synthetic output case: {case}")
    if not expected:
        return []
    rng = Random(seed)
    start = min(expected)
    midpoint = len(expected) // 2
    days = []
    for index, (day, energy) in enumerate(sorted(expected.items())):
        ratio = 1.0
        if case == "soiling":
            previous_cleaning = cleaned_on if cleaned_on is not None and cleaned_on <= day else start
            ratio -= SOILING_LOSS_PER_DAY * (day - previous_cleaning).days
        elif case == "step" and index >= midpoint:
            ratio = STEP_RATIO
        elif case == "uniform":
            ratio = UNIFORM_RATIO
        elif case == "outage" and index in (midpoint, midpoint + 1):
            days.append(DailyOutput(day, 0, energy, SIMULATED_CLEAR_SKY_FRACTION))
            continue
        actual = max(0, energy * (ratio + rng.gauss(0, NOISE_STANDARD_DEVIATION)))
        days.append(DailyOutput(day, actual, energy, SIMULATED_CLEAR_SKY_FRACTION))
    return days
