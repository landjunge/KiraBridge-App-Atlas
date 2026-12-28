"""Private Blender entry point for the fixed, empty scene."""
import sys

import bpy

target, mode, *args = sys.argv[sys.argv.index("--") + 1:]
bpy.ops.wm.read_factory_settings(use_empty=True)
if mode == "box":
    bpy.ops.mesh.primitive_cube_add(size=1)
    bpy.context.object.scale = tuple(map(int, args))
elif mode == "cylinder":
    radius, height = map(int, args)
    bpy.ops.mesh.primitive_cylinder_add(vertices=32, radius=radius, depth=height)
else:
    raise ValueError("Unexpected primitive")
bpy.ops.wm.obj_export(filepath=target, export_materials=False, export_uv=False,
                      export_normals=False, forward_axis='Y', up_axis='Z')
