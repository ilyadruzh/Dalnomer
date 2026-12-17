#!/usr/bin/env python3
"""Mutation tests for independently recomputed trade-study tables."""
from __future__ import annotations

import csv
import importlib.util
import shutil
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SPEC = importlib.util.spec_from_file_location("validate_trade_study", ROOT / "tools/validate_trade_study.py")
assert SPEC and SPEC.loader
MODULE = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(MODULE)


class TradeStudyTests(unittest.TestCase):
    def test_baseline(self) -> None:
        MODULE.validate()

    def test_rejects_wrong_leader(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            shutil.copytree(ROOT / "doors/csv", root / "doors/csv")
            path = root / "doors/csv/trade_study_sensitivity.csv"
            with path.open(encoding="utf-8", newline="") as handle:
                rows = list(csv.DictReader(handle))
            rows[0]["leader"] = "pulsed_tof"
            with path.open("w", encoding="utf-8", newline="") as handle:
                writer = csv.DictWriter(handle, fieldnames=list(rows[0]), quoting=csv.QUOTE_ALL)
                writer.writeheader()
                writer.writerows(rows)
            with self.assertRaisesRegex(ValueError, "unexpected sensitivity leader"):
                MODULE.ROOT = root
                MODULE.validate()
            MODULE.ROOT = ROOT


if __name__ == "__main__":
    unittest.main()
