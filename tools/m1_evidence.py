#!/usr/bin/env python3
"""Reusable M1 dry-run, DOE-freeze and TRR evidence functions.

All bundled vectors are SIM self-tests. They are not hardware, HIL or metrological
results and cannot authorize laser emission.
"""
from __future__ import annotations

import copy
import csv
import hashlib
import json
import math
import zlib
from pathlib import Path

import jsonschema

ROOT = Path(__file__).resolve().parents[1]
SCHEMAS = ROOT / "data/schemas"
GATE_IDS = {f"G1-{index:02d}" for index in range(1, 11)}
APPROVAL_ROLES = {"Safety Lead", "Metrology", "V&V", "Operator"}
GATE_REQUIRED_PROCEDURES = {
    "G1-01": {"M0-SRR"},
    "G1-02": {"VC-SAF-001", "VC-SAF-003", "VC-SAF-004"},
    "G1-03": {"VC-SAF-001"},
    "G1-04": {"VC-SAF-001"},
    "G1-05": {"VC-SAF-001", "VC-DIAG-001"},
    "G1-06": {"VC-DATA-001", "VC-CFG-001"},
    "G1-07": {"EXP-M1-001"},
    "G1-08": {"M1-TRR-PACKAGE"},
    "G1-09": {"M1-RESIDUAL-RISK-ACCEPTANCE"},
    "G1-10": {"M1-ZONE-AND-DRILL"},
}
GATE_OPTIONAL_PROCEDURES = {gate_id: set() for gate_id in GATE_REQUIRED_PROCEDURES}
GATE_OPTIONAL_PROCEDURES["G1-04"] = {"EXP-B-HIL-001"}
PROCEDURE_EVIDENCE_CLASS = {
    "M0-SRR": "INSPECTION",
    "M1-TRR-PACKAGE": "INSPECTION",
    "M1-RESIDUAL-RISK-ACCEPTANCE": "INSPECTION",
    "EXP-B-HIL-001": "HIL",
}


def canonical_bytes(value) -> bytes:
    """Project canonical JSON: sorted keys, UTF-8, no whitespace or NaN.

    This is an explicit project encoding, not a claim of RFC 8785/JCS support.
    """
    return json.dumps(
        value, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False
    ).encode("utf-8")


def sha256_value(value) -> str:
    return hashlib.sha256(canonical_bytes(value)).hexdigest()


