#!/usr/bin/env python3
"""Negative tests for run/data schemas and semantic invariants."""
from __future__ import annotations

import importlib.util
import json
import unittest
from pathlib import Path

import jsonschema

ROOT = Path(__file__).resolve().parents[2]
SPEC = importlib.util.spec_from_file_location("validate_data_schemas", ROOT / "tools/validate_data_schemas.py")
assert SPEC and SPEC.loader
MODULE = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(MODULE)


def example(name: str):
    return json.loads((ROOT / "data/examples" / name).read_text(encoding="utf-8"))


class DataSchemaTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.registry = MODULE.build_registry()

    def validate(self, schema_name: str, instance) -> None:
        schema = MODULE.load_json(MODULE.SCHEMAS / schema_name)
        validator = jsonschema.Draft202012Validator(schema, registry=self.registry)
        validator.validate(instance)

    def test_positive_examples(self) -> None:
        MODULE.validate_example_set(self.registry)
        MODULE.validate_semantics()

    def test_rejects_unknown_track(self) -> None:
        instance = example("measurement-run-example.json")
        instance["track"] = "UNKNOWN"
        with self.assertRaises(jsonschema.ValidationError):
            self.validate("measurement-run-v0.1.json", instance)

    def test_rejects_unknown_timebase_event(self) -> None:
        instance = example("measurement-run-example.json")
        instance["timebase"]["timestamp_event"] = "UNKNOWN_EVENT"
        with self.assertRaises(jsonschema.ValidationError):
            self.validate("measurement-run-v0.1.json", instance)

    def test_rejects_unsynchronized_valid_run(self) -> None:
        instance = example("measurement-run-example.json")
        instance["timebase"]["synchronization_status"] = "UNKNOWN"
        with self.assertRaises(jsonschema.ValidationError):
            self.validate("measurement-run-v0.1.json", instance)

    def test_rejects_registration_check_overlap(self) -> None:
        registration = example("registration-example.json")
        registration["check_point_ids"][0] = registration["target_ids"][0]
        with self.assertRaisesRegex(ValueError, "overlap"):
            MODULE.validate_semantics(registration)

    def test_rejects_non_normalized_quaternion(self) -> None:
        with self.assertRaisesRegex(ValueError, "not normalized"):
            MODULE.validate_quaternion([2.0, 0.0, 0.0, 0.0], 2.0)

    def test_rejects_unknown_active_calibration_unit(self) -> None:
        instance = example("calibration-example.json")
        instance["applicability"]["amplitude_unit"] = "UNKNOWN"
        with self.assertRaises(jsonschema.ValidationError):
            self.validate("calibration-envelope-v0.1.json", instance)

    def test_rejects_invalid_schema_document(self) -> None:
        with self.assertRaises(jsonschema.SchemaError):
            jsonschema.Draft202012Validator.check_schema({"type": "object", "properties": {"x": {"minimum": "zero"}}})


if __name__ == "__main__":
    unittest.main()
