"""Validate point identities and calculate errors for two real engine exports."""
import argparse
import csv
import json
from math import dist, fsum, isfinite, sqrt
from pathlib import Path

from prepare import sha256

COORDINATE_TOLERANCE_M = 0.001
NORMAL_TOLERANCE = 1e-6


def read_values(path, planned):
    values = {}
    with path.open(newline="", encoding="utf-8-sig") as stream:
        reader = csv.DictReader(stream)
        required = {"id", "x_m", "y_m", "z_m", "nx", "ny", "nz", "lux"}
        missing = required.difference(reader.fieldnames or ())
        if missing:
            raise ValueError(f"{path}: missing measurement columns: {sorted(missing)}")
        for row in reader:
            point_id = row["id"]
            if point_id not in planned or point_id in values:
                raise ValueError(f"{path}: unexpected or duplicate point {point_id!r}")
            point = planned[point_id]
            xyz = [float(row[k]) for k in ("x_m", "y_m", "z_m")]
            normal = [float(row[k]) for k in ("nx", "ny", "nz")]
            lux = float(row["lux"])
            if not (
                dist(xyz, point["xyz_m"]) <= COORDINATE_TOLERANCE_M
                and dist(normal, point["normal"]) <= NORMAL_TOLERANCE
                and isfinite(lux) and lux >= 0
            ):
                raise ValueError(f"{path}: coordinates, normal or lux invalid for {point_id}")
            values[point_id] = lux
    if values.keys() != planned.keys():
        raise ValueError(f"{path}: missing points: {sorted(planned.keys() - values.keys())}")
    return values


def statistics(values):
    average = fsum(values) / len(values)
    minimum = min(values)
    return {"mean_lux": average, "minimum_lux": minimum,
            "uniformity_min_mean": minimum / average if average else None}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("scene", type=Path)
    parser.add_argument("dialux", type=Path)
    parser.add_argument("radiance", type=Path)
    args = parser.parse_args()
    scene = json.loads(args.scene.read_text(encoding="utf-8"))
    planned = {point["id"]: point for point in scene["calculation"]["points"]}
    reference = read_values(args.dialux, planned)
    result = read_values(args.radiance, planned)
    differences = {point_id: result[point_id] - reference[point_id] for point_id in planned}
    n = len(differences)
    print(json.dumps({
        "inputs_sha256": {name: sha256(getattr(args, name)) for name in ("scene", "dialux", "radiance")},
        "point_count": n,
        "coordinate_tolerance_m": COORDINATE_TOLERANCE_M,
        "dialux": statistics(list(reference.values())),
        "radiance": statistics(list(result.values())),
        "bias_lux": fsum(differences.values()) / n,
        "mae_lux": fsum(map(abs, differences.values())) / n,
        "rmse_lux": sqrt(fsum(value**2 for value in differences.values()) / n),
        "max_absolute_error_lux": max(map(abs, differences.values())),
        "points": [{"id": p, "dialux_lux": reference[p], "radiance_lux": result[p],
                    "radiance_minus_dialux_lux": differences[p]} for p in planned],
    }, indent=2, allow_nan=False))


if __name__ == "__main__":
    main()
