#!/usr/bin/env python3
"""DOORS/QA validation for requirements, links, results, risks, TBD and schemas.

A successful run proves consistency of the exchange model only. It does not prove
semantic requirement quality, hardware safety or measured performance.
"""
from __future__ import annotations

import csv
import re
import sys
from collections import defaultdict
from pathlib import Path

import jsonschema

sys.path.insert(0, str(Path(__file__).resolve().parent))
import validate_data_schemas as data_schemas

ROOT = Path(__file__).resolve().parents[1]
ID_RE = re.compile(r"^(STK|SYS|EXP|VC|R)-[A-Z0-9-]+$")
REQ_TYPES = {
    "Stakeholder", "System", "Subsystem", "Interface", "Safety", "Calibration",
    "Verification", "Configuration", "Data", "Data Quality", "Diagnostics",
    "Environmental", "Timing",
}
APPROVAL = {"Draft", "Reviewed", "Approved", "Baselined", "Rejected"}
IMPLEMENTATION = {"Not started", "In progress", "Implemented"}
VERIFICATION = {"Not started", "Planned", "Running", "Passed", "Failed", "Blocked"}
EXECUTION = {"Planned", "Running", "Passed", "Failed", "Blocked"}
METHODS = {"Inspection", "Analysis", "Test", "Demonstration"}
PRIORITIES = {"Must", "Should", "Could"}
LINK_STATUS = {"Active", "Suspect", "Retired"}
RISK_STATUS = {"Open", "Mitigated", "Accepted", "Closed"}
TBD_STATUS = {"OPEN_TBD", "OPEN_TBC", "OPEN_MIXED", "CLOSED"}


def split_ids(value: str | None) -> list[str]:
    return [part.strip() for part in (value or "").split(";") if part.strip()]


class Audit:
    def __init__(self) -> None:
        self.errors: list[str] = []
        self.warnings: list[str] = []

    def error(self, message: str) -> None:
        self.errors.append(message)

    def warn(self, message: str) -> None:
        self.warnings.append(message)


def load_csv(root: Path, name: str, required: set[str], audit: Audit) -> list[dict[str, str]]:
    path = root / "doors/csv" / name
    try:
        handle = path.open(encoding="utf-8", newline="")
    except OSError as exc:
        audit.error(f"{name}: cannot open: {exc}")
        return []
    with handle:
        reader = csv.DictReader(handle)
        fields = set(reader.fieldnames or [])
        missing = required - fields
        if missing:
            audit.error(f"{name}: missing columns {sorted(missing)}")
        rows = []
        for line, row in enumerate(reader, start=2):
            if None in row:
                audit.error(f"{name}:{line}: extra columns {row[None]}")
                continue
            clean = {key: (value or "").strip() for key, value in row.items() if key is not None}
            for column in required:
                if column in clean and not clean[column] and column not in {"result_id", "child_requirement_ids", "closed_at"}:
                    audit.error(f"{name}:{line}: blank required field {column}")
            rows.append(clean)
        if not rows:
            audit.error(f"{name}: empty data set")
        return rows


def index_unique(rows: list[dict[str, str]], source: str, audit: Audit) -> dict[str, dict[str, str]]:
    result = {}
    for row in rows:
        item_id = row.get("id", "")
        if not ID_RE.match(item_id):
            audit.error(f"{source}: invalid ID {item_id!r}")
        if item_id in result:
            audit.error(f"{source}: duplicate ID {item_id}")
        result[item_id] = row
    return result


def phase_end(value: str, audit: Audit) -> int:
    token = value.split("-")[-1]
    if not token.startswith("M") or not token[1:].isdigit() or not 0 <= int(token[1:]) <= 8:
        audit.error(f"invalid phase: {value}")
        return -1
    return int(token[1:])


def check_methods(value: str, source: str, audit: Audit) -> None:
    for method in value.split("+"):
        if method not in METHODS:
            audit.error(f"{source}: invalid verification method {method!r}")


