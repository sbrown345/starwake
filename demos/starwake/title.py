import bpy
import sys
from pathlib import Path

out = Path(sys.argv[sys.argv.index("--")+1]).resolve()
scene = bpy.context.scene
if not bpy.app.background or out.suffix != ".png":
    raise ValueError("Render the film title in background mode to a PNG file")
scene.frame_set(736)
title = next(c for c in bpy.data.collections if "Title    |    STARWAKE" in c.name)
for obj in list(bpy.data.objects):
    if obj.type not in ("EMPTY", "CAMERA", "LIGHT") and obj.name not in title.all_objects:
        bpy.data.objects.remove(obj, do_unlink=True)
scene.cycles.device = 'CPU'
scene.cycles.samples = 96
scene.cycles.use_denoising = False
render = scene.render
render.use_compositing = False
render.use_sequencer = False
render.film_transparent = True
render.use_motion_blur = False
render.dither_intensity = 0
render.resolution_x = 466
render.resolution_y = 466
render.resolution_percentage = 100
render.image_settings.file_format = 'PNG'
render.image_settings.color_mode = 'RGBA'
render.image_settings.color_depth = '8'
render.use_border = True
render.use_crop_to_border = True
render.border_min_x = 40 / 466
render.border_max_x = 426 / 466
render.border_min_y = 290 / 466
render.border_max_y = 368 / 466
render.filepath = str(out)
bpy.ops.render.render(write_still=True)
