#!/usr/bin/env python3
"""Mutation tests for the complete DOORS/QA validator."""
from __future__ import annotations

import csv
import importlib.util
import shutil
import tempfile
import unittest
from pathlib import Path

import jsonschema

ROOT = Path(__file__).resolve().parents[2]
SPEC = importlib.util.spec_from_file_location("validate_traceability", ROOT / "tools/validate_traceability.py")
assert SPEC and SPEC.loader
MODULE = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(MODULE)


def load(name: str) -> list[dict[str, str]]:
    with (ROOT / "doors/csv" / name).open(encoding="utf-8", newline="") as handle:
        return list(csv.DictReader(handle))


def write(path: Path, rows: list[dict[str, str]]) -> None:
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]), quoting=csv.QUOTE_ALL)
        writer.writeheader()
        writer.writerows(rows)


class TraceabilityTests(unittest.TestCase):
    def copy_csv(self, tmp: str) -> Path:
        root = Path(tmp)
        shutil.copytree(ROOT / "doors/csv", root / "doors/csv")
        return root

    def test_baseline(self) -> None:
        audit = MODULE.validate(ROOT)
        self.assertEqual([], audit.errors)

    def test_rejects_empty_tables(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = self.copy_csv(tmp)
            path = root / "doors/csv/system_requirements.csv"
            path.write_text(path.read_text(encoding="utf-8").splitlines()[0] + "\n", encoding="utf-8")
            audit = MODULE.validate(root)
            self.assertTrue(any("empty data set" in error for error in audit.errors))

    def test_rejects_invalid_type(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = self.copy_csv(tmp)
            path = root / "doors/csv/system_requirements.csv"
            rows = load("system_requirements.csv")
            rows[0]["type"] = "Nonsense"
            write(path, rows)
            audit = MODULE.validate(root)
            self.assertTrue(any("invalid type" in error for error in audit.errors))

    def test_rejects_passed_without_result(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = self.copy_csv(tmp)
            path = root / "doors/csv/verification_cases.csv"
            rows = load("verification_cases.csv")
            rows[0]["execution_status"] = "Passed"
            rows[0]["result_id"] = ""
            write(path, rows)
            audit = MODULE.validate(root)
            self.assertTrue(any("without result_id" in error for error in audit.errors))

    def test_rejects_deleted_link_status(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = self.copy_csv(tmp)
            path = root / "doors/csv/requirement_links.csv"
            rows = load("requirement_links.csv")
            rows[0]["status"] = "Deleted"
            write(path, rows)
            audit = MODULE.validate(root)
            self.assertTrue(any("invalid link status" in error for error in audit.errors))

    def test_rejects_uncovered_tbd(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = self.copy_csv(tmp)
            path = root / "doors/csv/tbd_register.csv"
            rows = load("tbd_register.csv")
            rows.pop(0)
            write(path, rows)
            audit = MODULE.validate(root)
            self.assertTrue(any("TBD uncovered" in error for error in audit.errors))

    def test_rejects_risk_rating_mismatch(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = self.copy_csv(tmp)
            path = root / "doors/csv/risks.csv"
            rows = load("risks.csv")
            rows[0]["initial_rating"] = "1 Low"
            write(path, rows)
            audit = MODULE.validate(root)
            self.assertTrue(any("initial_rating mismatch" in error for error in audit.errors))

    def test_rejects_early_verification_phase(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = self.copy_csv(tmp)
            path = root / "doors/csv/verification_cases.csv"
            rows = load("verification_cases.csv")
            for target in rows:
                if target["id"] in {"EXP-M2-001", "EXP-A-M2-001", "EXP-B-M2-001"}:
                    target["phase"] = "M1"
            write(path, rows)
            audit = MODULE.validate(root)
            self.assertTrue(any("due phase" in error for error in audit.errors))

    def test_rejects_invalid_schema_document(self) -> None:
        with self.assertRaises(jsonschema.SchemaError):
            jsonschema.Draft202012Validator.check_schema({"type": "object", "properties": {"x": {"minimum": "zero"}}})


if __name__ == "__main__":
    unittest.main()
