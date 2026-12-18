import csv
import math
import random
import re
import sys
from pathlib import Path

import bpy
from bpy_extras.object_utils import world_to_camera_view
from mathutils import Vector

out = Path(sys.argv[sys.argv.index("--") + 1]).resolve()
out.mkdir(exist_ok=True, parents=True)
sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).parent))
from blender_art import Model, eye, pace_car, pilot_eye, road, save_camera, scene, unit

scene.name = "Starwake | city straight"
scene.frame_start = 1
nose = False


def flight(log):
    ticks = {}
    for time, key, value in re.findall(r"\[\s*([\d.]+) ms\] watch view\.race\.(distance|boostMs) = ([\d.]+)", log):
        ticks.setdefault(float(time), {})[key] = float(value)
    boost = 0
    for time, frame in ticks.items():
        boost = frame.get("boostMs", boost)
        if "distance" in frame:
            yield time, frame["distance"], min(1, boost / 460)


if "--replay" in sys.argv:
    log = (out / "camera.log").read_text()
    nose = "watch view.nose = true" in log
    path = list(flight(log))
    if len(path) < 2:
        raise ValueError("Replay the city straight before generating its camera")
    scene.render.fps = round(1000 * (len(path)-1) / (path[-1][0]-path[0][0]))
else:
    path = [(0, 620 + i*262/scene.render.fps, 0) for i in range(151)]
scene.frame_end = len(path)


def tower(i, seed):
    sign = 1 if i % 2 else -1
    x = sign * (316 + (seed & 63)) * unit
    z = eye - (148 - ((seed >> 6) & 255)) * unit
    w = (104 + ((seed >> 2) & 63)) * unit
    front = ["101638", "20143e", "181637", "101c42"][seed >> 14]
    tint = ["78eaff", "ff829f", "ffb387", "6ed5ff"][seed >> 14]
    obj = Model()
    left = min(0, sign*w)
    obj.box(left, 0, -576*unit, w, 32, 576*unit, front, "302c64", "bc6c88")
    obj.box(left+w*0.2, 6, 0, w*0.55, 18, 0.05, "684977")
    obj.box(left, -0.05, -0.5, w, 0.05, 0.5, tint)
    for row in (8, 12, 24, 44, 48, 72, 92, 96, 108):
        level = -row * 4.5 * unit
        obj.box(min(-sign*0.04, 0), 0, level, 0.04, 32, 0.52, "8784c0")
        obj.box(left+0.16*w, -0.04, level, 0.58*w, 0.04, 0.55, tint)
    return obj.link(f"Tower {i} | {i*192} m", (x, i*192, z))


seed = 151
towers = {}
for j in range(41):
    last = seed
    seed = (seed*25173 + 13849) & 65535
    if j and seed >> 14 == last >> 14:
        seed ^= 16384
    if j >= 33:
        towers[j-30] = tower(j-30, seed)

deck = Model()
deck.box(-road, 400, -2, 2*road, 2300, 2, "14172d", roof="252c48")
for sign in (-1, 1):
    for y in range(400, 2700, 32):
        deck.box(9*sign, y, 0, 0.28, 17, 0.02, "94b0e7")
        deck.box(32*sign, y, 0, 2, 16, 0.04, "b5efff")
    for offset, color in [(29.5, "76eaff"), (35, "ff3267")]:
        deck.box(sign*offset, 400, 0, 0.48, 2300, 0.08, color)
deck.link("Elevated track | centre lanes and rails")

sky = Model()
for j in range(130):
    t = j / 129
    rgb = (int(242-216*t), int(107-91*t), int(93+7*t))
    sky.box(-1500, 3050, 22+j*10, 3000, 4, 10, bytes(rgb).hex())
for j in range(-30, 31):
    width = math.sqrt(31**2-j*j)*5
    sky.box(-width, 3030, 202+j*5, width*2, 1, 5, "ffdd88")

rng = random.Random(151)
for sign in (-1, 1):
    for i in range(96):
        y = rng.uniform(1250, 2700)
        x = rng.uniform(225, 610)
        sky.box(sign*x, y, -90, 28, 43, rng.uniform(75, 230), "542458", "874174", "ed8487")
sky.box(-1200, 0, -92, 2400, 2800, 1, "14142f")
sky.link("Skyline")

craft = pace_car()
view = "Nose" if nose else "Chase"
lens = bpy.data.cameras.new(view + " | Perspective")
lens.lens = lens.sensor_width = 36
lens.clip_end = 4000
cam = bpy.data.objects.new(view + " camera", lens)
scene.collection.objects.link(cam)
cam.rotation_euler.x = math.pi/2
scene.camera = cam
for n, (_, distance, boost) in enumerate(path, 1):
    craft.location.y = distance
    pan = 16*math.sin(distance*0.006) - 11*boost
    horizon = 214 + pan*0.6 if nose else 133 + pan
    cam.location = (0, distance if nose else distance-68, pilot_eye if nose else (352-horizon)*unit)
    lens.shift_y = (horizon-233)/466
    for obj, prop in [(cam, "location"), (craft, "location"), (lens, "shift_y")]:
        obj.keyframe_insert(data_path=prop, frame=n)

with (out / "Corners.csv").open("w", newline="") as stream:
    writer = csv.writer(stream)
    writer.writerow(["frame", "metres", "tower", "front_x", "front_y", "back_x", "back_y"])
    for n in range(scene.frame_start, scene.frame_end + 1):
        scene.frame_set(n)
        for i, obj in towers.items():
            if obj.location.y <= cam.location.y:
                continue
            points = []
            for y in [0, 32]:
                pt = world_to_camera_view(scene, cam, obj.location + Vector((0, y, 0)))
                points.extend([466*pt.x, 466*(1-pt.y)])
            writer.writerow([n, craft.location.y, i, *points])

scene.frame_set(min(45, scene.frame_end))
save_camera(out / "Starwake.blend")