def sha256_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def load_json(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def validate_schema(schema_name: str, instance, registry=None) -> None:
    schema = load_json(SCHEMAS / schema_name)
    validator = jsonschema.Draft202012Validator(
        schema, registry=registry, format_checker=jsonschema.FormatChecker()
    )
    validator.validate(instance)


def packet_integrity_content(packet: dict) -> dict:
    return {key: value for key, value in packet.items() if key not in {"crc32", "raw_hash"}}


def packet_crc32(packet: dict) -> str:
    return f"{zlib.crc32(canonical_bytes(packet_integrity_content(packet))) & 0xFFFFFFFF:08x}"


def packet_raw_hash(packet: dict) -> str:
    return hashlib.sha256(canonical_bytes(packet_integrity_content(packet))).hexdigest()


def reseal_packet(packet: dict) -> dict:
    sealed = copy.deepcopy(packet)
    sealed["crc32"] = packet_crc32(sealed)
    sealed["raw_hash"] = packet_raw_hash(sealed)
    return sealed


def make_packet(
    sequence: int,
    timestamp_ns: int,
    configuration: dict,
    payload: dict | None = None,
    run_id: str = "RUN-SIM-M1",
) -> dict:
    packet = {
        "schema_version": "0.1.0",
        "packet_id": f"PKT-SIM-{sequence:04d}",
        "run_id": run_id,
        "experiment_id": "VC-DATA-001",
        "track": "A",
        "sequence": sequence,
        "timestamp_ns": timestamp_ns,
        "configuration": copy.deepcopy(configuration),
        "payload_encoding": "JSON_CANONICAL_V1",
        "payload": payload or {"raw_range_m": 1.0 + sequence / 1000, "amplitude": 100 + sequence},
    }
    return reseal_packet(packet)


def simulation_configuration(doe_freeze_hash: str | None = None) -> dict:
    return {
        "fpga_version": "SIM-FPGA-NOT-HARDWARE",
        "software_version": "SIM-SOFTWARE",
        "configuration_version": "CFG-SIM-M1",
        "calibration_version": "CAL-SIM-NOT-CALIBRATED",
        "frame_conventions_version": "FRAMES-SIM-1",
        "config_hash": "11" * 32,
        "doe_freeze_hash": doe_freeze_hash or "22" * 32,
    }


def synthetic_packets(configuration: dict, count: int = 6) -> list[dict]:
    return [make_packet(index, 1_000_000 + index * 1000, configuration) for index in range(count)]


def verify_stream(
    packets: list[dict], expected_configuration: dict, expected_run_id: str | None = None
) -> dict:
    """Classify a raw stream without repairing or hiding transport faults.

    Every received packet remains in the archive report. `accepted` means only that
    the individual packet passed all checks; any stream error prohibits release.
    """
    errors: list[dict] = []
    archive: list[dict] = []
    seen_sequences: set[int] = set()
    expected_sequence = 0
    previous_timestamp: int | None = None
    run_id = expected_run_id
    raw_validator = jsonschema.Draft202012Validator(load_json(SCHEMAS / "raw-packet-v0.1.json"))

    for position, original in enumerate(packets):
        packet = copy.deepcopy(original)
        packet_errors: list[dict] = []

        def reject(code: str, detail: str) -> None:
            packet_errors.append({
                "code": code,
                "position": position,
                "packet_id": packet.get("packet_id"),
                "sequence": packet.get("sequence"),
                "detail": detail,
            })

        schema_errors = sorted(raw_validator.iter_errors(packet), key=lambda item: list(item.path))
        if schema_errors:
            for error in schema_errors:
                reject("SCHEMA_ERROR", error.message)
            errors.extend(packet_errors)
            archive.append({"position": position, "packet": packet, "accepted": False,
                            "error_codes": sorted({item["code"] for item in packet_errors})})
            continue

        sequence = packet["sequence"]
        timestamp = packet["timestamp_ns"]
        if run_id is None:
            run_id = packet["run_id"]
        elif packet["run_id"] != run_id:
            reject("RUN_MISMATCH", f"expected {run_id}, got {packet['run_id']}")
        if packet["configuration"] != expected_configuration:
            reject("CONFIG_MISMATCH", "packet configuration differs from the frozen run configuration")
        if packet["crc32"] != packet_crc32(packet):
            reject("CRC_MISMATCH", "canonical packet CRC-32 mismatch")
        if packet["raw_hash"] != packet_raw_hash(packet):
            reject("RAW_HASH_MISMATCH", "canonical packet SHA-256 mismatch")

        if sequence in seen_sequences:
            reject("DUPLICATE_SEQUENCE", f"sequence {sequence} already received")
        elif sequence < expected_sequence:
            reject("OUT_OF_ORDER", f"sequence {sequence} arrived after {expected_sequence - 1}")
        elif sequence > expected_sequence:
            reject("PACKET_LOSS", f"missing sequences {expected_sequence}..{sequence - 1}")
            expected_sequence = sequence + 1
        else:
            expected_sequence += 1
        seen_sequences.add(sequence)

        if previous_timestamp is not None and timestamp < previous_timestamp:
            reject("TIMESTAMP_REGRESSION", "timestamp moved backwards in transport order")
        previous_timestamp = timestamp

        errors.extend(packet_errors)
        archive.append({
            "position": position,
            "packet": packet,
            "accepted": not packet_errors,
            "error_codes": sorted({item["code"] for item in packet_errors}),
        })

    received = len(packets)
    accepted = sum(1 for item in archive if item["accepted"])
    return {
        "evidence_class": "SIM" if (run_id or "").startswith("RUN-SIM") else "UNCLASSIFIED",
        "run_id": run_id,
        "received": received,
        "accepted": accepted,
        "rejected": received - accepted,
        "errors": errors,
        "error_codes": sorted({item["code"] for item in errors}),
        "release_permitted": received > 0 and not errors and accepted == received,
        "archive": archive,
    }


def dry_run_catalogue(configuration: dict) -> list[dict]:
    clean = synthetic_packets(configuration)
    cases: list[tuple[str, list[dict], str | None]] = []

    cases.append(("CLEAN", clean, None))

    missing = copy.deepcopy(clean)
    del missing[2]
    cases.append(("PACKET_LOSS", missing, "PACKET_LOSS"))

    duplicate = copy.deepcopy(clean)
    duplicate.insert(3, copy.deepcopy(duplicate[2]))
    cases.append(("DUPLICATE_SEQUENCE", duplicate, "DUPLICATE_SEQUENCE"))

    reordered = copy.deepcopy(clean)
    reordered[1], reordered[2] = reordered[2], reordered[1]
    cases.append(("OUT_OF_ORDER", reordered, "OUT_OF_ORDER"))

    crc_fault = copy.deepcopy(clean)
    crc_fault[2]["crc32"] = "00000000" if crc_fault[2]["crc32"] != "00000000" else "ffffffff"
    cases.append(("CRC_CORRUPTION", crc_fault, "CRC_MISMATCH"))

    hash_fault = copy.deepcopy(clean)
    hash_fault[2]["raw_hash"] = "00" * 32
    cases.append(("RAW_HASH_CORRUPTION", hash_fault, "RAW_HASH_MISMATCH"))

    payload_fault = copy.deepcopy(clean)
    payload_fault[2]["payload"]["raw_range_m"] += 0.01
    cases.append(("PAYLOAD_CORRUPTION", payload_fault, "CRC_MISMATCH"))

    config_fault = copy.deepcopy(clean)
    config_fault[2]["configuration"]["configuration_version"] = "CFG-SIM-UNEXPECTED"
    config_fault[2] = reseal_packet(config_fault[2])
    cases.append(("CONFIG_DRIFT", config_fault, "CONFIG_MISMATCH"))

    time_fault = copy.deepcopy(clean)
    time_fault[3]["timestamp_ns"] = time_fault[2]["timestamp_ns"] - 1
    time_fault[3] = reseal_packet(time_fault[3])
    cases.append(("TIMESTAMP_REGRESSION", time_fault, "TIMESTAMP_REGRESSION"))

    unknown_field = copy.deepcopy(clean)
    unknown_field[2]["unclassified_vendor_field"] = 1
    unknown_field[2] = reseal_packet(unknown_field[2])
    cases.append(("UNKNOWN_FIELD", unknown_field, "SCHEMA_ERROR"))

    results = []
    for name, packets, expected_code in cases:
        report = verify_stream(packets, configuration)
        if name == "CLEAN":
            passed = report["release_permitted"] and not report["errors"]
        else:
            passed = expected_code in report["error_codes"] and not report["release_permitted"]
        results.append({
            "case_id": f"DRY-{name}",
            "expected_code": expected_code,
            "observed_codes": report["error_codes"],
            "release_permitted": report["release_permitted"],
            "pass": passed,
        })
    return results


def doe_integrity_content(doe: dict) -> dict:
    return {key: value for key, value in doe.items() if key != "freeze_hash"}


def compute_doe_freeze_hash(doe: dict) -> str:
    return sha256_value(doe_integrity_content(doe))


def make_synthetic_doe(script_sha256: str) -> dict:
    doe = {
        "schema_version": "0.1.0",
        "doe_id": "DOE-SIM-M1-RANGE-1",
        "experiment_id": "EXP-M1-002",
        "track": "A",
        "evidence_class": "SIM",
        "approval_status": "DRAFT",
        "status": "FROZEN",
        "execution_stage": "CONFIRM",
        "range_m": {"min": 1.0, "max": 20.0},
        "calibration_distances_m": [1.0, 1.5, 2.0, 3.0, 4.0, 5.0, 7.5, 10.0, 12.5, 15.0, 17.5, 20.0],
        "check_distances_m": [1.25, 2.5, 3.5, 4.5, 6.0, 8.5, 11.0, 13.5, 16.0, 18.5],
        "control_return_distances_m": [1.0, 5.0, 10.0, 20.0],
        "min_repeats_per_condition": 30,
        "order": ["ASCENDING", "DESCENDING", "RANDOMIZED_BLOCKS"],
        "randomization_seed_reference": "SIM-SEED-REFERENCE-NOT-AN-EXPERIMENT",
        "acceptance_references": [
            "doors/csv/verification_cases.csv#EXP-M1-002",
            "docs/06-verification/first-experiments.md#3-exp-m1-002--диапазон-и-исследовательская-оценка-смещения",
        ],
        "invalidity_criteria": [
            "CHECK data influenced a correction or threshold",
            "reference or configuration changed without a new frozen identity",
            "required raw or environment evidence is incomplete",
        ],
        "outlier_rule": "No automatic statistical deletion; preserve primary analysis and document any justified exclusion.",
        "analysis": {
            "analysis_id": "AN-SIM-M1-RESEARCH-1",
            "script_uri": "tools/m1_evidence.py",
            "script_sha256": script_sha256,
            "method": "RESEARCH_STATS_ONLY",
            "research_only": True,
            "formal_decision": "NOT_EVALUATED",
            "check_data_for_fitting": False,
        },
    }
    doe["freeze_hash"] = compute_doe_freeze_hash(doe)
    return doe


def validate_doe(doe: dict, root: Path = ROOT, check_script_hash: bool = True) -> list[str]:
    errors: list[str] = []
    calibration = doe["calibration_distances_m"]
    checks = doe["check_distances_m"]
    controls = doe["control_return_distances_m"]
    lower, upper = doe["range_m"]["min"], doe["range_m"]["max"]
    if lower >= upper:
        errors.append("DOE range is empty or reversed")
    for label, values in (("calibration", calibration), ("check", checks), ("control", controls)):
        if values != sorted(values):
            errors.append(f"DOE {label} distances are not sorted")
        if len(values) != len(set(values)):
            errors.append(f"DOE {label} distances are not unique")
        if any(value < lower or value > upper for value in values):
            errors.append(f"DOE {label} distance outside range")
    overlap = set(calibration) & set(checks)
    if overlap:
        errors.append(f"calibration/check overlap: {sorted(overlap)}")
    if not set(controls).issubset(calibration):
        errors.append("control returns must reference calibration distances")
    if set(doe["order"]) != {"ASCENDING", "DESCENDING", "RANDOMIZED_BLOCKS"}:
        errors.append("DOE order must contain ascending, descending and randomized blocks")
    if doe["execution_stage"] == "CONFIRM":
        if doe["status"] != "FROZEN":
            errors.append("CONFIRM requires FROZEN DOE")
        if doe["min_repeats_per_condition"] < 30:
            errors.append("CONFIRM requires at least 30 repeats before precision analysis")
    if doe["evidence_class"] == "EXP" and doe["approval_status"] != "APPROVED":
        errors.append("EXP DOE requires APPROVED status")
    expected_hash = compute_doe_freeze_hash(doe)
    if doe["freeze_hash"] != expected_hash:
        errors.append("DOE freeze_hash mismatch")
    if check_script_hash:
        script_path = root / doe["analysis"]["script_uri"]
        if not script_path.is_file():
            errors.append(f"analysis script is missing: {script_path}")
        elif doe["analysis"]["script_sha256"] != sha256_file(script_path):
            errors.append("analysis script hash mismatch; a new freeze is required")
    if doe["analysis"]["check_data_for_fitting"] is not False:
        errors.append("check data must not be used for fitting")
    if doe["analysis"]["formal_decision"] != "NOT_EVALUATED" or not doe["analysis"]["research_only"]:
        errors.append("M1 range analysis must remain research-only")
    return errors


def make_synthetic_range_records(doe: dict, config_hash: str) -> list[dict]:
    records: list[dict] = []
    groups = [
        ("CALIBRATION", doe["calibration_distances_m"], doe["min_repeats_per_condition"]),
        ("CHECK", doe["check_distances_m"], doe["min_repeats_per_condition"]),
        ("CONTROL", doe["control_return_distances_m"], 5),
    ]
    index = 0
    for role, distances, repeats in groups:
        for distance in distances:
            for repeat in range(repeats):
                error_m = 0.0004 * distance + 0.0015 * math.sin((repeat + 1) * 0.7 + distance)
                records.append({
                    "measurement_id": f"SIM-{role}-{index:04d}",
                    "run_id": "RUN-SIM-M1-RANGE",
                    "evidence_class": "SIM",
                    "stage": doe["execution_stage"],
                    "set_role": role,
                    "nominal_distance_m": distance,
                    "reference_range_m": distance,
                    "measured_range_m": distance + error_m,
                    "doe_freeze_hash": doe["freeze_hash"],
                    "config_hash": config_hash,
                    "valid": True,
                    "invalidity_flags": [],
                })
                index += 1
    return records


def _statistics(errors_mm: list[float]) -> dict:
    if not errors_mm:
        return {"n_valid": 0, "bias_mm": None, "sample_std_mm": None, "rms_mm": None, "max_abs_mm": None}
    n = len(errors_mm)
    mean = sum(errors_mm) / n
    variance = sum((value - mean) ** 2 for value in errors_mm) / (n - 1) if n > 1 else None
    return {
        "n_valid": n,
        "bias_mm": mean,
        "sample_std_mm": math.sqrt(variance) if variance is not None else None,
        "rms_mm": math.sqrt(sum(value * value for value in errors_mm) / n),
        "max_abs_mm": max(abs(value) for value in errors_mm),
    }


def analyze_m1_range(
    doe: dict,
    records: list[dict],
    expected_config_hash: str,
    root: Path = ROOT,
) -> dict:
    """Research statistics on frozen CHECK records; never a SYS-002 decision."""
    doe_errors = validate_doe(doe, root=root)
    if doe_errors:
        raise ValueError("; ".join(doe_errors))
    if not records:
        raise ValueError("no range records")

    allowed = {
        "CALIBRATION": set(doe["calibration_distances_m"]),
        "CHECK": set(doe["check_distances_m"]),
        "CONTROL": set(doe["control_return_distances_m"]),
    }
    counts: dict[tuple[str, float], int] = {}
    grouped_errors: dict[float, list[float]] = {value: [] for value in doe["check_distances_m"]}
    invalid_counts: dict[float, int] = {value: 0 for value in doe["check_distances_m"]}
    seen_ids: set[str] = set()

    for record in records:
        measurement_id = record["measurement_id"]
        if measurement_id in seen_ids:
            raise ValueError(f"duplicate measurement_id: {measurement_id}")
        seen_ids.add(measurement_id)
        if record["doe_freeze_hash"] != doe["freeze_hash"]:
            raise ValueError(f"{measurement_id}: DOE identity mismatch")
        if record["config_hash"] != expected_config_hash:
            raise ValueError(f"{measurement_id}: configuration mismatch")
        if record["stage"] != doe["execution_stage"]:
            raise ValueError(f"{measurement_id}: pilot/confirm stage mismatch")
        if record["evidence_class"] != doe["evidence_class"]:
            raise ValueError(f"{measurement_id}: evidence class mismatch")
        role = record["set_role"]
        distance = record["nominal_distance_m"]
        if role not in allowed or distance not in allowed[role]:
            raise ValueError(f"{measurement_id}: set role/distance is outside frozen DOE")
        counts[(role, distance)] = counts.get((role, distance), 0) + 1
        if not isinstance(record["valid"], bool):
            raise ValueError(f"{measurement_id}: valid must be boolean")
        if record["valid"] and record["invalidity_flags"]:
            raise ValueError(f"{measurement_id}: valid record has invalidity flags")
        if not record["valid"] and not record["invalidity_flags"]:
            raise ValueError(f"{measurement_id}: invalid record lacks a reason")
        if role == "CHECK":
            if record["valid"]:
                grouped_errors[distance].append((record["measured_range_m"] - record["reference_range_m"]) * 1000.0)
            else:
                invalid_counts[distance] += 1

    for role in ("CALIBRATION", "CHECK"):
        for distance in allowed[role]:
            actual = counts.get((role, distance), 0)
            if actual < doe["min_repeats_per_condition"]:
                raise ValueError(f"insufficient repeats for {role} {distance} m: {actual}")
    for distance in allowed["CONTROL"]:
        if counts.get(("CONTROL", distance), 0) < 1:
            raise ValueError(f"missing control return at {distance} m")

    check_results = []
    for distance in doe["check_distances_m"]:
        errors_mm = grouped_errors[distance]
        total = counts.get(("CHECK", distance), 0)
        stats = _statistics(errors_mm)
        stats.update({
            "distance_m": distance,
            "n_total": total,
            "n_invalid": invalid_counts[distance],
            "valid_rate": stats["n_valid"] / total if total else 0.0,
        })
        check_results.append(stats)

    return {
        "evidence_class": doe["evidence_class"],
        "research_only": True,
        "formal_decision": "NOT_EVALUATED",
        "sys_002_assessed": False,
        "check_data_for_fitting": False,
        "outliers_removed": 0,
        "analysis_valid": True,
        "doe_freeze_hash": doe["freeze_hash"],
        "config_hash": expected_config_hash,
        "records_sha256": sha256_value(records),
        "calibration_record_count": sum(count for (role, _), count in counts.items() if role == "CALIBRATION"),
        "control_record_count": sum(count for (role, _), count in counts.items() if role == "CONTROL"),
        "check_results": check_results,
        "limitations": [
            "Synthetic SIM output is a software self-test, not an experiment.",
            "No calibration fit, formal uncertainty budget or SYS-002 acceptance is performed.",
            "Invalid records remain visible through n_invalid and valid_rate.",
        ],
    }


def load_csv(path: Path) -> list[dict[str, str]]:
    with path.open(encoding="utf-8", newline="") as handle:
        return list(csv.DictReader(handle))


def open_safety_critical_tbds(root: Path = ROOT) -> list[str]:
    """Conservative M1 rule until an explicit criticality review exists.

    A TBD is included when its requirement is hazard-linked or linked to a risk
    with initial severity >=4. This intentionally avoids false safety closure.
    """
    requirements = {row["id"]: row for row in load_csv(root / "doors/csv/system_requirements.csv")}
    hazard_requirements = {
        row["requirement_id"] for row in load_csv(root / "doors/csv/hazard_links.csv")
    }
    high_severity_requirements = {
        req_id
        for row in load_csv(root / "doors/csv/risks.csv")
        if int(row["severity"]) >= 4
        for req_id in row["linked_requirements"].split(";") if req_id
    }
    watched = hazard_requirements | high_severity_requirements
    result = []
    for row in load_csv(root / "doors/csv/tbd_register.csv"):
        if (
            row["closure_gate"] == "M1-TRR"
            and row["status"] != "CLOSED"
            and row["parent_id"] in requirements
            and row["parent_id"] in watched
        ):
            result.append(row["tbd_id"])
    return sorted(result)


def unresolved_residual_risks(root: Path = ROOT) -> list[str]:
    result = []
    for row in load_csv(root / "doors/csv/risks.csv"):
        residual = row["residual_rating"].strip()
        not_accepted = row["status"] not in {"Accepted", "Closed"}
        if not_accepted or residual == "TBD" or residual.startswith("High") or residual.endswith(" High"):
            result.append(row["id"])
    return sorted(result)


def pending_residual_decisions(root: Path = ROOT) -> list[str]:
    return [
        f"{row['hazard_id']}:{row['requirement_id']}:{row['verification_case_id']}"
        for row in load_csv(root / "doors/csv/hazard_links.csv")
        if row["residual_decision"] != "Accepted"
    ]


def make_synthetic_complete_trr() -> tuple[dict, dict]:
    gates = []
    results = []
    result_by_procedure: dict[str, str] = {}
    for gate_id in sorted(GATE_REQUIRED_PROCEDURES):
        result_ids = []
        for procedure_id in sorted(GATE_REQUIRED_PROCEDURES[gate_id]):
            if procedure_id not in result_by_procedure:
                result_id = f"RES-SIM-{len(results) + 1:02d}"
                result_by_procedure[procedure_id] = result_id
                results.append({
                    "result_id": result_id,
                    "procedure_id": procedure_id,
                    "status": "Passed",
                    "evidence_class": PROCEDURE_EVIDENCE_CLASS.get(procedure_id, "EXP"),
                    "configuration_version": "CFG-SIM-COMPLETE",
                    "config_hash": "33" * 32,
                    "raw_hashes": ["44" * 32],
                    "report_uri": f"test://trr/result/{len(results) + 1:02d}",
                    "independent_review": {
                        "reviewer_id": "SIM-INDEPENDENT-REVIEWER",
                        "reviewed_at": "2026-12-17T00:00:00Z",
                        "decision": "APPROVE",
                    },
                })
            result_ids.append(result_by_procedure[procedure_id])
        gates.append({
            "gate_id": gate_id,
            "status": "PASS",
            "preparation_refs": ["SIM-ONLY"],
            "result_ids": result_ids,
        })
    record = {
        "schema_version": "0.1.0",
        "gate_id": "M1-TRR",
        "baseline_commit": "aa" * 20,
        "m0_gate": "PASS",
        "gates": gates,
        "overall_decision": "PASS",
        "laser_permit": True,
        "approvals": [
            {
                "role": role,
                "person_id": f"SIM-{role.upper().replace(' ', '-')}",
                "decision": "APPROVE",
                "signed_at": "2026-12-17T00:00:00Z",
                "signature_reference": f"test://signature/{index}",
            }
            for index, role in enumerate(sorted(APPROVAL_ROLES))
        ],
        "blocking_issue_ids": [],
    }
    return record, {"schema_version": "0.1.0", "results": results}


def evaluate_trr(
    record: dict,
    result_register: dict,
    open_safety_tbd_ids: list[str],
    pending_decisions: list[str],
    unresolved_risks: list[str],
    allow_synthetic: bool = False,
) -> dict:
    errors: list[str] = []
    blockers: list[str] = []
    gates = record["gates"]
    gate_map = {gate["gate_id"]: gate for gate in gates}
    if len(gate_map) != len(gates):
        errors.append("duplicate G1 gate ID")
    if set(gate_map) != GATE_IDS:
        errors.append(f"G1 gate set mismatch: {sorted(set(gate_map) ^ GATE_IDS)}")

    results = result_register["results"]
    result_map = {result["result_id"]: result for result in results}
    if len(result_map) != len(results):
        errors.append("duplicate result_id in result register")

    for gate_id in sorted(GATE_IDS & set(gate_map)):
        gate = gate_map[gate_id]
        result_ids = gate["result_ids"]
        if gate["status"] == "PASS":
            if not result_ids:
                errors.append(f"{gate_id}: PASS without result_id")
            covered_procedures: set[str] = set()
            allowed_procedures = GATE_REQUIRED_PROCEDURES[gate_id] | GATE_OPTIONAL_PROCEDURES[gate_id]
            for result_id in result_ids:
                result = result_map.get(result_id)
                if result is None:
                    errors.append(f"{gate_id}: unknown result {result_id}")
                    continue
                procedure_id = result["procedure_id"]
                if procedure_id not in allowed_procedures:
                    errors.append(f"{gate_id}: result {result_id} has unrelated procedure {procedure_id}")
                else:
                    covered_procedures.add(procedure_id)
                if result["status"] != "Passed":
                    errors.append(f"{gate_id}: result {result_id} is not Passed")
                if result["evidence_class"] == "SIM":
                    errors.append(f"{gate_id}: SIM result cannot authorize TRR")
                if not allow_synthetic and (
                    result_id.startswith("RES-SIM")
                    or result["report_uri"].startswith("test://")
                    or result["independent_review"]["reviewer_id"].startswith("SIM-")
                    or "SIM" in result["configuration_version"]
                ):
                    errors.append(f"{gate_id}: synthetic identifiers cannot authorize TRR")
                review = result["independent_review"]
                if review["decision"] != "APPROVE" or not review["reviewer_id"]:
                    errors.append(f"{gate_id}: result {result_id} lacks independent approval")
                if not result["raw_hashes"] or not result["config_hash"]:
                    errors.append(f"{gate_id}: result {result_id} has incomplete evidence chain")
            missing = GATE_REQUIRED_PROCEDURES[gate_id] - covered_procedures
            if missing:
                errors.append(f"{gate_id}: missing required procedure evidence {sorted(missing)}")
        elif gate["status"] == "PLANNED" and result_ids:
            errors.append(f"{gate_id}: PLANNED gate has result_id")
        if gate["status"] != "PASS":
            blockers.append(f"{gate_id}={gate['status']}")

    if record["m0_gate"] != "PASS":
        blockers.append("M0_PASS is absent")
    if not record["baseline_commit"]:
        blockers.append("baseline commit is absent")
    elif not allow_synthetic and record["baseline_commit"] in {"aa" * 20, "00" * 20}:
        errors.append("synthetic baseline commit cannot authorize TRR")
    for issue_id in record["blocking_issue_ids"]:
        blockers.append(f"blocking issue {issue_id}")
    for tbd_id in open_safety_tbd_ids:
        blockers.append(f"open safety-critical {tbd_id}")
    for item in pending_decisions:
        blockers.append(f"pending residual decision {item}")
    for risk_id in unresolved_risks:
        blockers.append(f"unresolved residual risk {risk_id}")

    approvals = record["approvals"]
    approval_map: dict[str, dict] = {}
    person_roles: dict[str, str] = {}
    for approval in approvals:
        role = approval["role"]
        person_id = approval["person_id"]
        if role in approval_map:
            errors.append(f"duplicate approval role {role}")
        if person_id in person_roles and person_roles[person_id] != role:
            errors.append(f"person {person_id} occupies multiple independent approval roles")
        person_roles[person_id] = role
        approval_map[role] = approval
        if approval["decision"] != "APPROVE":
            blockers.append(f"{role} approval={approval['decision']}")
        if not allow_synthetic and (person_id.startswith("SIM-") or approval["signature_reference"].startswith("test://")):
            errors.append(f"synthetic approval identity cannot authorize TRR: {role}")
    for role in sorted(APPROVAL_ROLES - set(approval_map)):
        blockers.append(f"missing approval: {role}")

    computed = "NOT_READY" if blockers or errors else "PASS"
    if record["overall_decision"] != computed:
        errors.append(f"overall_decision={record['overall_decision']} but computed={computed}")
    expected_permit = computed == "PASS"
    if record["laser_permit"] is not expected_permit:
        errors.append("laser_permit does not follow the independently computed decision")
    return {
        "errors": errors,
        "blockers": sorted(set(blockers)),
        "computed_decision": computed,
        "laser_permit_computed": expected_permit,
    }


def result_register_errors(root: Path, register: dict) -> list[str]:
    """Cross-check VC/EXP evidence against the normative verification table."""
    cases = {row["id"]: row for row in load_csv(root / "doors/csv/verification_cases.csv")}
    errors: list[str] = []
    for result in register["results"]:
        procedure_id = result["procedure_id"]
        if not procedure_id.startswith(("VC-", "EXP-")):
            continue
        case = cases.get(procedure_id)
        result_id = result["result_id"]
        if case is None:
            errors.append(f"{result_id}: unknown verification procedure {procedure_id}")
            continue
        if case["execution_status"] != result["status"]:
            errors.append(
                f"{result_id}: status {result['status']} != {procedure_id} {case['execution_status']}"
            )
        if case["result_id"] != result_id:
            errors.append(f"{result_id}: verification_cases result_id mismatch for {procedure_id}")
    return errors


def current_trr_paths(root: Path = ROOT) -> tuple[Path, Path]:
    return root / "data/examples/trr-gate-record-example.json", root / "data/trr/result-register.json"


def evaluate_current_trr(root: Path = ROOT) -> dict:
    record_path, register_path = current_trr_paths(root)
    record = load_json(record_path)
    register = load_json(register_path)
    result = evaluate_trr(
        record,
        register,
        open_safety_critical_tbds(root),
        pending_residual_decisions(root),
        unresolved_residual_risks(root),
    )
    result["errors"].extend(result_register_errors(root, register))
    if result["errors"] and result["computed_decision"] == "PASS":
        result["computed_decision"] = "NOT_READY"
        result["laser_permit_computed"] = False
    return result
