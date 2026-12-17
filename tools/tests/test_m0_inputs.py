#!/usr/bin/env python3
"""Mutation tests for M0 input decisions, evidence and SRR gate logic."""
from __future__ import annotations

import copy
import sys
import unittest
from pathlib import Path

import jsonschema

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools"))
import m0_inputs as m0
import m1_evidence as m1
import validate_data_schemas as data_schemas
import validate_m0_inputs as readiness


class M0InputTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.registry = data_schemas.build_registry()
        cls.requirement_ids = {row["id"] for row in m1.load_csv(ROOT / "doors/csv/system_requirements.csv")}
        cls.case_ids = {row["id"] for row in m1.load_csv(ROOT / "doors/csv/verification_cases.csv")}
        cls.gate, cls.questions, cls.evidence, cls.tbd = m0.make_synthetic_complete_m0(ROOT)

    def evaluate(self, gate=None, questions=None, evidence=None, tbd=None, allow=True):
        return m0.evaluate_m0(
            copy.deepcopy(gate or self.gate),
            copy.deepcopy(questions or self.questions),
            copy.deepcopy(evidence or self.evidence),
            copy.deepcopy(tbd or self.tbd),
            self.requirement_ids,
            self.case_ids,
            allow_synthetic=allow,
        )

    def aspect(self, questions, aspect_id):
        return m0.aspect_map(questions)[aspect_id]

    def evidence_for(self, evidence, aspect_id):
        return next(item for item in evidence["evidence"] if item["subject_id"] == aspect_id)

    def test_baseline(self) -> None:
        result = readiness.validate_all(ROOT)
        self.assertEqual(18, result["questions"])
        self.assertEqual(25, result["aspects"])
        self.assertEqual(20, result["unanswered"])
        self.assertEqual(5, result["proposed"])
        self.assertEqual(5, result["evidence"])

    def test_current_m0_is_not_ready(self) -> None:
        result = m0.evaluate_current_m0(ROOT)
        self.assertEqual([], result["errors"])
        self.assertEqual("M0_NOT_READY", result["computed_decision"])
        self.assertFalse(result["m1_entry_computed"])

    def test_proposed_customer_answers_do_not_close_m0(self) -> None:
        _, questions_path, evidence_path = m0.current_m0_paths(ROOT)
        questions = m1.load_json(questions_path)
        evidence = m1.load_json(evidence_path)
        proposed = [
            item for question in questions["questions"] for item in question["aspects"]
            if item["decision"]["status"] == "PROPOSED"
        ]
        self.assertEqual(5, len(proposed))
        self.assertEqual(5, len(evidence["evidence"]))
        for item in proposed:
            self.assertEqual("PENDING", item["decision"]["independent_review"]["decision"])
        result = m0.evaluate_current_m0(ROOT)
        self.assertEqual([], result["errors"])
        self.assertEqual("M0_NOT_READY", result["computed_decision"])

    def test_complete_synthetic_m0_has_a_valid_logic_path(self) -> None:
        result = self.evaluate()
        self.assertEqual([], result["errors"])
        self.assertEqual("M0_PASS", result["computed_decision"])
        self.assertTrue(result["m1_entry_computed"])

    def test_accepted_aspect_requires_evidence(self) -> None:
        questions = copy.deepcopy(self.questions)
        self.aspect(questions, "Q-003-RANGE")["decision"]["evidence_ids"] = []
        result = self.evaluate(questions=questions)
        self.assertTrue(any("accepted decision lacks evidence" in error for error in result["errors"]))

    def test_accepted_aspect_rejects_placeholder_value(self) -> None:
        questions = copy.deepcopy(self.questions)
        self.aspect(questions, "Q-002-INDOOR")["decision"]["value"] = "20 m TBC"
        result = self.evaluate(questions=questions)
        self.assertTrue(any("placeholder token" in error for error in result["errors"]))

    def test_accepted_aspect_requires_applicability(self) -> None:
        questions = copy.deepcopy(self.questions)
        self.aspect(questions, "Q-001-JURISDICTION")["decision"]["applicability"] = None
        result = self.evaluate(questions=questions)
        self.assertTrue(any("lacks applicability" in error for error in result["errors"]))

    def test_accepted_aspect_requires_independent_review(self) -> None:
        questions = copy.deepcopy(self.questions)
        self.aspect(questions, "Q-003-BUILDING")["decision"]["independent_review"]["decision"] = "PENDING"
        result = self.evaluate(questions=questions)
        self.assertTrue(any("lacks independent approval" in error for error in result["errors"]))

    def test_evidence_requires_its_own_independent_review(self) -> None:
        evidence = copy.deepcopy(self.evidence)
        self.evidence_for(evidence, "Q-003-RANGE")["independent_review"]["decision"] = "PENDING"
        result = self.evaluate(evidence=evidence)
        self.assertTrue(any("lacks independent approval" in error for error in result["errors"]))

    def test_evidence_subject_must_match_aspect(self) -> None:
        evidence = copy.deepcopy(self.evidence)
        self.evidence_for(evidence, "Q-002-INDOOR")["subject_id"] = "Q-002-OUTDOOR"
        result = self.evaluate(evidence=evidence)
        self.assertTrue(any("wrong subject" in error for error in result["errors"]))

    def test_reference_requires_instrument_evidence_not_customer_statement(self) -> None:
        evidence = copy.deepcopy(self.evidence)
        self.evidence_for(evidence, "Q-012-M1-REFERENCE")["source_type"] = "CUSTOMER_DECISION"
        result = self.evaluate(evidence=evidence)
        self.assertTrue(any("source type CUSTOMER_DECISION is not applicable" in error for error in result["errors"]))

    def test_sim_source_cannot_close_aspect(self) -> None:
        evidence = copy.deepcopy(self.evidence)
        self.evidence_for(evidence, "Q-004-M1-SURFACES")["source_type"] = "SIM"
        result = self.evaluate(evidence=evidence)
        self.assertTrue(any("SIM evidence cannot close" in error for error in result["errors"]))

    def test_parent_tbd_cannot_close_with_open_aspect(self) -> None:
        questions = m0.make_current_question_register()
        evidence = {"schema_version": "0.1.0", "evidence": []}
        tbd = m1.load_csv(ROOT / "doors/csv/tbd_register.csv")
        row = next(item for item in tbd if item["parent_id"] == "Q-002")
        row["status"] = "CLOSED"
        row["closed_at"] = "2026-12-17"
        result = self.evaluate(gate=m0.make_current_gate_record(), questions=questions, evidence=evidence, tbd=tbd)
        self.assertTrue(any("Q-002: parent TBD closed with open aspects" in error for error in result["errors"]))

    def test_all_accepted_aspects_require_closed_parent(self) -> None:
        tbd = copy.deepcopy(self.tbd)
        row = next(item for item in tbd if item["parent_id"] == "Q-002")
        row["status"] = "OPEN_TBD"
        row["closed_at"] = ""
        result = self.evaluate(tbd=tbd)
        self.assertTrue(any("Q-002: all aspects accepted but parent TBD is not CLOSED" in error for error in result["errors"]))

    def test_gate_pass_requires_gate_evidence(self) -> None:
        gate = copy.deepcopy(self.gate)
        gate["gates"][0]["evidence_ids"] = []
        result = self.evaluate(gate=gate)
        self.assertTrue(any("G0-01: PASS without evidence" in error for error in result["errors"]))

    def test_gate_pass_requires_accepted_aspects(self) -> None:
        questions = copy.deepcopy(self.questions)
        self.aspect(questions, "Q-003-RANGE")["decision"]["status"] = "PROPOSED"
        result = self.evaluate(questions=questions)
        self.assertIn("G0-02: unaccepted Q-003-RANGE", result["blockers"])

    def test_gate_rejects_unrelated_evidence(self) -> None:
        gate = copy.deepcopy(self.gate)
        gate["gates"][0]["evidence_ids"] = [self.evidence["evidence"][0]["evidence_id"]]
        result = self.evaluate(gate=gate)
        self.assertTrue(any("unrelated gate evidence" in error for error in result["errors"]))

    def test_m0_rejects_missing_safety_approval(self) -> None:
        gate = copy.deepcopy(self.gate)
        gate["approvals"] = [item for item in gate["approvals"] if item["role"] != "Safety"]
        result = self.evaluate(gate=gate)
        self.assertIn("missing M0 approval: Safety", result["blockers"])

    def test_m0_rejects_shared_approval_person(self) -> None:
        gate = copy.deepcopy(self.gate)
        gate["approvals"][1]["person_id"] = gate["approvals"][0]["person_id"]
        result = self.evaluate(gate=gate)
        self.assertTrue(any("multiple M0 approval roles" in error for error in result["errors"]))

    def test_operational_m0_rejects_synthetic_markers(self) -> None:
        result = self.evaluate(allow=False)
        self.assertTrue(any("synthetic evidence markers" in error for error in result["errors"]))
        self.assertTrue(any("synthetic gate evidence" in error for error in result["errors"]))
        self.assertTrue(any("synthetic M0 approval identity" in error for error in result["errors"]))

    def test_unknown_requirement_is_rejected(self) -> None:
        questions = copy.deepcopy(self.questions)
        self.aspect(questions, "Q-001-JURISDICTION")["linked_requirement_ids"].append("SYS-999")
        result = self.evaluate(questions=questions)
        self.assertTrue(any("unknown requirement SYS-999" in error for error in result["errors"]))

    def test_unknown_case_is_rejected(self) -> None:
        questions = copy.deepcopy(self.questions)
        self.aspect(questions, "Q-001-JURISDICTION")["linked_case_ids"].append("VC-NONEXISTENT")
        result = self.evaluate(questions=questions)
        self.assertTrue(any("unknown verification case VC-NONEXISTENT" in error for error in result["errors"]))

    def test_duplicate_evidence_id_is_rejected(self) -> None:
        evidence = copy.deepcopy(self.evidence)
        evidence["evidence"].append(copy.deepcopy(evidence["evidence"][0]))
        result = self.evaluate(evidence=evidence)
        self.assertIn("duplicate evidence_id", result["errors"])

    def test_tbd_owner_and_gate_must_match(self) -> None:
        questions = copy.deepcopy(self.questions)
        questions["questions"][0]["owner"] = "Not the registered owner"
        result = self.evaluate(questions=questions)
        self.assertTrue(any("owner/closure gate differs" in error for error in result["errors"]))

    def test_schema_rejects_accepted_without_evidence(self) -> None:
        questions = copy.deepcopy(self.questions)
        self.aspect(questions, "Q-003-RANGE")["decision"]["evidence_ids"] = []
        with self.assertRaises(jsonschema.ValidationError):
            m1.validate_schema("m0-question-decisions-v0.1.json", questions, self.registry)

    def test_schema_rejects_unanswered_with_value(self) -> None:
        questions = m0.make_current_question_register()
        questions["questions"][0]["aspects"][0]["decision"]["value"] = "Unconfirmed value"
        with self.assertRaises(jsonschema.ValidationError):
            m1.validate_schema("m0-question-decisions-v0.1.json", questions, self.registry)

    def test_schema_rejects_m0_pass_without_approvals(self) -> None:
        gate = copy.deepcopy(self.gate)
        gate["approvals"] = []
        with self.assertRaises(jsonschema.ValidationError):
            m1.validate_schema("m0-gate-record-v0.1.json", gate, self.registry)

    def test_m1_entry_cannot_contradict_not_ready(self) -> None:
        gate = m0.make_current_gate_record()
        gate["m1_entry_authorized"] = True
        with self.assertRaises(jsonschema.ValidationError):
            m1.validate_schema("m0-gate-record-v0.1.json", gate, self.registry)


if __name__ == "__main__":
    unittest.main()
