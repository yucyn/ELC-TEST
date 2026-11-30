"""Migrate the pinned garage v0.1 geometry using its explicit Phase 1 review."""
from copy import deepcopy
import json
from pathlib import Path

from candidate import surfaces
from prepare import sha256

HERE = Path(__file__).resolve().parent


def migrate(legacy_path, profile):
    if sha256(legacy_path) != profile["scene_sha256"]:
        raise ValueError("Garage migration requires the original locked v0.1 scene")
    old = json.loads(legacy_path.read_text(encoding="utf-8"))
    scene = deepcopy(json.loads((HERE / "garage.scene.json").read_text(encoding="utf-8")))
    cad, ies = old["sources"]["cad"], old["sources"]["ies"]
    if scene["assets"]["cad"]["sha256"] != cad["sha256"] or scene["assets"]["ies"]["sha256"] != ies["sha256"]:
        raise ValueError("Reviewed mapping does not match source artifacts")
    factor = old["frame"]["cad_m_per_unit"]
    x, y, z = old["frame"]["cad_wcs_origin"]
    scene["frame"].update(cad_origin_wcs=[x, y, z], cad_unit_scale_m=factor,
                          cad_to_scene_row_major=[[factor, 0, 0, -x * factor], [0, factor, 0, -y * factor],
                                                  [0, 0, factor, -z * factor], [0, 0, 0, 1]])
    room = old["room"]
    space = scene["spaces"][0]
    space["id"] = room["id"]
    reviewed = {s["id"]: s["provenance"] for s in space["surfaces"]}
    space["surfaces"] = [
        {"id": name, "kind": kind, "vertices_m": [list(v) for v in vertices], "material_id": f"mat-{kind}",
         "provenance": reviewed[name]} for name, kind, vertices in surfaces(room)
    ]
    for material in scene["materials"]:
        material["diffuse_reflectance"] = room["reflectance"][material["id"].removeprefix("mat-")]
    fixture = old["luminaire"]
    if fixture["rotation_deg_z"] != 0 or fixture["direction"] != [0, 0, -1]:
        raise ValueError("Review only covers the original downward fixture")
    scene["luminaires"][0].update(id=fixture["id"], photometric_center_m=fixture["xyz_m"],
                                  output_multiplier=fixture["light_output_multiplier"])
    calc = old["calculation"]
    scene["calculation"].update(
        daylight=calc["daylight"], maintenance_factor=calc["maintenance_factor"], space_id=room["id"],
        points=[{"id": p["id"], "position_m": p["xyz_m"], "normal": p["normal"],
                 "quantity": "illuminance_normal"} for p in calc["points"]],
    )
    return scene
