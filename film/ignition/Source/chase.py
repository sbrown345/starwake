import sys
from bisect import bisect_left
from math import cos, exp, radians, sin
from pathlib import Path

import bpy
from mathutils import Matrix, Quaternion, Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
from motion import dolly, smooth
from studio import group, key, null, put

DEST = Path(sys.argv[sys.argv.index("--") + 1]).resolve()
if DEST.exists() or DEST.suffix.lower() != ".blend":
    raise ValueError("Choose a new .blend filename")

TRAVEL = [
    (68, 4.4, 4.21, 1.79),
    (97, 1.02, 7.64, 1.68),
    (113, -0.2, 8.16, 1.37),
    (139, -1.96, 10.65, 0.66),
    (150, -2.45, 11.85, 2.09),
    (180, -4.61, 13.32, 7.73),
    (198, -2.98, 12.81, 6.36),
    (225, 0.91, 9.49, 2.08),
    (247, 2.86, 8.36, 1.25),
    (262, 2.45, 9.25, 1.04),
    (285, -0.28, 10.64, 2.84),
    (307, -1.1, 10.82, 3.53),
    (327, 0.0, 10.7, 4.03),
    (360, -0.32, 10.09, 2.99),
    (374, -1.36, 9.46, 2.06),
    (390, -3.23, 8.05, 1.11),
    (403, -7.68, 7.41, 0.27),
    (414, -7.33, 9.21, 2.91),
    (437, 0.56, 12.22, 8.86),
]
FRAMING = [
    (68, 32.4, -0.14, 0.16, -0.4, 6.6),
    (103, 32.3, 0, 0.82, 1.12, -0.34),
    (116, 31.6, 0, 0.91, 1.52, -0.8),
    (141, 25, -0.4, 0.36, 2.26, -4.2),
    (153, 24.6, 0.12, 0.27, 3.97, -5.85),
    (183, 24, 0.51, 0.56, 5.05, -9),
    (211, 24.5, 0.1, 0.63, 4.3, -2.04),
    (230, 24.8, 0.66, 0.58, 2.48, 0.85),
    (253, 24.34, 1.53, 0.5, 1.13, 4.35),
    (269, 25.6, 0.65, 0.96, 2.16, 2.31),
    (288, 25.9, -0.11, 1.36, 2.85, 0.0),
    (314, 22.9, 0.32, 1.28, 2.41, -3.1),
    (338, 23.14, 0.41, 1.34, 1.70, 3.2),
    (361, 24.85, 0.04, 0.74, 1.67, 2.16),
    (379, 26.0, 0.0, 0.64, 2.03, -2.17),
    (395, 27.98, 0.11, 0.29, 0.35, -3.21),
    (409, 29.46, 0.11, -0.43, 0.15, -6.16),
    (435, 30.56, 0.11, 0.25, 1.96, -0.82),
]

scene = next(s for s in bpy.data.scenes if s.name.startswith("01"))
bpy.context.window.scene = scene
pilot = next(
    ob
    for ob in scene.objects
    if ob.instance_collection and ob.name.startswith("07") and ob.parent and "Velocity" in ob.parent.name
)
first, last = 68, 437
origin = 23
pos, roll, arc = [], [], []
for frame in range(origin, 450):
    scene.frame_set(frame)
    point = pilot.matrix_world.translation.copy()
    arc.append(arc[-1] + (point - pos[-1]).length if pos else 0.0)
    pos.append(point)
    roll.append(-pilot.rotation_euler.y)


def average(values, t, sigma):
    start = int(t) - int(3.8 * sigma)
    samples = list(range(start, int(t) + int(3.8 * sigma) + 2))
    weights = [exp(-0.5 * ((x - t) / sigma) ** 2) for x in samples]
    return sum((values[i - origin] * k for i, k in zip(samples, weights)), values[0] * 0.0) / sum(weights)


def distance_back(f, meters):
    i = f - origin
    if meters >= arc[i]:
        return f
    s = arc[i] - meters
    a = bisect_left(arc, s)
    return origin + a - 1 + (s - arc[a - 1]) / (arc[a] - arc[a - 1])


def columns(rows, f):
    return tuple(dolly([(row[0], row[col]) for row in rows], f) for col in range(1, len(rows[0])))


