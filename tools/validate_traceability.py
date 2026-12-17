#!/usr/bin/env python3
"""Validate the draft Dalnomer CSV exchange model using only the stdlib.

A successful run proves identifier/reference consistency only. It does not prove
requirement feasibility, test completeness, implementation, or measured accuracy.
"""
from __future__ import annotations

import csv
import json
import re
import sys
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CSV_DIR = ROOT / "doors" / "csv"
ERRORS: list[str] = []
WARNINGS: list[str] = []
ID_RE = re.compile(r"^(STK|SYS|EXP|VC|R)-[A-Z0-9-]+$")


def split_ids(value: str | None) -> list[str]:
    return [item.strip() for item in (value or "").split(";") if item.strip()]


def load_csv(name: str, required: set[str]) -> list[dict[str, str]]:
    path = CSV_DIR / name
    try:
        handle = path.open("r", encoding="utf-8", newline="")
    except OSError as exc:
        ERRORS.append(f"{name}: cannot open: {exc}")
        return []
    with handle:
        reader = csv.DictReader(handle)
        fields = set(reader.fieldnames or [])
        missing = required - fields
        if missing:
            ERRORS.append(f"{name}: missing columns {sorted(missing)}")
        rows: list[dict[str, str]] = []
        for line, row in enumerate(reader, start=2):
            if None in row:
                ERRORS.append(f"{name}:{line}: extra unheaded columns {row[None]}")
                continue
            if any(key is None for key in row):
                ERRORS.append(f"{name}:{line}: malformed row")
                continue
            clean = {key: (value or "").strip() for key, value in row.items()}
            for column in required:
                if column in clean and not clean[column] and column != "result_id":
                    ERRORS.append(f"{name}:{line}: blank required field {column}")
            rows.append(clean)
        return rows


def index_unique(rows: list[dict[str, str]], source: str) -> dict[str, dict[str, str]]:
    result: dict[str, dict[str, str]] = {}
    for row in rows:
        item_id = row.get("id", "")
        if not ID_RE.match(item_id):
            ERRORS.append(f"{source}: invalid ID {item_id!r}")
        if item_id in result:
            ERRORS.append(f"{source}: duplicate ID {item_id}")
        result[item_id] = row
    return result


