import json
import sys
from pathlib import Path

import bpy
import numpy as np

s = bpy.context.scene
args = sys.argv[sys.argv.index("--") + 1 :]
dest = Path(args[0])
dest.mkdir(parents=True, exist_ok=True)
pilot = next(
    o
    for o in s.objects
    if o.instance_collection and o.name.startswith("07") and o.parent and "Velocity" in o.parent.name
)
path, sight, roll, offset, pixels, count, optic = [], [], [], [], [], [], []
for f in range(1, s.frame_end + 1):
    s.frame_set(f)
    cam = s.camera
    p = np.array(pilot.matrix_world.translation)
    m = np.array(cam.matrix_world)
    delta = m[:3, 3] - p
    a = -pilot.rotation_euler.y
    c, d = np.cos(a), np.sin(a)
    local = np.array([[c, 0, d], [0, 1, 0], [-d, 0, c]]) @ delta
    view = -m[:3, 2]
    u, v, z = m[:3, :3].T @ delta
    k = cam.data.lens / cam.data.sensor_width
    pixels.append([466 * (0.5 - k * u / z - cam.data.shift_x), 466 * (0.5 + k * v / z + cam.data.shift_y)])
    path.append(p)
    offset.append(local)
    roll.append(np.arctan2(m[2, 0], m[2, 1]))
    sight.append(view / np.linalg.norm(view))
    optic.append(k)
    count.append(cam.name)


def sweep(a, b):
    sec = slice(a - 1, b)
    u = np.array(sight)[sec]
    lengths = np.linalg.norm(np.diff(np.array(offset)[sec], axis=0), axis=1)
    angles = np.degrees(
        np.arctan2(np.linalg.norm(np.cross(u[:-1], u[1:]), axis=1), np.sum(u[:-1] * u[1:], axis=1))
    )
    r = np.degrees(np.unwrap(roll[sec]))
    rates = np.abs(np.diff(r))
    return dict(
        frames=[a, b],
        travelM=round(float(sum(lengths)), 3),
        panTiltDeg=round(float(sum(angles)), 3),
        maxPanTiltDegPerFrame=round(float(max(angles)), 3),
        rollDeg=round(float(r[-1] - r[0]), 3),
        fastestRollDegPerFrame=round(float(max(rates)), 3),
        rollTravelDeg=round(float(sum(rates)), 3),
        imageTravelPX=round(float(np.linalg.norm(np.diff(np.array(pixels)[sec], axis=0), axis=1).sum()), 2),
    )


y = np.array(path)[:, 1]
new = s.frame_end != 576
bank = int(np.argmax(y >= 312)) + 1
exit_mouth = int(np.argmax(y >= (632 if new else 488))) + 1
last = int(np.argmax(y >= (748 if new else 604) - 0.001)) + 1
stats = dict(
    cameras=list(dict.fromkeys(count)),
    gridToMouth=sweep(109, bank),
    inside=sweep(bank, exit_mouth),
    toAir=sweep(exit_mouth, last),
    sameRace=sweep(109, last),
)
if new:
    stats["flight"] = sweep(464, 618)
    stats["finish"] = sweep(702, s.frame_end)
    if len(args) > 1:
        old = json.loads(Path(args[1]).read_text())
        assert len(stats["cameras"]) == 1
        for key in ["gridToMouth", "toAir", "sameRace"]:
            assert stats[key]["panTiltDeg"] < old[key]["panTiltDeg"], (key, stats[key])
        assert stats["inside"]["fastestRollDegPerFrame"] < old["inside"]["fastestRollDegPerFrame"]
        assert stats["finish"]["panTiltDeg"] < 3
traj = np.column_stack(
    [np.arange(1, s.frame_end + 1), path, offset, sight, np.degrees(np.unwrap(roll)), optic, pixels]
)
np.savetxt(
    dest / "motion.csv",
    traj,
    delimiter=",",
    fmt="%.6f",
    header="frame,x,y,z,eyeX,eyeY,eyeZ,aimX,aimY,aimZ,bankDeg,lensRatio,u,v",
    comments="",
)
(dest / "measure.json").write_text(json.dumps(stats, indent=2) + "\n")
for name, value in stats.items():
    print(name, value, flush=True)
