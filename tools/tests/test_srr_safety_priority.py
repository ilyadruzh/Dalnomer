#!/usr/bin/env python3
"""Mutation tests for the targeted SRR/Safety validator."""
from __future__ import annotations

import csv
import importlib.util
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SPEC = importlib.util.spec_from_file_location("validate_srr_safety", ROOT / "tools/validate_srr_safety.py")
assert SPEC and SPEC.loader
MODULE = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(MODULE)


def load(relative: str) -> list[dict[str, str]]:
    with (ROOT / relative).open(encoding="utf-8", newline="") as handle:
        return list(csv.DictReader(handle))


class PriorityValidationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.requirements = load("doors/csv/system_requirements.csv")
        cls.cases = load("doors/csv/verification_cases.csv")
        cls.hazards = load("doors/csv/hazards.csv")
        cls.hazard_links = load("doors/csv/hazard_links.csv")
        cls.truth = load("data/safety/safety-truth-table.csv")

    def test_baseline(self) -> None:
        MODULE.validate_phase_coverage(self.requirements, self.cases)
        MODULE.validate_truth_table(self.truth)
        MODULE.validate_hazards(self.hazards, self.hazard_links, self.requirements, self.cases)
        MODULE.validate_building_acceptance(self.requirements, self.cases)
        MODULE.validate_semantic_coverage(self.requirements)

    def test_rejects_wrong_truth_vector(self) -> None:
        mutated = [dict(row) for row in self.truth]
        target = next(row for row in mutated if row["case_id"] == "STT-005")
        target["laser_permit_expected"] = "1"
        with self.assertRaisesRegex(ValueError, "STT-005"):
            MODULE.validate_truth_table(mutated)

    def test_rejects_missing_hazard_coverage(self) -> None:
        mutated = [link for link in self.hazard_links if link["hazard_id"] != "HAZ-004"]
        with self.assertRaisesRegex(ValueError, "HAZ-004"):
            MODULE.validate_hazards(self.hazards, mutated, self.requirements, self.cases)

    def test_rejects_early_formal_verification(self) -> None:
        mutated = [dict(row) for row in self.cases]
        target = next(row for row in mutated if row["id"] == "EXP-M2-001")
        target["phase"] = "M1"
        with self.assertRaisesRegex(ValueError, "SYS-002"):
            MODULE.validate_phase_coverage(self.requirements, mutated)

    def test_rejects_missing_building_threshold(self) -> None:
        mutated = [dict(row) for row in self.requirements]
        target = next(row for row in mutated if row["id"] == "SYS-026")
        target["numeric_criterion"] = "RMS_3D <= 25 мм TBC"
        target["acceptance_criterion"] = target["acceptance_criterion"].replace("20", "25")
        with self.assertRaisesRegex(ValueError, "SYS-026"):
            MODULE.validate_building_acceptance(mutated, self.cases)

    def test_rejects_missing_semantic_child(self) -> None:
        mutated = [row for row in self.requirements if row["id"] != "SYS-033"]
        with self.assertRaisesRegex(ValueError, "SYS-033"):
            MODULE.validate_semantic_coverage(mutated)


if __name__ == "__main__":
    unittest.main()
