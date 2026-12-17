#!/usr/bin/env python3
"""Validate M1 dry-run, frozen holdout analysis and TRR decision logic.

PASS below concerns executable software self-tests and current record consistency.
It does not authorize TRR, hardware operation or laser emission.
"""
from __future__ import annotations

import copy
import sys
from pathlib import Path

import jsonschema

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(Path(__file__).resolve().parent))
import m1_evidence as m1
import validate_data_schemas as data_schemas


def validate_all(root: Path = ROOT) -> dict:
    registry = data_schemas.build_registry()
    data_schemas.validate_example_set(registry)

    raw_example = m1.load_json(root / "data/examples/raw-packet-example.json")
    m1.validate_schema("raw-packet-v0.1.json", raw_example, registry)
    raw_report = m1.verify_stream([raw_example], raw_example["configuration"])
    if not raw_report["release_permitted"]:
        raise ValueError(f"valid raw example rejected: {raw_report['error_codes']}")

    doe = m1.load_json(root / "data/examples/m1-doe-freeze-example.json")
    m1.validate_schema("m1-doe-freeze-v0.1.json", doe, registry)
    doe_errors = m1.validate_doe(doe, root=root)
    if doe_errors:
        raise ValueError("; ".join(doe_errors))

    configuration = m1.simulation_configuration(doe["freeze_hash"])
    catalogue = m1.dry_run_catalogue(configuration)
    failed = [case for case in catalogue if not case["pass"]]
    if failed:
        raise ValueError(f"dry-run catalogue failures: {failed}")

    records = m1.make_synthetic_range_records(doe, configuration["config_hash"])
    analysis = m1.analyze_m1_range(doe, records, configuration["config_hash"], root=root)
    if (
        not analysis["analysis_valid"]
        or not analysis["research_only"]
        or analysis["formal_decision"] != "NOT_EVALUATED"
        or analysis["sys_002_assessed"]
        or len(analysis["check_results"]) != len(doe["check_distances_m"])
    ):
        raise ValueError("M1 holdout analysis violated research-only semantics")

    record_path, register_path = m1.current_trr_paths(root)
    record = m1.load_json(record_path)
    register = m1.load_json(register_path)
    m1.validate_schema("trr-gate-record-v0.1.json", record, registry)
    m1.validate_schema("trr-result-register-v0.1.json", register, registry)
    current = m1.evaluate_current_trr(root)
    if current["errors"]:
        raise ValueError(f"current TRR record is inconsistent: {current['errors']}")
    if current["computed_decision"] != "NOT_READY" or current["laser_permit_computed"]:
        raise ValueError("current project must remain TRR_NOT_READY with laser_permit=0")

    synthetic_record, synthetic_register = m1.make_synthetic_complete_trr()
    m1.validate_schema("trr-gate-record-v0.1.json", synthetic_record, registry)
    m1.validate_schema("trr-result-register-v0.1.json", synthetic_register, registry)
    synthetic = m1.evaluate_trr(synthetic_record, synthetic_register, [], [], [], allow_synthetic=True)
    if synthetic["errors"] or synthetic["computed_decision"] != "PASS":
        raise ValueError(f"complete synthetic TRR logic is inconsistent: {synthetic}")

    negative_record = copy.deepcopy(synthetic_record)
    negative_record["gates"][0]["result_ids"] = []
    negative = m1.evaluate_trr(negative_record, synthetic_register, [], [], [], allow_synthetic=True)
    if not negative["errors"] or negative["computed_decision"] != "NOT_READY":
        raise ValueError("TRR mutation without a required result was not rejected")

    return {
        "dry_run_cases": len(catalogue),
        "check_distances": len(analysis["check_results"]),
        "synthetic_records": len(records),
        "current_blockers": len(current["blockers"]),
        "open_safety_tbds": len(m1.open_safety_critical_tbds(root)),
        "pending_residual_decisions": len(m1.pending_residual_decisions(root)),
        "unresolved_residual_risks": len(m1.unresolved_residual_risks(root)),
    }


def main() -> int:
    try:
        result = validate_all(ROOT)
    except (OSError, KeyError, ValueError, jsonschema.ValidationError, jsonschema.SchemaError) as exc:
        print(f"FAIL: {exc}", file=sys.stderr)
        return 1
    print(f"PASS: {result['dry_run_cases']}/{result['dry_run_cases']} synthetic raw/transport fault cases classified")
    print(f"PASS: frozen DOE and research-only holdout analysis, {result['check_distances']} check distances")
    print("PASS: TRR positive/negative decision logic; SIM self-tests are not authorization evidence")
    print(
        "CURRENT: TRR_NOT_READY; LASER_PERMIT=0; "
        f"{result['open_safety_tbds']} conservative safety-critical TBD; "
        f"{result['pending_residual_decisions']} pending residual decisions; "
        f"{result['unresolved_residual_risks']} unresolved residual risks"
    )
    print("NOTE: no hardware, HIL, reference qualification or metrological result is claimed")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