def validate(root: Path = ROOT) -> Audit:
    audit = Audit()
    needs = index_unique(load_csv(root, "stakeholder_needs.csv", {
        "id", "title", "text", "source", "rationale", "owner", "priority", "approval_status",
        "verification_method", "acceptance_criterion",
    }, audit), "stakeholder_needs.csv", audit)
    requirements = index_unique(load_csv(root, "system_requirements.csv", {
        "id", "title", "text", "type", "source", "rationale", "owner", "priority", "phase",
        "approval_status", "implementation_status", "applicability", "numeric_criterion",
        "verification_method", "acceptance_criterion", "risks", "parent_ids",
        "child_requirement_ids", "verification_ids", "verification_status",
    }, audit), "system_requirements.csv", audit)
    cases = index_unique(load_csv(root, "verification_cases.csv", {
        "id", "title", "requirement_ids", "method", "phase", "execution_status",
        "acceptance_criterion", "procedure", "result_id",
    }, audit), "verification_cases.csv", audit)
    risks = index_unique(load_csv(root, "risks.csv", {
        "id", "title", "cause", "consequence", "severity", "probability", "initial_rating",
        "mitigation", "owner", "status", "linked_requirements", "residual_rating",
    }, audit), "risks.csv", audit)
    allocations = load_csv(root, "engineering_allocations.csv", {
        "allocation_id", "source", "contribution", "model", "units", "owner",
        "requirement_ids", "verification_case_ids", "allocation_target", "measured_value",
        "evidence_status", "notes",
    }, audit)
    faults = load_csv(root, "fault_injection_catalogue.csv", {
        "fault_id", "category", "target_block", "injection", "expected_detection",
        "expected_safe_reaction", "linked_requirements", "linked_cases", "independent_truth",
        "evidence_status",
    }, audit)
    hazards = load_csv(root, "hazards.csv", {
        "id", "title", "category", "severity", "initial_risk", "owner", "safe_state", "status",
    }, audit)
    hazard_links = load_csv(root, "hazard_links.csv", {
        "hazard_id", "requirement_id", "verification_case_id", "control_type", "status", "residual_decision",
    }, audit)
    links = load_csv(root, "requirement_links.csv", {
        "source_id", "target_id", "link_type", "suspect", "status", "comment",
    }, audit)
    tbd = load_csv(root, "tbd_register.csv", {
        "tbd_id", "parent_type", "parent_id", "field", "value_or_status", "owner",
        "closure_gate", "closure_evidence", "status", "created_at", "closed_at", "notes",
    }, audit)

    titles = set()
    for req_id, req in requirements.items():
        if req["title"] in titles:
            audit.error(f"{req_id}: duplicate title {req['title']!r}")
        titles.add(req["title"])
        if not req["text"].startswith("Система должна"):
            audit.error(f"{req_id}: requirement must start with 'Система должна'")
        if req["type"] not in REQ_TYPES:
            audit.error(f"{req_id}: invalid type {req['type']!r}")
        if req["priority"] not in PRIORITIES:
            audit.error(f"{req_id}: invalid priority {req['priority']!r}")
        if req["approval_status"] not in APPROVAL:
            audit.error(f"{req_id}: invalid approval_status {req['approval_status']!r}")
        if req["implementation_status"] not in IMPLEMENTATION:
            audit.error(f"{req_id}: invalid implementation_status {req['implementation_status']!r}")
        if req["verification_status"] not in VERIFICATION:
            audit.error(f"{req_id}: invalid verification_status {req['verification_status']!r}")
        phase_end(req["phase"], audit)
        check_methods(req["verification_method"], req_id, audit)
        if not req["owner"]:
            audit.error(f"{req_id}: no owner")

    for need_id, need in needs.items():
        if need["priority"] not in PRIORITIES:
            audit.error(f"{need_id}: invalid priority")
        if need["approval_status"] not in APPROVAL:
            audit.error(f"{need_id}: invalid approval_status")
        check_methods(need["verification_method"], need_id, audit)

    for case_id, case in cases.items():
        phase_end(case["phase"], audit)
        check_methods(case["method"], case_id, audit)
        if case["execution_status"] not in EXECUTION:
            audit.error(f"{case_id}: invalid execution_status {case['execution_status']!r}")
        if case["execution_status"] in {"Passed", "Failed"} and not case["result_id"]:
            audit.error(f"{case_id}: completed status without result_id")
        if case["execution_status"] == "Planned" and case["result_id"]:
            audit.error(f"{case_id}: result_id exists while status is Planned")

    for risk_id, risk in risks.items():
        if risk["status"] not in RISK_STATUS:
            audit.error(f"{risk_id}: invalid status {risk['status']!r}")
        try:
            severity, probability = int(risk["severity"]), int(risk["probability"])
        except ValueError:
            audit.error(f"{risk_id}: severity/probability must be integers")
            continue
        if not 1 <= severity <= 5 or not 1 <= probability <= 5:
            audit.error(f"{risk_id}: severity/probability outside 1..5")
            continue
        product = severity * probability
        level = "High" if product >= 15 else "Medium" if product >= 8 else "Low"
        if risk["initial_rating"] != f"{product} {level}":
            audit.error(f"{risk_id}: initial_rating mismatch, expected {product} {level}")

    for allocation in allocations:
        for req_id in split_ids(allocation["requirement_ids"]):
            if req_id not in requirements:
                audit.error(f"{allocation['allocation_id']}: unknown requirement {req_id}")
        for case_id in split_ids(allocation["verification_case_ids"]):
            if case_id not in cases:
                audit.error(f"{allocation['allocation_id']}: unknown case {case_id}")
        if allocation["evidence_status"] != "Planned":
            audit.error(f"{allocation['allocation_id']}: unsupported evidence status")

    for fault in faults:
        if not fault["independent_truth"]:
            audit.error(f"{fault['fault_id']}: missing independent truth")
        for req_id in split_ids(fault["linked_requirements"]):
            if req_id not in requirements:
                audit.error(f"{fault['fault_id']}: unknown requirement {req_id}")
        for case_id in split_ids(fault["linked_cases"]):
            if case_id not in cases:
                audit.error(f"{fault['fault_id']}: unknown case {case_id}")

    expected_hazards = {f"HAZ-{index:03d}" for index in range(1, 9)}
    hazard_ids = {row["id"] for row in hazards}
    if hazard_ids != expected_hazards:
        audit.error(f"hazard set mismatch: {sorted(hazard_ids ^ expected_hazards)}")
    hazard_coverage = defaultdict(list)
    for link in hazard_links:
        if link["hazard_id"] not in hazard_ids:
            audit.error(f"unknown hazard link: {link}")
        if link["requirement_id"] not in requirements:
            audit.error(f"unknown requirement in hazard link: {link}")
        if link["verification_case_id"] not in cases:
            audit.error(f"unknown case in hazard link: {link}")
        hazard_coverage[link["hazard_id"]].append(link)
    for hazard_id in expected_hazards:
        if not hazard_coverage[hazard_id]:
            audit.error(f"{hazard_id}: no requirement/test coverage")

    satisfies = defaultdict(set)
    verifies = defaultdict(set)
    need_cover = defaultdict(set)
    case_cover = defaultdict(set)
    seen = set()
    for index, link in enumerate(links, start=2):
        source, target, kind = link["source_id"], link["target_id"], link["link_type"]
        key = (source, target, kind)
        if key in seen:
            audit.error(f"requirement_links.csv:{index}: duplicate link {key}")
        seen.add(key)
        if link["suspect"] not in {"true", "false"}:
            audit.error(f"requirement_links.csv:{index}: invalid suspect {link['suspect']!r}")
        if link["status"] not in LINK_STATUS:
            audit.error(f"requirement_links.csv:{index}: invalid link status {link['status']!r}")
        if kind == "satisfies":
            if source not in requirements or target not in needs:
                audit.error(f"requirement_links.csv:{index}: invalid satisfies {source}->{target}")
            else:
                satisfies[source].add(target)
                need_cover[target].add(source)
        elif kind == "verifies":
            if source not in cases or target not in requirements:
                audit.error(f"requirement_links.csv:{index}: invalid verifies {source}->{target}")
            else:
                verifies[target].add(source)
                case_cover[source].add(target)
        elif kind == "refines":
            if source not in requirements or target not in requirements:
                audit.error(f"requirement_links.csv:{index}: invalid refines {source}->{target}")
        else:
            audit.error(f"requirement_links.csv:{index}: unsupported link type {kind!r}")

    for need_id in needs:
        if not need_cover[need_id]:
            audit.error(f"{need_id}: orphan stakeholder need")

    for req_id, req in requirements.items():
        if set(split_ids(req["parent_ids"])) != satisfies[req_id]:
            audit.error(f"{req_id}: parent_ids != satisfies links")
        verification_ids = set(split_ids(req["verification_ids"]))
        if not verification_ids:
            audit.error(f"{req_id}: no verification procedure")
        if verification_ids != verifies[req_id]:
            audit.error(f"{req_id}: verification_ids != verifies links")
        for child_id in split_ids(req["child_requirement_ids"]):
            if child_id not in requirements:
                audit.error(f"{req_id}: unknown child requirement {child_id}")
        for risk_id in split_ids(req["risks"]):
            if risk_id not in risks:
                audit.error(f"{req_id}: unknown risk {risk_id}")
            elif req_id not in split_ids(risks[risk_id]["linked_requirements"]):
                audit.error(f"{req_id}: missing risk backlink in {risk_id}")
        due = phase_end(req["phase"], audit)
        if not any(phase_end(cases[case_id]["phase"], audit) == due for case_id in verification_ids):
            audit.error(f"{req_id}: no formal verification ending in due phase M{due}")
        if req["verification_status"] == "Passed":
            completed = [case_id for case_id in verification_ids if cases[case_id]["execution_status"] == "Passed" and cases[case_id]["result_id"]]
            if not completed:
                audit.error(f"{req_id}: Passed without completed result evidence")

    for case_id, case in cases.items():
        if set(split_ids(case["requirement_ids"])) != case_cover[case_id]:
            audit.error(f"{case_id}: requirement_ids != verifies links")

    for risk_id, risk in risks.items():
        for req_id in split_ids(risk["linked_requirements"]):
            if req_id not in requirements:
                audit.error(f"{risk_id}: unknown linked requirement {req_id}")
            elif risk_id not in split_ids(requirements[req_id]["risks"]):
                audit.error(f"{risk_id}: missing backlink in {req_id}")

    # Complete TBD coverage: every occurrence in exchange CSVs has one register entry.
    register = {}
    for row in tbd:
        key = (row["notes"], row["parent_id"], row["field"])
        if key in register:
            audit.error(f"tbd_register: duplicate coverage {key}")
        register[key] = row
        if row["status"] not in TBD_STATUS:
            audit.error(f"{row['tbd_id']}: invalid status {row['status']!r}")
        if not row["owner"] or not row["closure_gate"] or not row["closure_evidence"]:
            audit.error(f"{row['tbd_id']}: incomplete closure assignment")
        if row["status"] == "CLOSED" and not row["closed_at"]:
            audit.error(f"{row['tbd_id']}: closed without closed_at")
        if row["status"] != "CLOSED" and row["closed_at"]:
            audit.error(f"{row['tbd_id']}: open with closed_at")
    for path in sorted((root / "doors/csv").glob("*.csv")):
        if path.name == "tbd_register.csv":
            continue
        with path.open(encoding="utf-8", newline="") as handle:
            for row in csv.DictReader(handle):
                parent_id = row.get("id") or row.get("allocation_id") or row.get("fault_id") or row.get("hazard_id")
                for field, value in row.items():
                    if value and re.search(r"\bTBD\b|\bTBC\b", value):
                        key = (path.name, parent_id, field)
                        if key not in register:
                            audit.error(f"TBD uncovered: {key}")

    # JSON Schema meta-validation, references, examples and semantic checks.
    try:
        registry = data_schemas.build_registry()
        data_schemas.validate_example_set(registry)
        data_schemas.validate_semantics()
    except (OSError, ValueError, jsonschema.ValidationError, jsonschema.SchemaError) as exc:
        audit.error(f"data schemas: {exc}")

    return audit


def main() -> int:
    audit = validate(ROOT)
    for warning in audit.warnings:
        print(f"WARN: {warning}")
    for error in audit.errors:
        print(f"ERROR: {error}", file=sys.stderr)
    if audit.errors:
        print(f"FAILED: {len(audit.errors)} error(s)", file=sys.stderr)
        return 1
    print("PASS: requirements, links, phases, results, risks, TBD and data schemas are consistent")
    print("NOTE: semantic quality, hardware safety and measured performance are not proven")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
