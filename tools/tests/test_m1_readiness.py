#!/usr/bin/env python3
"""Baseline and mutation tests for the M1 evidence and TRR toolchain."""
from __future__ import annotations

import copy
import json
import sys
import unittest
from pathlib import Path

import jsonschema

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools"))
import m1_evidence as m1
import validate_data_schemas as data_schemas
import validate_m1_readiness as readiness


class M1ReadinessTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.registry = data_schemas.build_registry()
        cls.doe = m1.load_json(ROOT / "data/examples/m1-doe-freeze-example.json")
        cls.config = m1.simulation_configuration(cls.doe["freeze_hash"])
        cls.records = m1.make_synthetic_range_records(cls.doe, cls.config["config_hash"])

    def reseal_doe(self, doe: dict) -> dict:
        doe["freeze_hash"] = m1.compute_doe_freeze_hash(doe)
        return doe

    def assert_stream_fault(self, mutate, expected_code: str) -> None:
        packets = m1.synthetic_packets(self.config)
        packets = mutate(packets) or packets
        report = m1.verify_stream(packets, self.config)
        self.assertIn(expected_code, report["error_codes"])
        self.assertFalse(report["release_permitted"])
        self.assertEqual(len(packets), len(report["archive"]))

    def test_baseline(self) -> None:
        result = readiness.validate_all(ROOT)
        self.assertEqual(10, result["dry_run_cases"])
        self.assertEqual(10, result["check_distances"])

    def test_clean_stream(self) -> None:
        report = m1.verify_stream(m1.synthetic_packets(self.config), self.config)
        self.assertTrue(report["release_permitted"])
        self.assertEqual([], report["errors"])

    def test_packet_loss(self) -> None:
        self.assert_stream_fault(lambda packets: packets.pop(2) and None, "PACKET_LOSS")

    def test_duplicate_sequence(self) -> None:
        def mutate(packets):
            packets.insert(3, copy.deepcopy(packets[2]))
        self.assert_stream_fault(mutate, "DUPLICATE_SEQUENCE")

    def test_out_of_order(self) -> None:
        def mutate(packets):
            packets[1], packets[2] = packets[2], packets[1]
        self.assert_stream_fault(mutate, "OUT_OF_ORDER")

    def test_crc_corruption(self) -> None:
        def mutate(packets):
            packets[2]["crc32"] = "00000000" if packets[2]["crc32"] != "00000000" else "ffffffff"
        self.assert_stream_fault(mutate, "CRC_MISMATCH")

    def test_raw_hash_corruption(self) -> None:
        def mutate(packets):
            packets[2]["raw_hash"] = "00" * 32
        self.assert_stream_fault(mutate, "RAW_HASH_MISMATCH")

    def test_payload_corruption_is_not_resealed_silently(self) -> None:
        def mutate(packets):
            packets[2]["payload"]["raw_range_m"] += 0.01
        self.assert_stream_fault(mutate, "CRC_MISMATCH")

    def test_configuration_drift(self) -> None:
        def mutate(packets):
            packets[2]["configuration"]["configuration_version"] = "CFG-UNEXPECTED"
            packets[2] = m1.reseal_packet(packets[2])
        self.assert_stream_fault(mutate, "CONFIG_MISMATCH")

    def test_timestamp_regression(self) -> None:
        def mutate(packets):
            packets[3]["timestamp_ns"] = packets[2]["timestamp_ns"] - 1
            packets[3] = m1.reseal_packet(packets[3])
        self.assert_stream_fault(mutate, "TIMESTAMP_REGRESSION")

    def test_unknown_packet_field(self) -> None:
        def mutate(packets):
            packets[2]["unknown_vendor_field"] = 1
            packets[2] = m1.reseal_packet(packets[2])
        self.assert_stream_fault(mutate, "SCHEMA_ERROR")

    def test_doe_rejects_calibration_check_overlap(self) -> None:
        doe = copy.deepcopy(self.doe)
        doe["check_distances_m"][0] = doe["calibration_distances_m"][0]
        self.reseal_doe(doe)
        self.assertTrue(any("overlap" in error for error in m1.validate_doe(doe)))

    def test_doe_rejects_unfrozen_change(self) -> None:
        doe = copy.deepcopy(self.doe)
        doe["acceptance_references"].append("retroactive-change")
        self.assertIn("DOE freeze_hash mismatch", m1.validate_doe(doe))

    def test_doe_rejects_changed_analysis_script(self) -> None:
        doe = copy.deepcopy(self.doe)
        doe["analysis"]["script_sha256"] = "00" * 32
        self.reseal_doe(doe)
        self.assertIn("analysis script hash mismatch; a new freeze is required", m1.validate_doe(doe))

    def test_confirm_requires_frozen_doe(self) -> None:
        doe = copy.deepcopy(self.doe)
        doe["status"] = "DRAFT"
        self.reseal_doe(doe)
        self.assertIn("CONFIRM requires FROZEN DOE", m1.validate_doe(doe))

    def test_exp_doe_requires_approval(self) -> None:
        doe = copy.deepcopy(self.doe)
        doe["evidence_class"] = "EXP"
        self.reseal_doe(doe)
        self.assertIn("EXP DOE requires APPROVED status", m1.validate_doe(doe))

    def test_analysis_rejects_check_role_leakage(self) -> None:
        records = copy.deepcopy(self.records)
        record = next(item for item in records if item["set_role"] == "CHECK")
        record["set_role"] = "CALIBRATION"
        with self.assertRaisesRegex(ValueError, "outside frozen DOE"):
            m1.analyze_m1_range(self.doe, records, self.config["config_hash"])

    def test_analysis_rejects_doe_identity_change(self) -> None:
        records = copy.deepcopy(self.records)
        records[0]["doe_freeze_hash"] = "00" * 32
        with self.assertRaisesRegex(ValueError, "DOE identity mismatch"):
            m1.analyze_m1_range(self.doe, records, self.config["config_hash"])

    def test_analysis_rejects_missing_repeat(self) -> None:
        records = copy.deepcopy(self.records)
        index = next(i for i, item in enumerate(records) if item["set_role"] == "CHECK")
        del records[index]
        with self.assertRaisesRegex(ValueError, "insufficient repeats"):
            m1.analyze_m1_range(self.doe, records, self.config["config_hash"])

    def test_analysis_rejects_configuration_change(self) -> None:
        records = copy.deepcopy(self.records)
        records[0]["config_hash"] = "00" * 32
        with self.assertRaisesRegex(ValueError, "configuration mismatch"):
            m1.analyze_m1_range(self.doe, records, self.config["config_hash"])

    def test_analysis_is_research_only(self) -> None:
        result = m1.analyze_m1_range(self.doe, self.records, self.config["config_hash"])
        self.assertTrue(result["research_only"])
        self.assertEqual("NOT_EVALUATED", result["formal_decision"])
        self.assertFalse(result["sys_002_assessed"])
        self.assertFalse(result["check_data_for_fitting"])
        self.assertEqual(0, result["outliers_removed"])

    def test_invalid_check_record_remains_visible(self) -> None:
        records = copy.deepcopy(self.records)
        record = next(item for item in records if item["set_role"] == "CHECK")
        distance = record["nominal_distance_m"]
        record["valid"] = False
        record["invalidity_flags"] = ["LOW_SNR"]
        result = m1.analyze_m1_range(self.doe, records, self.config["config_hash"])
        summary = next(item for item in result["check_results"] if item["distance_m"] == distance)
        self.assertEqual(1, summary["n_invalid"])
        self.assertEqual(29, summary["n_valid"])
        self.assertAlmostEqual(29 / 30, summary["valid_rate"])

    def test_current_trr_is_not_ready(self) -> None:
        result = m1.evaluate_current_trr(ROOT)
        self.assertEqual([], result["errors"])
        self.assertEqual("NOT_READY", result["computed_decision"])
        self.assertFalse(result["laser_permit_computed"])
        self.assertTrue(result["blockers"])

    def test_complete_synthetic_trr_logic_has_a_valid_path(self) -> None:
        record, register = m1.make_synthetic_complete_trr()
        result = m1.evaluate_trr(record, register, [], [], [], allow_synthetic=True)
        self.assertEqual([], result["errors"])
        self.assertEqual("PASS", result["computed_decision"])

    def test_trr_rejects_pass_without_result(self) -> None:
        record, register = m1.make_synthetic_complete_trr()
        record["gates"][0]["result_ids"] = []
        result = m1.evaluate_trr(record, register, [], [], [], allow_synthetic=True)
        self.assertTrue(any("PASS without result_id" in error for error in result["errors"]))

    def test_trr_rejects_sim_authorization_evidence(self) -> None:
        record, register = m1.make_synthetic_complete_trr()
        register["results"][0]["evidence_class"] = "SIM"
        result = m1.evaluate_trr(record, register, [], [], [], allow_synthetic=True)
        self.assertTrue(any("SIM result cannot authorize TRR" in error for error in result["errors"]))

    def test_trr_rejects_missing_safety_approval(self) -> None:
        record, register = m1.make_synthetic_complete_trr()
        record["approvals"] = [item for item in record["approvals"] if item["role"] != "Safety Lead"]
        result = m1.evaluate_trr(record, register, [], [], [], allow_synthetic=True)
        self.assertIn("missing approval: Safety Lead", result["blockers"])
        self.assertEqual("NOT_READY", result["computed_decision"])

    def test_trr_rejects_open_safety_tbd(self) -> None:
        record, register = m1.make_synthetic_complete_trr()
        result = m1.evaluate_trr(record, register, ["TBD-024"], [], [], allow_synthetic=True)
        self.assertIn("open safety-critical TBD-024", result["blockers"])
        self.assertEqual("NOT_READY", result["computed_decision"])

    def test_trr_rejects_pending_residual_decision(self) -> None:
        record, register = m1.make_synthetic_complete_trr()
        result = m1.evaluate_trr(record, register, [], ["HAZ-001:SYS-013:VC-SAF-001"], [], allow_synthetic=True)
        self.assertEqual("NOT_READY", result["computed_decision"])

    def test_trr_rejects_unresolved_residual_risk(self) -> None:
        record, register = m1.make_synthetic_complete_trr()
        result = m1.evaluate_trr(record, register, [], [], ["R-001"], allow_synthetic=True)
        self.assertEqual("NOT_READY", result["computed_decision"])

    def test_trr_rejects_planned_gate_with_result(self) -> None:
        record, register = m1.make_synthetic_complete_trr()
        record["gates"][0]["status"] = "PLANNED"
        result = m1.evaluate_trr(record, register, [], [], [], allow_synthetic=True)
        self.assertTrue(any("PLANNED gate has result_id" in error for error in result["errors"]))

    def test_trr_rejects_missing_required_procedure_coverage(self) -> None:
        record, register = m1.make_synthetic_complete_trr()
        gate = next(item for item in record["gates"] if item["gate_id"] == "G1-02")
        removed = gate["result_ids"].pop()
        register["results"] = [item for item in register["results"] if item["result_id"] != removed]
        result = m1.evaluate_trr(record, register, [], [], [], allow_synthetic=True)
        self.assertTrue(any("missing required procedure evidence" in error for error in result["errors"]))

    def test_trr_rejects_blocking_issue(self) -> None:
        record, register = m1.make_synthetic_complete_trr()
        record["blocking_issue_ids"] = ["ISSUE-3"]
        result = m1.evaluate_trr(record, register, [], [], [], allow_synthetic=True)
        self.assertIn("blocking issue ISSUE-3", result["blockers"])
        self.assertEqual("NOT_READY", result["computed_decision"])

    def test_trr_rejects_shared_approval_person(self) -> None:
        record, register = m1.make_synthetic_complete_trr()
        record["approvals"][1]["person_id"] = record["approvals"][0]["person_id"]
        result = m1.evaluate_trr(record, register, [], [], [], allow_synthetic=True)
        self.assertTrue(any("multiple independent approval roles" in error for error in result["errors"]))

    def test_operational_trr_rejects_synthetic_markers(self) -> None:
        record, register = m1.make_synthetic_complete_trr()
        result = m1.evaluate_trr(record, register, [], [], [])
        self.assertTrue(any("synthetic identifiers cannot authorize TRR" in error for error in result["errors"]))
        self.assertTrue(any("synthetic approval identity" in error for error in result["errors"]))
        self.assertEqual("NOT_READY", result["computed_decision"])

    def test_result_register_cross_checks_verification_cases(self) -> None:
        _, register = m1.make_synthetic_complete_trr()
        errors = m1.result_register_errors(ROOT, register)
        self.assertTrue(any("status Passed != VC-SAF-001 Planned" in error for error in errors))
        self.assertTrue(any("verification_cases result_id mismatch" in error for error in errors))

    def test_result_schema_rejects_passed_sim(self) -> None:
        _, register = m1.make_synthetic_complete_trr()
        register["results"][0]["evidence_class"] = "SIM"
        with self.assertRaises(jsonschema.ValidationError):
            m1.validate_schema("trr-result-register-v0.1.json", register, self.registry)

    def test_gate_schema_rejects_not_ready_with_laser_permit(self) -> None:
        record = m1.load_json(ROOT / "data/examples/trr-gate-record-example.json")
        record["laser_permit"] = True
        with self.assertRaises(jsonschema.ValidationError):
            m1.validate_schema("trr-gate-record-v0.1.json", record, self.registry)


if __name__ == "__main__":
    unittest.main()
