#!/usr/bin/env python3
"""Validate metrology and A/B procedure invariants for issues #4 and #8."""
from __future__ import annotations

import csv
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def load(root: Path, relative: str) -> list[dict[str, str]]:
    with (root / relative).open(encoding="utf-8", newline="") as handle:
        rows = list(csv.DictReader(handle))
    if not rows:
        raise ValueError(f"empty table: {relative}")
    return rows


def ids(rows: list[dict[str, str]], key: str) -> set[str]:
    result = {row[key] for row in rows}
    if len(result) != len(rows):
        raise ValueError(f"duplicate {key}")
    return result


def split(value: str) -> set[str]:
    return {part.strip() for part in value.split(";") if part.strip()}


def validate_allocations(root: Path) -> None:
    allocations = load(root, "doors/csv/engineering_allocations.csv")
    req_ids = {row["id"] for row in load(root, "doors/csv/system_requirements.csv")}
    case_ids = {row["id"] for row in load(root, "doors/csv/verification_cases.csv")}
    expected = {f"AL-{index:03d}" for index in range(1, 29)}
    if ids(allocations, "allocation_id") != expected:
        raise ValueError("allocation set mismatch")
    for row in allocations:
        if row["evidence_status"] != "Planned":
            raise ValueError(f"{row['allocation_id']}: unsupported evidence status without results")
        for req_id in split(row["requirement_ids"]):
            if req_id not in req_ids:
                raise ValueError(f"{row['allocation_id']}: unknown requirement {req_id}")
        for case_id in split(row["verification_case_ids"]):
            if case_id not in case_ids:
                raise ValueError(f"{row['allocation_id']}: unknown case {case_id}")
        for field in ("model", "units", "owner", "notes"):
            if not row[field].strip():
                raise ValueError(f"{row['allocation_id']}: blank {field}")


def validate_faults(root: Path) -> None:
    faults = load(root, "doors/csv/fault_injection_catalogue.csv")
    req_ids = {row["id"] for row in load(root, "doors/csv/system_requirements.csv")}
    case_ids = {row["id"] for row in load(root, "doors/csv/verification_cases.csv")}
    expected = {f"FI-{index:03d}" for index in range(1, 31)}
    if ids(faults, "fault_id") != expected:
        raise ValueError("fault set mismatch")
    for row in faults:
        if row["evidence_status"] != "Planned":
            raise ValueError(f"{row['fault_id']}: unsupported evidence status")
        if not row["independent_truth"].strip():
            raise ValueError(f"{row['fault_id']}: independent truth is missing")
        for req_id in split(row["linked_requirements"]):
            if req_id not in req_ids:
                raise ValueError(f"{row['fault_id']}: unknown requirement {req_id}")
        for case_id in split(row["linked_cases"]):
            if case_id not in case_ids:
                raise ValueError(f"{row['fault_id']}: unknown case {case_id}")


def validate_cases(root: Path) -> None:
    cases = load(root, "doors/csv/verification_cases.csv")
    case_ids = ids(cases, "id")
    required = {
        "EXP-A-M1-001", "EXP-A-M1-002", "EXP-A-M2-001",
        "EXP-B-M1-001", "EXP-B-M1-002", "EXP-B-M1-003",
        "EXP-B-M2-001", "EXP-B-HIL-001",
    }
    missing = required - case_ids
    if missing:
        raise ValueError(f"missing A/B procedures: {sorted(missing)}")
    for case in cases:
        if case["execution_status"] != "Planned" or case["result_id"]:
            raise ValueError(f"{case['id']}: results are being claimed without evidence")


def validate_metrology_documents(root: Path) -> None:
    plan = (root / "docs/03-budgets/measurement-uncertainty-plan.md").read_text(encoding="utf-8")
    if "Σ_p = J·Σ_q·Jᵀ + Σ_model" not in plan:
        raise ValueError("coordinate covariance model is missing")
    if "Σ_reg = J_reg·Σ_θ·J_regᵀ + Σ_ref + Σ_model" not in plan:
        raise ValueError("registration covariance model is missing")
    for token in ("PASS", "FAIL", "INDETERMINATE", "|b| + U_b", "|b| - U_b"):
        if token not in plan:
            raise ValueError(f"decision rule token missing: {token}")
    if "w(R)≈θR" not in plan or "P_avg = P_peak·τ·f_rep" not in plan:
        raise ValueError("optical far-field or pulse-average model is missing")
    requirements = load(root, "doors/csv/system_requirements.csv")
    settle = next(row for row in requirements if row["id"] == "SYS-006")
    if "угловое отклонение" not in settle["text"] or "скорость" not in settle["text"]:
        raise ValueError("SYS-006 must include both angular deviation and rate")
    track_b = (root / "docs/06-verification/track-b-phase.md").read_text(encoding="utf-8")
    for token in ("256", "126", "RANGE_AMBIGUITY", "Bit-exact", "32 calibrated delay points"):
        if token not in track_b:
            raise ValueError(f"track B procedure is incomplete: {token}")


def validate_all(root: Path = ROOT) -> None:
    validate_allocations(root)
    validate_faults(root)
    validate_cases(root)
    validate_metrology_documents(root)


def main() -> int:
    try:
        validate_all(ROOT)
    except (OSError, KeyError, ValueError) as exc:
        print(f"FAIL: {exc}", file=sys.stderr)
        return 1
    print("PASS: 28 allocations and 30 fault injections with independent truth")
    print("PASS: A/B procedures, covariance and decision rules are complete")
    print("NOTE: planned procedures only; no experimental or HIL result is claimed")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
