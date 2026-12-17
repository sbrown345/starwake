import argparse
from pathlib import Path
import sys

import bpy
from mathutils import Matrix, Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
from shutter import film_scene

parser = argparse.ArgumentParser(description="Render the loading screen's picture: the racer head-on, with its rivals behind.")
parser.add_argument("out", type=Path)
parser.add_argument("--samples", type=int, default=384)
args = parser.parse_args(sys.argv[sys.argv.index("--") + 1:])

FRAME = 222
EYE = Vector((1.15, 6.2, 1.25))
AIM = Vector((0.08, -1, 1.02))

scene = film_scene(932, args.samples, "8")
scene.render.motion_blur_shutter = 0.35
for marker in scene.timeline_markers:
    marker.camera = None
for part in scene.collection.children_recursive:
    if "Title    |    STARWAKE" in part.name:
        part.hide_render = True

racer = next(o for o in bpy.data.objects if o.type == "EMPTY" and o.instance_collection and "Vermilion" in o.name)
camera = bpy.data.objects.new("Cover", bpy.data.cameras.new("Cover"))
scene.collection.objects.link(camera)
camera.parent = racer
camera.data.lens = 32
back = (EYE - AIM).normalized()
right = Vector((0, 0, 1)).cross(back).normalized()
turn = Matrix((right, back.cross(right), back)).transposed()
camera.matrix_basis = Matrix.Translation(EYE) @ turn.to_4x4()
scene.camera = camera
scene.frame_set(FRAME)
scene.render.filepath = str(args.out.resolve())
bpy.ops.render.render(write_still=True)
