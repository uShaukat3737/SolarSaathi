"""Evaluate output-gap pattern detection on planted synthetic scenarios."""
from datetime import date, timedelta
import json
from pathlib import Path

from pvmodel.anomaly import assess_pattern
from pvmodel.synthetic import generate_output

EXPECTED_PATTERNS = {
    "soiling": "possible_soiling",
    "step": "possible_step_drop",
    "uniform": "possible_uniform_low",
    "healthy": "no_pattern",
    "outage": "no_pattern",
}


def run_evaluation(*, repetitions: int = 100) -> dict:
    start = date(2025, 6, 1)
    expected = {start + timedelta(days=offset): 20.0 for offset in range(31)}
    results = {case: [] for case in EXPECTED_PATTERNS}
    for seed in range(repetitions):
        for case, expected_pattern in EXPECTED_PATTERNS.items():
            assessment = assess_pattern(generate_output(expected, case, seed=seed))
            results[case].append({
                "seed": seed,
                "pattern": assessment.pattern,
                "outage_days": len(assessment.outage_days),
                "expected_pattern": expected_pattern,
                "correct": assessment.pattern == expected_pattern,
            })
    summary = {}
    for case, rows in results.items():
        summary[case] = {
            "runs": len(rows),
            "correct": sum(row["correct"] for row in rows),
            "detection_rate": sum(row["correct"] for row in rows) / len(rows),
            "false_alarm_rate": (
                sum(row["pattern"] != "no_pattern" for row in rows) / len(rows)
                if case in ("healthy", "outage") else None
            ),
            "outage_count_distribution": sorted({row["outage_days"] for row in rows}),
        }
    return {"repetitions": repetitions, "cases": summary, "details": results}


def main() -> None:
    output = Path("eval/results/output_gap_eval.json")
    report = run_evaluation()
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    for case, metrics in report["cases"].items():
        print(f"{case}: detection={metrics['detection_rate']:.3f} false_alarm={metrics['false_alarm_rate']}")


if __name__ == "__main__":
    main()
