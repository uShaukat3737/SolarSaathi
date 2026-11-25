"""Run the numeric report-faithfulness audit over varied synthetic scenarios."""
from datetime import date, timedelta
from decimal import Decimal
import json
from pathlib import Path

from genai.report import build_report
from genai.verify import verify_numeric_faithfulness
from pvmodel.anomaly import assess_pattern
from pvmodel.loss import calculate_loss
from pvmodel.synthetic import generate_output


def report_payload(report, loss, assessment):
    return {
        "pattern": report.pattern,
        "loss_pkr": str(report.loss_pkr.quantize(Decimal("0.01"))),
        "months": {
            month: {"gap_kwh": str(value.gap_kwh.quantize(Decimal("0.01"))), "loss_pkr": str(value.loss_pkr.quantize(Decimal("0.01")))}
            for month, value in loss.months.items()
        },
        "zero_output_days": [day.isoformat() for day in assessment.outage_days],
        "recommendation": report.recommendation,
    }


def run_audit(repetitions: int = 30) -> dict:
    start = date(2025, 6, 1)
    expected = {start + timedelta(days=offset): 20.0 for offset in range(31)}
    cases = ("soiling", "step", "uniform", "outage", "healthy")
    checked = 0
    for seed in range(repetitions):
        for case in cases:
            days = generate_output(expected, case, seed=seed)
            assessment = assess_pattern(days)
            loss = calculate_loss(days, assessment, tariff=Decimal(str(25 + seed % 5)), cleaning_cost=Decimal("5000"))
            report = build_report(assessment, loss)
            payload = report_payload(report, loss, assessment)
            allowed = [
                loss.total_pkr, loss.total_pkr.quantize(Decimal("0.01")),
                *(value.gap_kwh for value in loss.months.values()),
                *(value.gap_kwh.quantize(Decimal("0.01")) for value in loss.months.values()),
                *(value.loss_pkr for value in loss.months.values()),
                *(value.loss_pkr.quantize(Decimal("0.01")) for value in loss.months.values()),
            ]
            if loss.days_to_clean is not None:
                allowed.append(loss.days_to_clean)
            verify_numeric_faithfulness(payload, allowed)
            checked += 1
    return {"reports_checked": checked, "passed": checked}


def main() -> None:
    output = Path("eval/results/faithfulness_eval.json")
    report = run_audit()
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(report))


if __name__ == "__main__":
    main()
