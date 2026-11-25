"""Numeric faithfulness checks for generated report payloads."""
from decimal import Decimal, InvalidOperation
import re
from typing import Any, Iterable

NUMBER = re.compile(r"(?<![A-Za-z])(?:\d+(?:\.\d+)?)")
NUMERIC_KEYS = {"confidence", "loss_pkr", "gap_kwh", "affected_area_pct", "days_to_clean"}
SKIP_KEYS = {"sources", "zero_output_days", "missing_weather_days"}


def _decimal(value: Any) -> Decimal | None:
    try:
        number = Decimal(str(value).replace(",", ""))
    except (InvalidOperation, ValueError):
        return None
    return number if number.is_finite() else None


def verify_numeric_faithfulness(report: dict[str, Any], allowed_values: Iterable[Any]) -> None:
    """Raise ``ValueError`` if report numbers were not code-approved.

    Guidance text and ISO dates are deliberately excluded; figures in report
    fields and numeric recommendation text must be present in the approved set.
    """
    allowed = {_decimal(value) for value in allowed_values}
    allowed.discard(None)

    def visit(value: Any, key: str | None = None) -> None:
        if key in SKIP_KEYS:
            return
        if isinstance(value, dict):
            for child_key, child in value.items():
                visit(child, child_key)
            return
        if isinstance(value, list):
            for child in value:
                visit(child, key)
            return
        if key in NUMERIC_KEYS and value is not None:
            number = _decimal(value)
            if number is None or number not in allowed:
                raise ValueError(f"Report number is not code-approved: {value}")
        if key == "recommendation" and isinstance(value, str):
            for token in NUMBER.findall(value):
                if _decimal(token) not in allowed:
                    raise ValueError(f"Recommendation number is not code-approved: {token}")

    visit(report)
