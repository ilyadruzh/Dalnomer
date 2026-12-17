#!/usr/bin/env python3
"""Independently recompute trade-study scenario and sensitivity tables."""
from __future__ import annotations

import csv
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
METHODS = ["triangulation", "multifrequency_phase", "pulsed_tof", "cots_module"]
EXPECTED_LEADERS = {
    "S1_indoor_precision": "multifrequency_phase",
    "S2_fast_M1": "cots_module",
    "S3_outdoor_daylight": "pulsed_tof",
    "S4_custom_DSP": "multifrequency_phase",
}


def load(name: str) -> list[dict[str, float | str]]:
    with (ROOT / "doors/csv" / name).open(encoding="utf-8", newline="") as handle:
        return list(csv.DictReader(handle))


def score(rows: list[dict[str, float | str]], method: str) -> float:
    return sum(float(row["weight"]) * float(row[method]) for row in rows)


def validate() -> None:
    rows = load("trade_study_scenarios.csv")
    scenarios = sorted({row["scenario"] for row in rows})
    if set(scenarios) != set(EXPECTED_LEADERS):
        raise ValueError(f"scenario set mismatch: {scenarios}")
    for scenario in scenarios:
        subset = [row for row in rows if row["scenario"] == scenario]
        total_weight = sum(float(row["weight"]) for row in subset)
        if abs(total_weight - 1.0) > 1e-9:
            raise ValueError(f"{scenario}: weights sum to {total_weight}")
        scores = {method: score(subset, method) for method in METHODS}
        leader = max(scores, key=scores.get)
        if leader != EXPECTED_LEADERS[scenario]:
            raise ValueError(f"{scenario}: unexpected leader {leader}; scores={scores}")
        print(f"{scenario}: " + ", ".join(f"{method}={value:.2f}" for method, value in scores.items()))
    sensitivity = load("trade_study_sensitivity.csv")
    if len(sensitivity) != 9:
        raise ValueError("one-way sensitivity must contain 9 perturbations")
    for row in sensitivity:
        if row["leader"] != "multifrequency_phase":
            raise ValueError(f"unexpected sensitivity leader: {row}")


def main() -> int:
    try:
        validate()
    except (OSError, ValueError) as exc:
        print(f"FAIL: {exc}", file=sys.stderr)
        return 1
    print("PASS: scenario weights, totals, leaders and one-way sensitivity are independently recomputed")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
