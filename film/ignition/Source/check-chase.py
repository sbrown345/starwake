import json
import math
import runpy
import sys
from pathlib import Path

import numpy as np
from mathutils.bvhtree import BVHTree

src = Path(__file__).resolve().parent
dest = Path(sys.argv[sys.argv.index("--") + 1])
sim = runpy.run_path(str(src / "check-flight.py"))
data = sim["data"]
scene = sim["scene"]
fixed = sim["fixed"]
pilots = sim["pilots"]
hero = next(p for p in pilots if p.name.startswith("07"))
models = sim["models"]

baseline = json.loads((src.parent / "Proof" / "flight.json").read_text())
assert [t[3] for t in data["motion"]] == [t[3] for t in baseline["motion"]]
assert len(set(t[1] for t in data["motion"][72:])) == 1
assert [m.frame for m in sorted(scene.timeline_markers, key=lambda m: m.frame) if m.camera] == [1, 73, 433]
points = []
blocked = []
poses = []
angles = []
distances = {}
previous = None
exit_margin = []
angles_at_exit = np.linspace(0, math.tau, 128, endpoint=False)
exit_edge = np.column_stack(
    (17 * np.sin(angles_at_exit), np.full(128, 488), 17 - 17 * np.cos(angles_at_exit))
)


def hull_for(o):
    world = np.array(o.matrix_world)
    cloud, faces = models[o.name]
    p = cloud @ world[:3, :3].T + world[:3, 3]
    return p, BVHTree.FromPolygons(p, faces)


def surface(solid, label, f, point, sight):
    _, _, _, space = solid.find_nearest(point)
    if label not in distances or space < distances[label][0]:
        distances[label] = [round(space, 6), f]
    hit = solid.ray_cast(point, sight.normalized(), sight.length)
    if hit[0] is not None:
        blocked.append([label, f])


def project(cloud, matrix, lens):
    xyz = cloud @ matrix[:3, :3].T + matrix[:3, 3]
    assert max(xyz[:, 2]) < 0
    return xyz[:, :2] / (-xyz[:, 2:]) * lens.lens / lens.sensor_width


for i in range(2 * 73, 2 * 432 + 1):
    frame = i / 2
    scene.frame_set(int(frame), subframe=frame % 1)
    cam = scene.camera
    assert cam.name.startswith("02   Chase")
    point = cam.matrix_world.translation.copy()
    sight = hero.matrix_world.translation - point
    surface(fixed, "World", frame, point, sight)
    matrix = np.array(cam.matrix_world.inverted())

    if 310 <= frame <= 340:
        exit_margin.append((0.5 - np.max(np.linalg.norm(project(exit_edge, matrix, cam.data), axis=1))) * 466)

    for p in pilots:
        cloud, body = hull_for(p)
        if p != hero:
            surface(body, p.name, frame, point, sight)
        else:
            xy = project(cloud, matrix, cam.data)
            margin = (0.5 - np.max(np.linalg.norm(xy, axis=1))) * 466
            extent = np.ptp(xy, axis=0)
            points.append([frame, margin, extent[0] * 466, extent[1] * 466])
    ori = cam.matrix_world.to_quaternion()
    if previous is not None:
        dot = abs(ori.dot(previous))
        angles.append(math.degrees(math.acos(min(1.0, dot))) * 4)
    previous = ori
    poses.append(list(point))

p = np.array(points)
position = np.array(poses)
velocity = np.diff(position, axis=0) * 96
accel = np.linalg.norm(np.diff(velocity, axis=0) * 96, axis=1)
report = {
    "sameSixPaths": True,
    "unbrokenTakeFrames": 360,
    "lineOfSightTests": len(p),
    "occlusion": blocked,
    "closestCameraApproachMAndFrame": distances,
    "minExitRimMarginFrames310to340PX": round(float(min(exit_margin)), 3),
    "minHullEdgeMarginPX": round(float(min(p[:, 1])), 3),
    "minHullWidthPX": round(float(min(p[:, 2])), 3),
    "maxRotationDegreesPerFrame": round(float(max(angles)), 4),
    "maxRotationFrame": int(np.argmax(angles)) * 0.5 + 73,
    "peakCameraAccelerationMS2": round(float(max(accel)), 3),
    "peakAccelerationFrame": int(np.argmax(accel)) * 0.5 + 73.5,
}
print("TRACKING", report, flush=True)
(dest / "chase.json").write_text(json.dumps(report, indent=2) + "\n")
assert not blocked and min(x[0] for x in distances.values()) > 0.5
assert min(p[:, 1]) > 0 and min(exit_margin) > 0
