#!/usr/bin/env python3
"""Targeted SRR/Safety consistency checks for issues #7 and #5.

This suite validates remediation invariants only. It does not replace semantic
review, DOORS import validation, hardware fault injection or metrological V&V.
"""
from __future__ import annotations

import csv
import sys
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def rows(path: Path) -> list[dict[str, str]]:
    with path.open(encoding="utf-8", newline="") as handle:
        result = list(csv.DictReader(handle))
    if not result:
        raise ValueError(f"empty table: {path}")
    return result


def by_id(items: list[dict[str, str]]) -> dict[str, dict[str, str]]:
    result = {}
    for item in items:
        item_id = item["id"]
        if item_id in result:
            raise ValueError(f"duplicate id: {item_id}")
        result[item_id] = item
    return result


def split(value: str) -> set[str]:
    return {part.strip() for part in value.split(";") if part.strip()}


def phase_end(value: str) -> int:
    parts = value.split("-")
    token = parts[-1]
    if not token.startswith("M") or not token[1:].isdigit():
        raise ValueError(f"invalid phase: {value}")
    return int(token[1:])


def validate_phase_coverage(requirements: list[dict[str, str]], cases: list[dict[str, str]]) -> None:
    case_map = by_id(cases)
    errors = []
    for requirement in requirements:
        req_id = requirement["id"]
        due = phase_end(requirement["phase"])
        verification_ids = split(requirement["verification_ids"])
        if not verification_ids:
            errors.append(f"{req_id}: no verification")
            continue
        for case_id in verification_ids:
            if case_id not in case_map:
                errors.append(f"{req_id}: unknown case {case_id}")
                continue
            case = case_map[case_id]
            if req_id not in split(case["requirement_ids"]):
                errors.append(f"{req_id}: missing backlink in {case_id}")
            if phase_end(case["phase"]) < due:
                errors.append(f"{req_id}: {case_id} ends before due phase M{due}")
        if not any(phase_end(case_map[cid]["phase"]) == due for cid in verification_ids if cid in case_map):
            errors.append(f"{req_id}: no formal verification ending in due phase M{due}")
    if errors:
        raise ValueError("phase coverage failed:\n" + "\n".join(errors))


def validate_truth_table(truth_rows: list[dict[str, str]]) -> None:
    errors = []
    for row in truth_rows:
        values = {key: int(row[key]) for key in (
            "mode_valid", "normal_permit", "service_permit", "hw_interlock_ok",
            "motion_ok", "watchdog_ok", "thermal_ok", "psu_ok", "estop_ok",
            "laser_permit_expected",
        )}
        if any(value not in (0, 1) for value in values.values()):
            errors.append(f"{row['case_id']}: non-binary input")
            continue
        common_ok = all(values[key] for key in (
            "hw_interlock_ok", "motion_ok", "watchdog_ok", "thermal_ok", "psu_ok", "estop_ok",
        ))
        normal_path = row["mode"] in {"POINT", "SCAN", "CALIBRATION"} and bool(values["normal_permit"])
        service_path = row["mode"] == "SERVICE" and bool(values["service_permit"])
        permit = int(bool(values["mode_valid"]) and common_ok and (normal_path or service_path))
        if permit != values["laser_permit_expected"]:
            errors.append(f"{row['case_id']}: expected {values['laser_permit_expected']}, model gives {permit}")
        if row["mode"] == "UNKNOWN" and permit:
            errors.append(f"{row['case_id']}: UNKNOWN mode permits laser")
    if errors:
        raise ValueError("safety truth table failed:\n" + "\n".join(errors))


def validate_hazards(hazards: list[dict[str, str]], links: list[dict[str, str]],
                     requirements: list[dict[str, str]], cases: list[dict[str, str]]) -> None:
    hazard_ids = {item["id"] for item in hazards}
    expected = {f"HAZ-{index:03d}" for index in range(1, 9)}
    if hazard_ids != expected:
        raise ValueError(f"hazard set mismatch: {sorted(hazard_ids ^ expected)}")
    req_ids = {item["id"] for item in requirements}
    case_ids = {item["id"] for item in cases}
    coverage: dict[str, list[dict[str, str]]] = defaultdict(list)
    for link in links:
        if link["hazard_id"] not in hazard_ids:
            raise ValueError(f"unknown hazard in link: {link}")
        if link["requirement_id"] not in req_ids:
            raise ValueError(f"unknown requirement in hazard link: {link}")
        if link["verification_case_id"] not in case_ids:
            raise ValueError(f"unknown case in hazard link: {link}")
        coverage[link["hazard_id"]].append(link)
    missing = [hazard for hazard in sorted(expected) if not coverage[hazard]]
    if missing:
        raise ValueError(f"uncovered hazards: {missing}")
    for hazard in sorted(expected):
        if all(link["residual_decision"] != "Pending" for link in coverage[hazard]):
            raise ValueError(f"{hazard}: residual decision must remain Pending without hardware evidence")


