import json
import sys
from pathlib import Path

import bpy

target = (
    Path(sys.argv[sys.argv.index("--") + 1]) if "--" in sys.argv else Path(__file__).with_name("shutter.json")
)
scene = next(s for s in bpy.data.scenes if s.name.startswith("01"))
bpy.context.window.scene = scene
mask = scene.compositor_effects[0].node_group.nodes["Shutter    /    overtake"]
values = []
for frame in range(201, 296):
    scene.frame_set(frame)
    value = round(50 * (1 - mask.inputs["Size"].default_value[1]), 5)
    if not 0 <= value < 50:
        raise ValueError("Check the matte size at frame " + str(frame))
    values.append(value)
target.write_text(json.dumps(dict(first=201, inset=values)) + "\n")
print("Measured the round pass", target)
