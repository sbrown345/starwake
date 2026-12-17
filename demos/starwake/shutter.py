import argparse
from pathlib import Path
import sys
import time

import bpy


def film_scene(side, samples, depth):
    prefs = bpy.context.preferences.addons["cycles"].preferences
    prefs.compute_device_type = "OPTIX"
    prefs.refresh_devices()
    for device in prefs.devices:
        device.use = device.type == "OPTIX"

    scene = next(s for s in bpy.data.scenes if s.name.startswith("01"))
    bpy.context.window.scene = scene
    scene.animation_data_create()
    for curve in [c for c in scene.animation_data.drivers if c.data_path == "render.motion_blur_shutter"]:
        scene.animation_data.drivers.remove(curve)
    action = scene.animation_data.action
    if action:
        for layer in action.layers:
            for strip in layer.strips:
                for bag in strip.channelbags:
                    for curve in [c for c in bag.fcurves if c.data_path == "render.motion_blur_shutter"]:
                        bag.fcurves.remove(curve)

    render = scene.render
    render.use_motion_blur = True
    render.motion_blur_position = "CENTER"
    render.use_sequencer = False
    render.use_persistent_data = True
    render.resolution_x = render.resolution_y = side
    render.resolution_percentage = 100
    render.image_settings.media_type = "IMAGE"
    render.image_settings.file_format = "PNG"
    render.image_settings.color_mode = "RGB"
    render.image_settings.color_depth = depth
    render.image_settings.compression = 15
    scene.cycles.device = "GPU"
    scene.cycles.samples = samples
    scene.cycles.adaptive_min_samples = min(samples, 18)
    return scene


def main():
    parser = argparse.ArgumentParser(description="Render the film as slices of time with no gap between them.")
    parser.add_argument("out", type=Path)
    parser.add_argument("--rate", type=int, default=120)
    parser.add_argument("--side", type=int, default=932)
    parser.add_argument("--samples", type=int, default=48)
    parser.add_argument("--slices", type=int, nargs="*")
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1:])
    scene = film_scene(args.side, args.samples, "16")
    step = scene.render.fps / args.rate
    render = scene.render
    render.motion_blur_shutter = step
    args.out.mkdir(parents=True, exist_ok=True)
    total = (scene.frame_end - scene.frame_start + 1) * args.rate // scene.render.fps
    for m in args.slices or range(total):
        path = args.out / f"{m:04d}.png"
        if path.exists():
            continue
        at = scene.frame_start + (m + 0.5) * step
        scene.frame_set(int(at), subframe=at - int(at))
        if abs(render.motion_blur_shutter - step) > 1e-6:
            raise RuntimeError("The film's own shutter animation is still running")
        part = path.with_name(f".{path.name}")
        render.filepath = str(part)
        began = time.monotonic()
        bpy.ops.render.render(write_still=True)
        part.replace(path)
        print(f"SLICE {m} {time.monotonic() - began:.2f} s", flush=True)


if __name__ == "__main__":
    main()
