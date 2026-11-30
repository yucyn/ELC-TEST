"""Normalize a DIALux DXF value chart with a reviewed transcription of vector labels."""
import argparse
import csv
import json
from math import dist
from pathlib import Path
from statistics import mean

import ezdxf

from prepare import sha256


def main():
    parser = argparse.ArgumentParser()
    for name in ("scene", "chart", "review", "csv"):
        parser.add_argument(name, type=Path)
    args = parser.parse_args()
    scene = json.loads(args.scene.read_text(encoding="utf-8"))
    review = json.loads(args.review.read_text(encoding="utf-8"))
    if sha256(args.chart) != review["chart_sha256"]:
        raise ValueError("DXF does not match the reviewed chart")

    document = ezdxf.readfile(args.chart)
    points = scene["calculation"]["points"]
    values = review["labels_lux"]
    if values.keys() != {p["id"] for p in points}:
        raise ValueError("Reviewed labels do not cover exactly the planned point IDs")
    candidates = []
    for entity in document.modelspace().query('POLYLINE[layer=="DLX_CALC"]'):
        mesh_vertices = [v.dxf.location for v in entity.vertices if v.dxf.flags == 192]
        if len(mesh_vertices) == 24:
            candidates.append((entity.dxf.handle, tuple(mean(v[i] for v in mesh_vertices) for i in (0, 1))))
    if len(candidates) != len(points):
        raise ValueError(f"Expected {len(points)} DIALux point markers, found {len(candidates)}")
    rows = []
    used = set()
    for point in points:
        x, y, z = point["xyz_m"]
        matches = [(handle, xy) for handle, xy in candidates if dist((x, y), xy) <= 0.001]
        if len(matches) != 1 or matches[0][0] in used:
            raise ValueError(f"DXF point match is missing or ambiguous for {point['id']}")
        handle, xy = matches[0]
        used.add(handle)
        if abs(review["surface_height_m"] - z) > 0.001 or review["normal"] != point["normal"]:
            raise ValueError(f"Reviewed surface height or normal differs for {point['id']}")
        rows.append((point["id"], *xy, review["surface_height_m"], *review["normal"], values[point["id"]], handle))
    with args.csv.open("w", newline="", encoding="utf-8") as stream:
        writer = csv.writer(stream)
        writer.writerow(("id", "x_m", "y_m", "z_m", "nx", "ny", "nz", "lux", "dialux_dxf_handle"))
        writer.writerows(rows)


if __name__ == "__main__":
    main()