def main() -> int:
    needs = index_unique(load_csv("stakeholder_needs.csv", {
        "id", "title", "text", "source", "rationale", "owner", "priority",
        "status", "verification_method", "acceptance_criterion"
    }), "stakeholder_needs.csv")
    requirements = index_unique(load_csv("system_requirements.csv", {
        "id", "title", "text", "type", "source", "rationale", "owner", "priority",
        "phase", "status", "applicability", "numeric_criterion", "verification_method",
        "acceptance_criterion", "risks", "parent_ids", "child_ids", "verification_status"
    }), "system_requirements.csv")
    cases = index_unique(load_csv("verification_cases.csv", {
        "id", "title", "requirement_ids", "method", "phase", "status",
        "acceptance_criterion", "procedure", "result_id"
    }), "verification_cases.csv")
    risks = index_unique(load_csv("risks.csv", {
        "id", "title", "cause", "consequence", "severity", "probability",
        "initial_rating", "mitigation", "owner", "status", "linked_requirements",
        "residual_rating"
    }), "risks.csv")

    link_rows = load_csv("requirement_links.csv", {
        "source_id", "target_id", "link_type", "suspect", "status", "comment"
    })

    for group_name, group in (("needs", needs), ("requirements", requirements),
                              ("cases", cases), ("risks", risks)):
        for item_id in group:
            for other_name, other in (("needs", needs), ("requirements", requirements),
                                      ("cases", cases), ("risks", risks)):
                if group_name < other_name and item_id in other:
                    ERRORS.append(f"cross-file duplicate ID {item_id}: {group_name}/{other_name}")

    for req_id, req in requirements.items():
        if not req["text"].startswith("Система должна"):
            ERRORS.append(f"{req_id}: requirement text must start with 'Система должна'")
        for method in req["verification_method"].split("+"):
            if method not in {"Inspection", "Analysis", "Test", "Demonstration"}:
                ERRORS.append(f"{req_id}: unknown verification method {method!r}")
        for risk_id in split_ids(req["risks"]):
            if risk_id not in risks:
                ERRORS.append(f"{req_id}: unknown risk {risk_id}")
        if "TBD" in req["numeric_criterion"] or "TBC" in req["numeric_criterion"]:
            WARNINGS.append(f"{req_id}: open numeric TBD/TBC")

    for case_id, case in cases.items():
        for method in case["method"].split("+"):
            if method not in {"Inspection", "Analysis", "Test", "Demonstration"}:
                ERRORS.append(f"{case_id}: unknown method {method!r}")
        for req_id in split_ids(case["requirement_ids"]):
            if req_id not in requirements:
                ERRORS.append(f"{case_id}: unknown requirement {req_id}")
        if case["status"] in {"Passed", "Failed"} and not case["result_id"]:
            ERRORS.append(f"{case_id}: completed status without result_id")

    for risk_id, risk in risks.items():
        for req_id in split_ids(risk["linked_requirements"]):
            if req_id not in requirements:
                ERRORS.append(f"{risk_id}: unknown linked requirement {req_id}")

    satisfies: dict[str, set[str]] = defaultdict(set)
    need_cover: dict[str, set[str]] = defaultdict(set)
    verifies: dict[str, set[str]] = defaultdict(set)
    case_cover: dict[str, set[str]] = defaultdict(set)
    seen_links: set[tuple[str, str, str]] = set()

    for index, link in enumerate(link_rows, start=2):
        source = link["source_id"]
        target = link["target_id"]
        kind = link["link_type"]
        key = (source, target, kind)
        if key in seen_links:
            ERRORS.append(f"requirement_links.csv:{index}: duplicate link {key}")
        seen_links.add(key)
        if link["suspect"] not in {"true", "false"}:
            ERRORS.append(f"requirement_links.csv:{index}: suspect must be true/false")
        if kind == "satisfies":
            if source not in requirements or target not in needs:
                ERRORS.append(f"requirement_links.csv:{index}: invalid satisfies {source}->{target}")
            else:
                satisfies[source].add(target)
                need_cover[target].add(source)
        elif kind == "verifies":
            if source not in cases or target not in requirements:
                ERRORS.append(f"requirement_links.csv:{index}: invalid verifies {source}->{target}")
            else:
                verifies[target].add(source)
                case_cover[source].add(target)
        else:
            ERRORS.append(f"requirement_links.csv:{index}: unsupported draft link type {kind!r}")

    for need_id in needs:
        if not need_cover[need_id]:
            ERRORS.append(f"{need_id}: orphan stakeholder need")

    for req_id, req in requirements.items():
        parents = set(split_ids(req["parent_ids"]))
        children = set(split_ids(req["child_ids"]))
        req_risks = set(split_ids(req["risks"]))
        if not parents:
            ERRORS.append(f"{req_id}: no parent need")
        if parents != satisfies[req_id]:
            ERRORS.append(f"{req_id}: parent_ids {sorted(parents)} != satisfies {sorted(satisfies[req_id])}")
        if not children:
            ERRORS.append(f"{req_id}: no planned verification")
        if children != verifies[req_id]:
            ERRORS.append(f"{req_id}: child_ids {sorted(children)} != verifies {sorted(verifies[req_id])}")
        for risk_id in req_risks:
            if risk_id in risks:
                reverse = set(split_ids(risks[risk_id]["linked_requirements"]))
                if req_id not in reverse:
                    ERRORS.append(f"{req_id}: missing backlink in {risk_id}")

    for case_id, case in cases.items():
        direct = set(split_ids(case["requirement_ids"]))
        if direct != case_cover[case_id]:
            ERRORS.append(f"{case_id}: requirement_ids != verifies links")

    for risk_id, risk in risks.items():
        for req_id in split_ids(risk["linked_requirements"]):
            if req_id in requirements and risk_id not in set(split_ids(requirements[req_id]["risks"])):
                ERRORS.append(f"{risk_id}: missing backlink in {req_id}")

    schema_path = ROOT / "data" / "schemas" / "point-record-v0.1.json"
    try:
        schema = json.loads(schema_path.read_text(encoding="utf-8"))
        required_point_fields = set(schema["required"])
        expected = {
            "range_m", "azimuth_rad", "elevation_rad", "x_m", "y_m", "z_m",
            "signal_amplitude", "signal_quality", "temperature_c", "timestamp_ns",
            "validity_flags", "station_id", "calibration_version", "fpga_version",
            "software_version", "configuration_version", "raw_reference"
        }
        if not expected <= required_point_fields:
            ERRORS.append("point schema: missing mandatory measurement/diagnostic fields")
    except (OSError, json.JSONDecodeError, KeyError, TypeError) as exc:
        ERRORS.append(f"point schema: invalid: {exc}")

    print(f"Stakeholder needs: {len(needs)}")
    print(f"System requirements: {len(requirements)}")
    print(f"Verification cases: {len(cases)}")
    print(f"Risks: {len(risks)}")
    print(f"Links: {len(link_rows)}")
    print(f"TBD/TBC warnings: {len(WARNINGS)}")
    for warning in WARNINGS:
        print(f"WARN: {warning}")
    if ERRORS:
        for error in ERRORS:
            print(f"ERROR: {error}", file=sys.stderr)
        print(f"FAILED: {len(ERRORS)} structural error(s)", file=sys.stderr)
        return 1
    print("PASS: structural identifiers and traceability are consistent")
    print("NOTE: feasibility, test completeness and measured performance are not proven")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
