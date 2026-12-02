"""Semantic validation for the Phase 1 closed, convex, opaque room worker."""
import json
from itertools import pairwise
from pathlib import Path

from jsonschema import Draft202012Validator
import numpy as np
from shapely.geometry import Polygon

SCHEMA = Path(__file__).with_name("scene.schema.json")
TOL = 1e-7


def require(condition, message):
    if not condition:
        raise ValueError(message)


def near(a, b):
    return np.allclose(a, b, rtol=0, atol=TOL)


def validate(scene):
    Draft202012Validator(json.loads(SCHEMA.read_text(encoding="utf-8"))).validate(scene)
    calc = scene["calculation"]
    assets = scene["assets"]
    reviews = {r["id"] for r in scene["reviews"]}
    materials = {m["id"] for m in scene["materials"]}
    require(all(np.isfinite(m["diffuse_reflectance"]) for m in scene["materials"]), "Non-finite reflectance")
    spaces = scene["spaces"]
    fixtures = scene["luminaires"]
    require(len(spaces) == 1 and fixtures, "Worker requires one room and at least one fixture")
    space = spaces[0]
    require(calc["space_id"] == space["id"], "Workplane space reference is invalid")
    require(not calc["daylight"] and calc["maintenance_factor"] == 1,
            "Worker requires electric light only and maintenance factor 1")
    ids = [*assets, *(r["id"] for r in scene["reviews"]), *(m["id"] for m in scene["materials"]),
           space["id"], *(fixture["id"] for fixture in fixtures), calc["measurement_set_id"],
           *(s["id"] for s in space["surfaces"]), *(p["id"] for p in calc["points"])]
    require(len(set(v.casefold() for v in ids)) == len(ids), "Duplicate scene ID")
    frame = scene["frame"]
    require(assets.get(frame["cad_asset_id"], {}).get("role") == "drawing", "Invalid CAD asset reference")
    transform = np.array(frame["cad_to_scene_row_major"])
    scale = frame["cad_unit_scale_m"]
    require(np.isfinite(transform).all() and np.isfinite(scale) and
            near(transform[3], [0, 0, 0, 1]) and
            near((transform[:3, :3] / scale).T @ (transform[:3, :3] / scale), np.eye(3)) and
            near(np.linalg.det(transform[:3, :3] / scale), 1) and
            near(transform @ [*frame["cad_origin_wcs"], 1], [0, 0, 0, 1]),
            "CAD transform must be a finite right-handed uniform-scale transform")
    for fixture in fixtures:
        require(assets.get(fixture["ies_asset_id"], {}).get("role") == "photometry",
                "Invalid IES asset reference")
        w, x, y, z = fixture["orientation_wxyz"]
        require(near(np.linalg.norm([w, x, y, z]), 1) and near([x, y], [0, 0]) and
                near(fixture["optical_axis_world"], [0, 0, -1]) and fixture["output_multiplier"] == 1,
                "Worker supports downward fixtures with yaw only and output multiplier 1")
    for entity in [*space["surfaces"], *scene["materials"], *fixtures, calc]:
        provenance = entity["provenance"]
        require(provenance["method"] != "ai_candidate" and
                provenance["status"] == "accepted_for_benchmark" and
                provenance.get("review_id") in reviews and
                all(source["asset_id"] in assets for source in provenance["sources"]),
                "Calculation input has unresolved lineage or review")
    surfaces = space["surfaces"]
    kinds = [face["kind"] for face in surfaces]
    require(kinds.count("floor") == kinds.count("ceiling") == 1 and
            all(kind in {"floor", "ceiling", "wall"} for kind in kinds), "One closed opaque room is required")
    all_vertices = np.array([v for face in surfaces for v in face["vertices_m"]])
    require(np.isfinite(all_vertices).all(), "Non-finite surface coordinate")
    targets = [*(fixture["photometric_center_m"] for fixture in fixtures), *(p["position_m"] for p in calc["points"])]
    require(np.isfinite(targets).all(), "Non-finite fixture or sensor")
    directed_edges = set()
    interior = np.mean(all_vertices, axis=0)
    for face in surfaces:
        require(face["material_id"] in materials, f"Unknown material for {face['id']}")
        vertices = np.array(face["vertices_m"])
        origin = vertices[0]
        normal = np.sum(np.cross(vertices - origin, np.roll(vertices, -1, axis=0) - origin), axis=0)
        magnitude = np.linalg.norm(normal)
        require(magnitude > TOL, f"Degenerate surface {face['id']}")
        unit = normal / magnitude
        flat = Polygon(np.delete(vertices, int(np.argmax(abs(unit))), axis=1))
        require(flat.is_valid and near(flat.area, flat.convex_hull.area) and
                np.max(np.abs((vertices - origin) @ unit)) <= TOL,
                f"Surface {face['id']} must be planar, convex and simple")
        require((interior - origin) @ unit > TOL and np.min((all_vertices - origin) @ unit) >= -TOL,
                f"Surface {face['id']} must face inward in a convex room")
        require(np.min((np.array(targets) - origin) @ unit) > TOL, f"Fixture or sensor outside {face['id']}")
        corners = [tuple(v) for v in vertices]
        for edge in pairwise(corners + corners[:1]):
            require(edge[0] != edge[1] and edge not in directed_edges, "Repeated or degenerate boundary edge")
            directed_edges.add(edge)
    require(all((b, a) in directed_edges for a, b in directed_edges), "Room boundary has an unmatched edge")
    require(all(near(np.linalg.norm(p["normal"]), 1) for p in calc["points"]), "Sensor normal must be a unit vector")
