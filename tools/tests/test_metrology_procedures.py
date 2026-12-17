#!/usr/bin/env python3
"""Mutation tests for metrology and A/B procedure validation."""
from __future__ import annotations

import csv
import importlib.util
import shutil
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SPEC = importlib.util.spec_from_file_location(
    "validate_metrology_procedures", ROOT / "tools/validate_metrology_procedures.py"
)
assert SPEC and SPEC.loader
MODULE = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(MODULE)


def load(relative: str) -> list[dict[str, str]]:
    with (ROOT / relative).open(encoding="utf-8", newline="") as handle:
        return list(csv.DictReader(handle))


class MetrologyProcedureTests(unittest.TestCase):
    def test_baseline(self) -> None:
        MODULE.validate_all(ROOT)

    def test_rejects_missing_independent_truth(self) -> None:
        rows = load("doors/csv/fault_injection_catalogue.csv")
        rows[0]["independent_truth"] = ""
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp) / "doors/csv"
            target.mkdir(parents=True)
            for name in (
                "fault_injection_catalogue.csv", "system_requirements.csv", "verification_cases.csv"
            ):
                shutil.copy(ROOT / "doors/csv" / name, target / name)
            with (target / "fault_injection_catalogue.csv").open("w", encoding="utf-8", newline="") as handle:
                writer = csv.DictWriter(handle, fieldnames=list(rows[0]), quoting=csv.QUOTE_ALL)
                writer.writeheader()
                writer.writerows(rows)
            with self.assertRaisesRegex(ValueError, "FI-001"):
                MODULE.validate_faults(Path(tmp))

    def test_rejects_missing_wrap_procedure(self) -> None:
        rows = [row for row in load("doors/csv/verification_cases.csv") if row["id"] != "EXP-B-M1-003"]
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp) / "doors/csv"
            target.mkdir(parents=True)
            write_path = target / "verification_cases.csv"
            with write_path.open("w", encoding="utf-8", newline="") as handle:
                writer = csv.DictWriter(handle, fieldnames=list(rows[0]), quoting=csv.QUOTE_ALL)
                writer.writeheader()
                writer.writerows(rows)
            with self.assertRaisesRegex(ValueError, "EXP-B-M1-003"):
                MODULE.validate_cases(Path(tmp))

    def test_rejects_unknown_allocation_case(self) -> None:
        rows = load("doors/csv/engineering_allocations.csv")
        rows[0]["verification_case_ids"] = "EXP-NONEXISTENT"
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp) / "doors/csv"
            target.mkdir(parents=True)
            for name in ("engineering_allocations.csv", "system_requirements.csv", "verification_cases.csv"):
                shutil.copy(ROOT / "doors/csv" / name, target / name)
            with (target / "engineering_allocations.csv").open("w", encoding="utf-8", newline="") as handle:
                writer = csv.DictWriter(handle, fieldnames=list(rows[0]), quoting=csv.QUOTE_ALL)
                writer.writeheader()
                writer.writerows(rows)
            with self.assertRaisesRegex(ValueError, "AL-001"):
                MODULE.validate_allocations(Path(tmp))

    def test_rejects_missing_indeterminate_rule(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp) / "docs"
            shutil.copytree(ROOT / "docs", target)
            plan = target / "03-budgets/measurement-uncertainty-plan.md"
            plan.write_text(plan.read_text(encoding="utf-8").replace("INDETERMINATE", "UNKNOWN"), encoding="utf-8")
            requirements = target.parent / "doors/csv"
            requirements.mkdir(parents=True)
            shutil.copy(ROOT / "doors/csv/system_requirements.csv", requirements / "system_requirements.csv")
            shutil.copy(ROOT / "docs/06-verification/track-b-phase.md", target / "06-verification/track-b-phase.md")
            with self.assertRaisesRegex(ValueError, "INDETERMINATE"):
                MODULE.validate_metrology_documents(target.parent)


if __name__ == "__main__":
    unittest.main()
