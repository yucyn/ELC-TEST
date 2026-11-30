"""Blender serialization probe with a 2 m unit-test cube."""
import sys
import bpy

if "--" in sys.argv:
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.scene.unit_settings.system = "METRIC"
    bpy.ops.mesh.primitive_cube_add(size=2)
    bpy.context.object.name = "SmokeCube"
    bpy.ops.wm.save_as_mainfile(filepath=sys.argv[-1])
else:
    obj = bpy.data.objects["SmokeCube"]
    assert tuple(obj.dimensions) == (2.0, 2.0, 2.0)
    assert len(obj.data.polygons) == 6
    assert bpy.context.scene.unit_settings.system == "METRIC"
    print("Reopened a 2 m mesh with six faces")
