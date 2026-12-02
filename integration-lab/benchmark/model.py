"""Build the reviewed room surface model with source provenance."""
import json
from pathlib import Path
import sys

import bpy

mesh_path, scene_path, output_path = map(Path, sys.argv[sys.argv.index("--") + 1:])
source = json.loads(scene_path.read_text(encoding="utf-8"))
bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
scene.unit_settings.system = "METRIC"
if source["schema_version"] == "1.0":
    space = source["spaces"][0]
    luminaires = source["luminaires"]
    scene["cad_sha256"] = source["assets"][source["frame"]["cad_asset_id"]]["sha256"]
    scene["ies_sha256"] = source["assets"][luminaires[0]["ies_asset_id"]]["sha256"]
    scene["room_id"] = space["id"]
    reflectance = {material["id"]: material["diffuse_reflectance"] for material in source["materials"]}
    placements = [(lamp["id"], lamp["photometric_center_m"], lamp["orientation_wxyz"])
                  for lamp in luminaires]
else:
    scene["cad_sha256"] = source["sources"]["cad"]["sha256"]
    scene["ies_sha256"] = source["sources"]["ies"]["sha256"]
    scene["room_id"] = source["room"]["id"]
    reflectance = source["room"]["reflectance"]
    luminaire = source["luminaire"]
    placements = [(luminaire["id"], luminaire["xyz_m"], (1, 0, 0, 0))]
for name, kind, vertices in json.loads(mesh_path.read_text()):
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(vertices, [], [list(range(len(vertices)))])
    mesh.update()
    obj = bpy.data.objects.new(name, mesh)
    scene.collection.objects.link(obj)
    obj["reflectance"] = reflectance[kind]
for lamp_id, location, orientation in placements:
    fixture = bpy.data.objects.new(lamp_id, None)
    fixture.location = location
    fixture.rotation_mode = "QUATERNION"
    fixture.rotation_quaternion = orientation
    fixture.empty_display_type = "ARROWS"
    scene.collection.objects.link(fixture)
assert len([obj for obj in scene.objects if obj.type == "MESH"]) == len(json.loads(mesh_path.read_text()))
bpy.ops.wm.save_as_mainfile(filepath=str(output_path))
