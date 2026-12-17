#!/usr/bin/env python3
"""Executable checks for DAL-FRAMES-001 rotation and registration examples."""
from __future__ import annotations

import math


def matmul(a: list[list[float]], b: list[list[float]]) -> list[list[float]]:
    return [[sum(a[i][k] * b[k][j] for k in range(len(b))) for j in range(len(b[0]))] for i in range(len(a))]


def matvec(a: list[list[float]], x: list[float]) -> list[float]:
    return [sum(row[i] * x[i] for i in range(len(x))) for row in a]


def rz(deg: float) -> list[list[float]]:
    angle = math.radians(deg)
    c, s = math.cos(angle), math.sin(angle)
    return [[c, -s, 0.0], [s, c, 0.0], [0.0, 0.0, 1.0]]


def ry(deg: float) -> list[list[float]]:
    angle = math.radians(deg)
    c, s = math.cos(angle), math.sin(angle)
    return [[c, 0.0, s], [0.0, 1.0, 0.0], [-s, 0.0, c]]


def assert_vector(actual: list[float], expected: list[float], tolerance: float = 1e-9) -> None:
    if len(actual) != len(expected) or any(abs(a - e) > tolerance for a, e in zip(actual, expected)):
        raise ValueError(f"vector mismatch: {actual} != {expected}")


def main() -> int:
    x = [1.0, 0.0, 0.0]
    assert_vector(matvec(rz(90.0), x), [0.0, 1.0, 0.0])
    assert_vector(matvec(ry(-90.0), x), [0.0, 0.0, 1.0])
    combined = matmul(rz(90.0), ry(-90.0))
    assert_vector(matvec(combined, x), [0.0, 0.0, 1.0])
    point_s = [10.0, 20.0, 30.0]
    translation = [100.0, 200.0, 300.0]
    assert_vector([p + t for p, t in zip(point_s, translation)], [110.0, 220.0, 330.0])
    print("PASS: azimuth, elevation, rotation order and station-to-world examples")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
