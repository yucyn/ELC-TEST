"""Extract the reviewed Bishop–Overland garage outline and benchmark inputs."""
import argparse
import csv
import hashlib
import json
from math import isclose
from pathlib import Path

import ezdxf
from shapely.geometry import Polygon

HERE = Path(__file__).resolve().parent
HANDLES = {
    "west_inner_wall": "158E",
    "east_inner_wall": "1584",
    "south_west_jamb": "1590",
    "south_east_jamb": "1586",
    "north_west_wall": "1591",
    "north_east_wall": "16E1",
    "north_door": "16FF",
    "south_overhead_door": "1581",
    "room_label": "1400",
    "dimension_text": "1462",
}


def sha256(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def extract(cad, ies):
    sources = json.loads((HERE / "sources.json").read_text(encoding="utf-8"))
    for name, path in (("cad", cad), ("ies", ies)):
        if sha256(path) != sources[name]["sha256"]:
            raise ValueError(f"Input SHA-256 mismatch: {path}")
    document = ezdxf.readfile(cad)
    entities = {key: document.entitydb[handle] for key, handle in HANDLES.items()}
    west = entities["west_inner_wall"].dxf
    east = entities["east_inner_wall"].dxf
    xmin, xmax = west.start.x, east.start.x
    ymin, ymax = sorted((west.start.y, west.end.y))
    if not (
        all(isclose(line.start.x, line.end.x, abs_tol=1e-8) for line in (west, east))
        and all(isclose(a, b, abs_tol=1e-8) for a, b in zip(
            sorted((east.start.y, east.end.y)), (ymin, ymax), strict=True))
        and isclose(xmax - xmin, 254)
        and isclose(ymax - ymin, 250)
        and entities["dimension_text"].dxf.text.strip() == "21'2 x 20'10"
    ):
        raise ValueError("CAD geometry and annotated dimensions do not match the reviewed case")
    for names, y in ((("south_west_jamb", "south_east_jamb"), ymin),
                     (("north_west_wall", "north_east_wall", "north_door"), ymax)):
        if any(
            not isclose(getattr(entities[name].dxf, end).y, y, abs_tol=1e-8)
            for name in names for end in ("start", "end")
        ):
            raise ValueError(f"CAD boundary is inconsistent: {names}")

    factor = 0.0254
    width, length = round((xmax - xmin) * factor, 6), round((ymax - ymin) * factor, 6)
    footprint = Polygon([(0, 0), (width, 0), (width, length), (0, length)])
    points = [
        {"id": f"P{j + 1}{i + 1}",
         "xyz_m": [round(width * (i + 0.5) / 3, 6), round(length * (j + 0.5) / 3, 6), 0.8],
         "normal": [0, 0, 1]}
        for j in range(3) for i in range(3)
    ]
    return {
        "schema_version": "0.1",
        "units": {"length": "m", "illuminance": "lx"},
        "frame": {"axes": "right-handed Z up", "cad_wcs_origin": [xmin, ymin, 0],
                  "cad_insunits_header": document.units, "cad_m_per_unit": factor,
                  "scale_evidence": "254 x 250 drawing units agree with annotation 21'2 x 20'10 in inches",
                  "transform": "model = (CAD WCS - cad_wcs_origin) * cad_m_per_unit"},
        "sources": sources,
        "room": {"id": "bishop-overland-garage", "label": entities["room_label"].dxf.text,
                 "footprint_m": [list(xy) for xy in footprint.exterior.coords[:-1]],
                 "area_m2": round(footprint.area, 6),
                 "source_entities": {name: {"handle": entity.dxf.handle, "layer": entity.dxf.layer,
                                            "type": entity.dxftype()}
                                     for name, entity in entities.items()},
                 "height_m": 2.7, "reflectance": {"ceiling": 0.7, "wall": 0.5, "floor": 0.2},
                 "boundary_conditions": "closed opaque doors with nominal wall reflectance"},
        "luminaire": {"id": "L01", "xyz_m": [width / 2, length / 2, 2.65], "basis": "IES centre",
                      "rotation_deg_z": 0, "direction": [0, 0, -1], "light_output_multiplier": 1.0},
        "calculation": {"daylight": False, "maintenance_factor": 1, "points": points},
        "assumptions": ["Height, finish reflectance, fixture and workplane are benchmark inputs",
                        "Garage doors closed, equipment and fittings omitted"],
        "dialux_status": "pending",
    }


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("cad", type=Path)
    parser.add_argument("ies", type=Path)
    parser.add_argument("out", type=Path)
    args = parser.parse_args()
    scene = extract(args.cad, args.ies)
    args.out.mkdir(parents=True, exist_ok=True)
    (args.out / "scene.json").write_text(json.dumps(scene, indent=2) + "\n", encoding="utf-8")
    with (args.out / "points.csv").open("w", newline="", encoding="utf-8") as stream:
        writer = csv.writer(stream)
        writer.writerow(("id", "x_m", "y_m", "z_m", "nx", "ny", "nz"))
        for point in scene["calculation"]["points"]:
            writer.writerow((point["id"], *point["xyz_m"], *point["normal"]))


if __name__ == "__main__":
    main()
