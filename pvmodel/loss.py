from collections import defaultdict
from dataclasses import dataclass
from decimal import Decimal
from math import ceil

from pvmodel.anomaly import Assessment, DailyOutput


@dataclass(frozen=True)
class MonthlyLoss:
    gap_kwh: Decimal
    loss_pkr: Decimal


@dataclass(frozen=True)
class LossEstimate:
    months: dict[str, MonthlyLoss]
    total_pkr: Decimal
    action: str
    days_to_clean: int | None = None


def calculate_loss(
    days: list[DailyOutput], assessment: Assessment, *, tariff: Decimal, cleaning_cost: Decimal | None
) -> LossEstimate:
    if not tariff.is_finite() or tariff < 0:
        raise ValueError("Tariff must be a finite, non-negative amount in PKR per kWh.")
    if cleaning_cost is not None and (not cleaning_cost.is_finite() or cleaning_cost < 0):
        raise ValueError("Cleaning cost must be a finite, non-negative amount in PKR.")
    outages = set(assessment.outage_days)
    gaps: dict[str, Decimal] = defaultdict(Decimal)
    included_days = 0
    for day in days:
        if day.day in outages or day.expected_kwh <= 0:
            continue
        gaps[day.day.strftime("%Y-%m")] += Decimal(str(day.expected_kwh)) - Decimal(str(day.actual_kwh))
        included_days += 1
    months = {month: MonthlyLoss(max(Decimal(0), gap), max(Decimal(0), gap) * tariff) for month, gap in sorted(gaps.items())}
    total = sum((month.loss_pkr for month in months.values()), Decimal(0))
    if assessment.pattern == "possible_step_drop":
        return LossEstimate(months, total, "call_technician")
    if assessment.pattern != "possible_soiling" or total == 0:
        return LossEstimate(months, total, "monitor")
    if cleaning_cost is None:
        return LossEstimate(months, total, "request_cleaning_quote")
    if total >= cleaning_cost:
        return LossEstimate(months, total, "clean_now")
    days_to_clean = ceil((cleaning_cost - total) / (total / included_days))
    return LossEstimate(months, total, "clean_in_days", days_to_clean)
