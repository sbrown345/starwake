import os
import sys
import time
from pathlib import Path

import bpy

sys.path.insert(0, str(Path(__file__).resolve().parent))
from reel import complete

args = sys.argv[sys.argv.index("--") + 1 :]
w, h = map(int, args[1].split("x"))
timeline = bool(os.getenv("IGNITION_TIMELINE"))
if timeline:
    s = bpy.context.scene
    if not s.sequence_editor or not any(t.type == "MOVIE" for t in s.sequence_editor.strips):
        raise ValueError("Open the timeline project for --timeline")
    if (s.render.resolution_x, s.render.resolution_y) != (w, h):
        raise ValueError("Choose --format watch for the 466 edit or --format round for the 2160 edit")
else:
    prefs = bpy.context.preferences.addons["cycles"].preferences
    try:
        prefs.compute_device_type = "OPTIX"
    except (TypeError, ValueError):
        pass
    prefs.refresh_devices()
    for d in prefs.devices:
        d.use = d.type == "OPTIX"
    s = next(
        (sc for sc in bpy.data.scenes if sc.name.startswith("01" if w == h else "02")), bpy.context.scene
    )
    bpy.context.window.scene = s
if os.getenv("IGNITION_WAV"):
    if s.render.fps != 48 or s.render.fps_base != 1.0 or s.frame_start != 1 or s.frame_end != 576:
        raise RuntimeError("The edit must run from 1 to 576 at 48 fps.")
    s.frame_set(1)
    status = bpy.ops.sound.mixdown(
        filepath=os.environ["IGNITION_WAV"],
        check_existing=False,
        container="WAV",
        codec="PCM",
        format="F32",
        mixrate=48000,
        accuracy=1024,
        channels="STEREO",
    )
    if status != {"FINISHED"}:
        raise RuntimeError("Could not mix the audio strips")
if w == h and (os.getenv("OPEN_GATE") or os.getenv("FULL_FRAME")):
    tree = s.compositor_effects[0].node_group
    if os.getenv("FULL_FRAME"):
        socket = tree.nodes["Bezel    /    bypass for full square"].inputs[0]
    else:
        socket = tree.nodes["Aperture"].inputs[1]
    for link in tuple(socket.links):
        tree.links.remove(link)
    socket.default_value = 1.0

if timeline:
    s.render.use_sequencer = True
else:
    s.cycles.device = "GPU" if any(d.use for d in prefs.devices) else "CPU"
    s.render.use_sequencer = False
    s.render.use_persistent_data = True
    s.cycles.tile_size = 4096
    s.cycles.adaptive_threshold = 0.016
    s.render.compositor_precision = "FULL"
    s.render.use_file_extension = True
    s.render.use_compositing = True
folder = Path(args[0]).resolve()
folder.mkdir(parents=True, exist_ok=True)
s.render.resolution_x = w
s.render.resolution_y = h
s.render.resolution_percentage = 100
if not timeline:
    s.cycles.samples = int(args[2])
    s.cycles.adaptive_min_samples = min(s.cycles.samples, 12)
    s.cycles.use_adaptive_sampling = s.cycles.samples > 16
s.render.image_settings.media_type = "IMAGE"
s.render.image_settings.color_mode = "RGB"
s.render.image_settings.file_format = "PNG"
s.render.image_settings.color_depth = "16" if w >= 2000 else "8"
s.render.image_settings.compression = 10
s.render.threads_mode = "FIXED"
s.render.threads = 14
for segment in args[3:]:
    if ":" in segment:
        a, b, *step = map(int, segment.split(":"))
        frames = range(a, b + 1, step[0] if step else 1)
    else:
        frames = [int(segment)]
    for f in frames:
        file = folder / f"{f:04d}.png"
        if os.getenv("RESUME") and complete(file, (w, h)):
            continue
        s.frame_set(f)
        s.render.filepath = str(folder / ("." + file.name))
        start = time.monotonic()
        status = bpy.ops.render.render(write_still=True)
        output = Path(s.render.filepath)
        if status != {"FINISHED"} or not complete(output, (w, h)):
            raise OSError(f"Incomplete frame {f}. Check available space and quota in {folder}")
        output.replace(file)
        print(
            "FRAME",
            f,
            s.name if timeline else s.camera.name,
            "%.3f s" % (time.monotonic() - start),
            flush=True,
        )