def validate_building_acceptance(requirements: list[dict[str, str]], cases: list[dict[str, str]]) -> None:
    req_map = by_id(requirements)
    case_map = by_id(cases)
    for req_id, threshold, aliases in (("SYS-026", "20", ("rms",)), ("SYS-027", "50", ("max", "максим"))):
        req = req_map[req_id]
        if threshold not in req["acceptance_criterion"] or threshold not in req["numeric_criterion"]:
            raise ValueError(f"{req_id}: building threshold {threshold} mm is not explicit")
        if not any(alias in (req["title"] + " " + req["text"]).lower() for alias in aliases):
            raise ValueError(f"{req_id}: required error metric is not explicit")
        if "VC-REG-001" not in split(req["verification_ids"]):
            raise ValueError(f"{req_id}: not linked to VC-REG-001")
        if "check" not in req["acceptance_criterion"].lower():
            raise ValueError(f"{req_id}: independent check points are not explicit")
    reg_text = case_map["VC-REG-001"]["acceptance_criterion"]
    if "20" not in reg_text or "50" not in reg_text or "U_reg" not in reg_text:
        raise ValueError("VC-REG-001: RMS/max/U_reg acceptance is incomplete")


def validate_semantic_coverage(requirements: list[dict[str, str]]) -> None:
    expected = {
        "STK-003": {"SYS-007", "SYS-008", "SYS-026", "SYS-027", "SYS-028"},
        "STK-005": {"SYS-006", "SYS-018", "SYS-029", "SYS-030", "SYS-031", "SYS-032", "SYS-033"},
        "STK-010": {"SYS-021", "SYS-022", "SYS-023", "SYS-034", "SYS-035"},
        "STK-012": {"SYS-025", "SYS-037", "SYS-038"},
        "STK-013": {"SYS-036", "SYS-039", "SYS-040", "SYS-041", "SYS-043"},
    }
    actual: dict[str, set[str]] = defaultdict(set)
    for req in requirements:
        for parent in split(req["parent_ids"]):
            actual[parent].add(req["id"])
    for parent, needed in expected.items():
        missing = needed - actual[parent]
        if missing:
            raise ValueError(f"{parent}: semantic children missing {sorted(missing)}")


def validate_document_text() -> None:
    architecture = (ROOT / "docs/02-architecture/system-architecture.md").read_text(encoding="utf-8")
    safety = (ROOT / "docs/07-safety/initial-risk-and-hazard-log.md").read_text(encoding="utf-8")
    concept = (ROOT / "docs/07-safety/safety-concept-and-truth-table.md").read_text(encoding="utf-8")
    if "снимает laser inhibit" in architecture.lower():
        raise ValueError("unsafe inhibit wording remains")
    if "RX --> RawPacket" not in architecture:
        raise ValueError("raw acquisition path is missing")
    if "Safe -->|LASER_INHIBIT|" not in architecture or "Safe -->|MOTION_DISABLE|" not in architecture:
        raise ValueError("independent safety outputs are missing")
    combined = (safety + concept).replace(" ", "")
    if "ANDSERVICE_AUTHORIZED" in combined:
        raise ValueError("SERVICE_AUTHORIZED remains a universal condition")
    if "NORMAL_PATH" not in concept or "SERVICE_PATH" not in concept:
        raise ValueError("normal/service paths are not separated")


def main() -> int:
    try:
        requirements = rows(ROOT / "doors/csv/system_requirements.csv")
        cases = rows(ROOT / "doors/csv/verification_cases.csv")
        hazards = rows(ROOT / "doors/csv/hazards.csv")
        hazard_links = rows(ROOT / "doors/csv/hazard_links.csv")
        truth = rows(ROOT / "data/safety/safety-truth-table.csv")
        validate_phase_coverage(requirements, cases)
        validate_truth_table(truth)
        validate_hazards(hazards, hazard_links, requirements, cases)
        validate_building_acceptance(requirements, cases)
        validate_semantic_coverage(requirements)
        validate_document_text()
    except (OSError, KeyError, ValueError) as exc:
        print(f"FAIL: {exc}", file=sys.stderr)
        return 1
    print(f"PASS: {len(requirements)} requirements, {len(cases)} verification cases")
    print(f"PASS: {len(hazards)} hazards, {len(hazard_links)} hazard links, {len(truth)} truth vectors")
    print("PASS: due-phase coverage, building acceptance, semantic coverage, raw/safety paths")
    print("NOTE: documentation consistency only; hardware and metrological validation not performed")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
