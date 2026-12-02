"""Recompute and gate the fixed garage benchmark against the locked reference."""
import argparse
import json
from math import fsum, sqrt
from pathlib import Path

from compare import COORDINATE_TOLERANCE_M, NORMAL_TOLERANCE, read_values
from prepare import sha256


def evaluate(profile, scene_path, reference_path, result_path):
    hashes = {key: sha256(path) for key, path in
              (("scene", scene_path), ("reference", reference_path), ("candidate", result_path))}
    if hashes["scene"] != profile["scene_sha256"] or hashes["reference"] != profile["reference_csv_sha256"]:
        raise ValueError("Scene or DIALux reference differs from the locked benchmark")
    if (COORDINATE_TOLERANCE_M != profile["coordinate_tolerance_m"]
            or NORMAL_TOLERANCE != profile["normal_tolerance"]):
        raise ValueError("Benchmark and comparison alignment tolerances disagree")
    scene = json.loads(scene_path.read_text(encoding="utf-8"))
    points = scene["calculation"]["points"]
    coordinate_key = "position_m" if scene["schema_version"] == "1.0" else "xyz_m"
    planned = {point["id"]: {"xyz_m": point[coordinate_key], "normal": point["normal"]}
               for point in points}
    if len(points) != profile["point_count"] or len(planned) != len(points):
        raise ValueError("Benchmark point count or IDs are invalid")
    reference = read_values(reference_path, planned)
    result = read_values(result_path, planned)
    limits = profile["limits_lux"]
    metrics = []
    errors = []
    for point_id, expected in reference.items():
        error = result[point_id] - expected
        limit = min(limits["point_cap"], max(limits["point_floor"],
                                             profile["point_fraction_of_reference"] * expected))
        metrics.append({"id": point_id, "reference_lux": expected, "candidate_lux": result[point_id],
                        "error_lux": error, "limit_lux": limit, "pass": abs(error) <= limit})
        errors.append(error)
    count = len(errors)
    bias = fsum(errors) / count
    aggregates = {"abs_bias": abs(bias), "mae": fsum(map(abs, errors)) / count,
                  "rmse": sqrt(fsum(error * error for error in errors) / count)}
    checks = {key: {"actual_lux": value, "limit_lux": limits[key], "pass": value <= limits[key]}
              for key, value in aggregates.items()}
    passed = all(check["pass"] for check in (*checks.values(), *metrics))
    return {"profile_id": profile["profile_id"], "inputs_sha256": hashes,
            "status": "pass" if passed else "fail", "bias_lux": bias,
            "aggregate_checks": checks, "point_checks": metrics}


def main():
    parser = argparse.ArgumentParser()
    for name in ("profile", "scene", "reference", "candidate"):
        parser.add_argument(name, type=Path)
    args = parser.parse_args()
    profile = json.loads(args.profile.read_text(encoding="utf-8"))
    try:
        report = evaluate(profile, args.scene, args.reference, args.candidate)
    except (ValueError, KeyError, OSError) as error:
        parser.exit(2, f"Invalid benchmark input: {error}\n")
    print(json.dumps(report, indent=2, allow_nan=False))
    return 0 if report["status"] == "pass" else 1


if __name__ == "__main__":
    raise SystemExit(main())
