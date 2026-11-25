"""Generate the three repeatable Week 2 demonstration scenarios."""
from datetime import date, timedelta
from decimal import Decimal
import json
from pathlib import Path

from app.analysis import summarize
from pvmodel.anomaly import assess_pattern
from pvmodel.loss import calculate_loss
from pvmodel.synthetic import generate_output


def build_demos() -> dict:
    start = date(2025, 6, 1)
    expected = {start + timedelta(days=offset): 20.0 for offset in range(31)}
    demos = {}
    for name, case in (("dusty_panel", "soiling"), ("sudden_string_drop", "step"), ("outage_ignored", "outage")):
        days = generate_output(expected, case)
        assessment = assess_pattern(days)
        loss = calculate_loss(days, assessment, tariff=Decimal("35"), cleaning_cost=Decimal("5000"))
        report = summarize(days, tariff=Decimal("35"), cleaning_cost=Decimal("5000"), detection=None).report
        demos[name] = {
            "scenario": name,
            "expected_pattern": report.pattern,
            "detected_pattern": assessment.pattern,
            "outage_days": [day.isoformat() for day in assessment.outage_days],
            "loss_pkr": str(report.loss_pkr.quantize(Decimal("0.01"))),
            "recommendation": report.recommendation,
            "passed": (
                report.pattern.startswith("Possible") if case != "outage" else
                report.pattern == "No clear output pattern" and len(assessment.outage_days) == 2
            ),
        }
    return demos


def main() -> None:
    output = Path("eval/results/demo_scenarios.json")
    demos = build_demos()
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(demos, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(demos, indent=2))


if __name__ == "__main__":
    main()
