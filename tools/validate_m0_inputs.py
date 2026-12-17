#!/usr/bin/env python3
"""Validate M0 question decisions, evidence and computed SRR readiness."""
from __future__ import annotations

import copy
import sys
from pathlib import Path

import jsonschema

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(Path(__file__).resolve().parent))
import m0_inputs as m0
import m1_evidence as m1
import validate_data_schemas as data_schemas


def validate_all(root: Path = ROOT) -> dict:
    registry = data_schemas.build_registry()
    data_schemas.validate_example_set(registry)
    gate_path, questions_path, evidence_path = m0.current_m0_paths(root)
    gate_record = m1.load_json(gate_path)
    questions = m1.load_json(questions_path)
    evidence = m1.load_json(evidence_path)
    m1.validate_schema("m0-gate-record-v0.1.json", gate_record, registry)
    m1.validate_schema("m0-question-decisions-v0.1.json", questions, registry)
    m1.validate_schema("m0-evidence-register-v0.1.json", evidence, registry)

    current = m0.evaluate_current_m0(root)
    if current["errors"]:
        raise ValueError(f"current M0 record is inconsistent: {current['errors']}")
    if current["computed_decision"] != "M0_NOT_READY" or current["m1_entry_computed"]:
        raise ValueError("current project must remain M0_NOT_READY with M1 entry prohibited")

    synthetic_gate, synthetic_questions, synthetic_evidence, synthetic_tbd = m0.make_synthetic_complete_m0(root)
    m1.validate_schema("m0-gate-record-v0.1.json", synthetic_gate, registry)
    m1.validate_schema("m0-question-decisions-v0.1.json", synthetic_questions, registry)
    m1.validate_schema("m0-evidence-register-v0.1.json", synthetic_evidence, registry)
    requirement_ids = {row["id"] for row in m1.load_csv(root / "doors/csv/system_requirements.csv")}
    case_ids = {row["id"] for row in m1.load_csv(root / "doors/csv/verification_cases.csv")}
    synthetic = m0.evaluate_m0(
        synthetic_gate, synthetic_questions, synthetic_evidence, synthetic_tbd,
        requirement_ids, case_ids, allow_synthetic=True,
    )
    if synthetic["errors"] or synthetic["computed_decision"] != "M0_PASS":
        raise ValueError(f"complete synthetic M0 logic is inconsistent: {synthetic}")

    negative_gate = copy.deepcopy(synthetic_gate)
    negative_gate["gates"][0]["evidence_ids"] = []
    negative = m0.evaluate_m0(
        negative_gate, synthetic_questions, synthetic_evidence, synthetic_tbd,
        requirement_ids, case_ids, allow_synthetic=True,
    )
    if not negative["errors"] or negative["computed_decision"] != "M0_NOT_READY":
        raise ValueError("M0 mutation without gate evidence was not rejected")

    aspects = m0.aspect_map(questions)
    unanswered = sum(item["decision"]["status"] == "UNANSWERED" for item in aspects.values())
    proposed = sum(item["decision"]["status"] == "PROPOSED" for item in aspects.values())
    return {
        "questions": len(questions["questions"]),
        "aspects": len(aspects),
        "unanswered": unanswered,
        "proposed": proposed,
        "evidence": len(evidence["evidence"]),
        "current_blockers": len(current["blockers"]),
    }


def main() -> int:
    try:
        result = validate_all(ROOT)
    except (OSError, KeyError, ValueError, jsonschema.ValidationError, jsonschema.SchemaError) as exc:
        print(f"FAIL: {exc}", file=sys.stderr)
        return 1
    print(f"PASS: {result['questions']} questions and {result['aspects']} independently evidenced decision aspects")
    print("PASS: M0 evidence, parent TBD and positive/negative gate decision logic")
    print(
        f"CURRENT: {result['unanswered']} unanswered and {result['proposed']} proposed aspects; "
        f"{result['evidence']} evidence records; {result['current_blockers']} blockers; "
        "M0_NOT_READY; M1_ENTRY_AUTHORIZED=0"
    )
    print("NOTE: no customer answer, independent approval or M0/SRR authorization is claimed")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