def axes(t):
    a = average(roll, t, 2.21)
    return Vector((cos(a), 0, sin(a))), Vector((-sin(a), 0, cos(a)))


def filmed_pose(f):
    offset, trail, lift = columns(TRAVEL, f)
    lens, pan, rise, lead, bank = columns(FRAMING, f)
    racer = pos[f - origin]
    support = average(pos, f, 1.55)
    tuck = smooth((f - 138) / 23)
    back = distance_back(f, trail) if f > 138 else f
    boom = 0.89 * smooth((f - 276) / 39) * smooth((383 - f) / 33)
    pivot = f + (back - f) * (1 - boom)
    old = average(pos, pivot, 1.83)
    old.y += boom * (support.y - trail - old.y)
    mount = (support - Vector((0, trail, 0))).lerp(old, tuck)
    right, up = axes(f + (pivot - f) * tuck)
    eye = mount + right * offset + up * lift
    r, u = axes(f)
    forward = pos[f + 2 - origin] - pos[f - 2 - origin]
    forward = forward.normalized().lerp(Vector((0, 1, 0)), 1 - smooth((f - 117) / 24)).normalized()
    center = support + r * pan + u * rise + forward * lead
    view = (center - eye).normalized()
    shoulder = axes(f - 5.89)[1]
    x = view.cross(shoulder).normalized()
    y = x.cross(view).normalized()
    rotation = Matrix((x, y, -view)).transposed().to_quaternion() @ Quaternion((0, 0, 1), radians(bank))
    return eye, rotation, lens, (racer - eye).dot(view)


collection = group("09    Chase    |    single take", scene.collection)
dolly_rig = null(collection, "Dolly    /    inertial follow")
dolly_rig.rotation_mode = "QUATERNION"
data = bpy.data.cameras.new("Chase    /    36 mm gate")
cam = put(collection, "02   Chase    /    unbroken", data, parent=dolly_rig)
data.sensor_fit = "HORIZONTAL"
data.sensor_width = 36.0
data.dof.use_dof = True
data.dof.aperture_fstop = 3.8
data.dof.aperture_blades = 9
data.dof.aperture_ratio = 1.36
data.clip_start = 0.03
data.clip_end = 1600.0
data.display_size = 0.35
data.passepartout_alpha = 1
positions, orientations, lenses, distances = [], [], [], []
for f in range(first, last + 1):
    xyz, q, l, d = filmed_pose(f)
    if orientations and q.dot(orientations[-1][1]) < 0:
        q.negate()
    positions.append((f, xyz))
    orientations.append((f, q))
    lenses.append((f, l))
    distances.append((f, d))
key(dolly_rig, "location", positions)
key(dolly_rig, "rotation_quaternion", orientations)
key(data, "lens", lenses)
key(data.dof, "focus_distance", distances)
for marker in list(scene.timeline_markers):
    if marker.camera and 73 <= marker.frame < 433:
        scene.timeline_markers.remove(marker)
scene.timeline_markers.new("02   Chase    /    unbroken", frame=73).camera = cam
tree = scene.compositor_effects[0].node_group
socket = tree.nodes["Aperture"].inputs[1]
for link in tuple(socket.links):
    tree.links.remove(link)
socket.default_value = 1.0
scene.name = "01    IGNITION    /    Chase    •    2160"
scene.render.filepath = "//Renders/Chase_"
scene["Optics"] = (
    "Full-circle chase from the starting grid to the aerial checkpoint. No cut between frames 73 and 432."
)
note = next(t for t in bpy.data.texts if "Start here" in t.name)
original = note.as_string()
note.clear()
note.write(
    """CHASE    /    CAMERA STUDY

This copy has a continuous tracking shot in scene 01.
Play frames 73 through 432 to follow the same SW–07 flight from
the lights to the aerial gate. The aperture stays open.
Use 09 Chase > Dolly for the path. The camera is its child.
Local changes to the camera can trim the framing over the path.
Scene 02 and the guide below describe the original seven cuts.

"""
    + original
)
note.cursor_set(0)
scene.frame_set(324)
assert scene.camera == cam
DEST.parent.mkdir(parents=True, exist_ok=True)
bpy.ops.wm.save_as_mainfile(filepath=str(DEST), compress=True, relative_remap=False)
