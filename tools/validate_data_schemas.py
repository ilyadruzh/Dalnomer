#!/usr/bin/env python3
"""Validate JSON Schemas, references and semantic data invariants."""
from __future__ import annotations

import json
import math
import sys
from pathlib import Path

import jsonschema
from referencing import Resource
from referencing.jsonschema import SchemaRegistry

ROOT = Path(__file__).resolve().parents[1]
SCHEMAS = ROOT / "data/schemas"
EXAMPLES = ROOT / "data/examples"


def load_json(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def build_registry() -> SchemaRegistry:
    resources = []
    for path in sorted(SCHEMAS.glob("*.json")):
        document = load_json(path)
        jsonschema.Draft202012Validator.check_schema(document)
        resources.append((document["$id"], Resource.from_contents(document)))
    return SchemaRegistry().with_resources(resources)


def validate_example_set(registry: SchemaRegistry | None = None) -> None:
    registry = registry or build_registry()
    pairs = [
        ("station-envelope-v0.1.json", "station-example.json"),
        ("environment-envelope-v0.1.json", "environment-example.json"),
        ("reference-instrument-v0.1.json", "reference-instrument-example.json"),
        ("point-record-v0.2.json", "point-record-example.json"),
        ("registration-envelope-v0.1.json", "registration-example.json"),
        ("measurement-run-v0.1.json", "measurement-run-example.json"),
        ("calibration-envelope-v0.1.json", "calibration-example.json"),
        ("raw-packet-v0.1.json", "raw-packet-example.json"),
        ("m1-doe-freeze-v0.1.json", "m1-doe-freeze-example.json"),
        ("trr-gate-record-v0.1.json", "trr-gate-record-example.json"),
        ("m0-gate-record-v0.1.json", "m0-gate-record-example.json"),
    ]
    for schema_name, example_name in pairs:
        schema = load_json(SCHEMAS / schema_name)
        validator = jsonschema.Draft202012Validator(schema, registry=registry)
        validator.validate(load_json(EXAMPLES / example_name))


def validate_semantics(registration: dict | None = None) -> None:
    registration = registration or load_json(EXAMPLES / "registration-example.json")
    targets = set(registration["target_ids"])
    checks = set(registration["check_point_ids"])
    overlap = targets & checks
    if overlap:
        raise ValueError(f"registration/check point overlap: {sorted(overlap)}")
    for transform in registration["station_transforms"]:
        validate_quaternion(transform["quaternion_wxyz"], transform["quaternion_norm"])
    calibration = load_json(EXAMPLES / "calibration-example.json")
    for key in ("range_m", "temperature_c", "supply_v", "incidence_angle_rad"):
        bounds = calibration["applicability"][key]
        if bounds["min"] > bounds["max"]:
            raise ValueError(f"calibration range reversed: {key}")


def validate_quaternion(quaternion: list[float], stated_norm: float) -> None:
    if len(quaternion) != 4:
        raise ValueError("quaternion must contain four values")
    norm = math.sqrt(sum(value * value for value in quaternion))
    if abs(norm - 1.0) > 1e-6 or abs(stated_norm - 1.0) > 1e-6 or abs(norm - stated_norm) > 1e-6:
        raise ValueError(f"quaternion is not normalized: computed={norm}, stated={stated_norm}")


def main() -> int:
    try:
        registry = build_registry()
        validate_example_set(registry)
        validate_semantics()
    except (OSError, ValueError, jsonschema.ValidationError, jsonschema.SchemaError) as exc:
        print(f"FAIL: {exc}", file=sys.stderr)
        return 1
    print("PASS: JSON Schema meta-validation, $ref resolution and all positive examples")
    print("PASS: registration/check separation, calibration ranges and quaternion normalization")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
