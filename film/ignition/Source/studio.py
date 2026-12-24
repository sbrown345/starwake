import os
import random
from math import atan2, cos, pi, sin, tau
from math import radians as rad
from pathlib import Path

import bmesh
import bpy
from mathutils import Euler, Matrix
from mathutils import Vector as V

SRC = Path(__file__).resolve().parent
ROOT = SRC.parent
OUT = Path(os.environ.get("IGNITION_OUT", ROOT / "Ignition-rebuilt.blend")).resolve()
RNG = random.Random(2707)
FPS = 48
END = 576
S = bpy.context.scene
D = bpy.data


def color(s, power=1.0):
    if not isinstance(s, str):
        return tuple(s)

    def linear(t):
        return (t / 12.92 if t <= 0.04045 else ((t + 0.055) / 1.055) ** 2.4) * power

    return tuple(linear(x / 255) for x in bytes.fromhex(s)) + (1.0,)


def group(title, parent=None):
    g = D.collections.new(title)
    (parent or S.collection).children.link(g)
    return g


def put(col, name, data=None, loc=(0, 0, 0), parent=None):
    a = D.objects.new(name, data)
    col.objects.link(a)
    if parent:
        a.parent = parent
    a.location = loc
    return a


def null(col, name, loc=(0, 0, 0), parent=None, size=0.65):
    a = put(col, name, None, loc, parent)
    a.empty_display_type = "PLAIN_AXES"
    a.empty_display_size = size
    return a


def key(a, prop, pairs, linear=False):
    for frame, value in pairs:
        setattr(a, prop, value)
        a.keyframe_insert(data_path=prop, frame=frame)
    if linear:
        curves(a.id_data, "LINEAR", a.path_from_id(prop))
    return a


def curves(obj, mode, path=None):
    if not obj.animation_data or not obj.animation_data.action:
        return
    for layer in obj.animation_data.action.layers:
        for strip in layer.strips:
            for bag in strip.channelbags:
                for c in bag.fcurves:
                    if path and path != c.data_path:
                        continue
                    for kp in c.keyframe_points:
                        kp.interpolation = mode


def node(tree, kind, x=0, y=0, label=""):
    n = tree.nodes.new(kind)
    n.location = x, y
    if label:
        n.label = n.name = label
    return n


def con(t, a, b):
    t.links.new(a, b)


def shade(m):
    return next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED")


def material(name, hex, metal=0.0, rough=0.4, coat=0.0, glow=0, emit=None):
    m = D.materials.new(name)
    c = color(hex)
    m.diffuse_color = c
    m.metallic = metal
    m.roughness = rough
    s = shade(m)
    for k, v in [
        ("Base Color", c),
        ("Metallic", metal),
        ("Roughness", rough),
        ("Coat Weight", coat),
        ("Coat Roughness", 0.115),
        ("Emission Color", color(emit) if emit else c),
        ("Emission Strength", glow),
    ]:
        s.inputs[k].default_value = v
    if glow > 0:
        m.cycles.emission_sampling = "NONE"
    return m


def luminous(name, hex, power=1.0, light=False):
    m = material(name, hex, 0.3, 0.23, 0.14, power)
    if light:
        m.cycles.emission_sampling = "FRONT"
    return m


def level(mat, pairs, linear=False):
    key(shade(mat).inputs["Emission Strength"], "default_value", pairs, linear)


def micro(m, scale, roughness0, roughness1, amount=0, dist=0.001, ratio=(1, 1, 1)):
    tree = m.node_tree
    coord = node(tree, "ShaderNodeTexCoord", -1140, 60)
    vec = coord.outputs["Object"]
    if ratio != (1, 1, 1):
        mul = node(tree, "ShaderNodeVectorMath", -932, 80)
        mul.operation = "MULTIPLY"
        mul.inputs[1].default_value = ratio
        con(tree, vec, mul.inputs[0])
        vec = mul.outputs[0]
    noise = node(tree, "ShaderNodeTexNoise", -710, 80, "Surface finish")
    noise.inputs["Scale"].default_value = scale
    noise.inputs["Detail"].default_value = 3
    noise.inputs["Roughness"].default_value = 0.64
    con(tree, vec, noise.inputs[0])
    mix = node(tree, "ShaderNodeMapRange", -458, 70, "Roughness range")
    mix.inputs[1].default_value = 0.24
    mix.inputs[2].default_value = 0.76
    mix.inputs[3].default_value = roughness0
    mix.inputs[4].default_value = roughness1
    con(tree, noise.outputs[0], mix.inputs[0])
    con(tree, mix.outputs[0], shade(m).inputs["Roughness"])
    if amount > 0:
        b = node(tree, "ShaderNodeBump", -435, -290, "Micro relief")
        b.inputs["Strength"].default_value = amount
        b.inputs["Distance"].default_value = dist
        con(tree, noise.outputs[0], b.inputs["Height"])
        con(tree, b.outputs[0], shade(m).inputs["Normal"])


def skin(col, name, verts, faces, mat, smooth=False, bevel=0, parent=None, fix=False, loc=(0, 0, 0)):
    data = D.meshes.new(name)
    data.from_pydata(verts, [], faces)
    data.update()
    if fix:
        bm = bmesh.new()
        bm.from_mesh(data)
        bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
        bm.to_mesh(data)
        bm.free()
    if mat:
        data.materials.append(mat)
    o = put(col, name, data, loc, parent)
    if smooth:
        data.polygons.foreach_set("use_smooth", [True] * len(faces))
    if bevel:
        rounding(o, bevel)
    return o


def rounding(o, width, steps=3):
    b = o.modifiers.new("Machined fillet", "BEVEL")
    b.width = width
    b.segments = steps
    b.limit_method = "ANGLE"
    b.angle_limit = 0.52
    b.harden_normals = True
    w = o.modifiers.new("Face weighting", "WEIGHTED_NORMAL")
    w.keep_sharp = True


cube = [(-1, -1, -1), (1, -1, -1), (1, 1, -1), (-1, 1, -1), (-1, -1, 1), (1, -1, 1), (1, 1, 1), (-1, 1, 1)]
cube_faces = [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]


class Batch:
    def __init__(self):
        self.v = []
        self.f = []

    def add(self, verts, faces):
        n = len(self.v)
        self.v.extend(verts)
        self.f.extend(tuple(n + i for i in face) for face in faces)

    def box(self, p, size, rotation=None):
        x, y, z = p
        w, l, h = [d * 0.5 for d in size]
        if rotation is not None:
            R = rotation if isinstance(rotation, Matrix) else Euler(rotation).to_matrix()
            coords = [V(p) + R @ V((a * w, b * l, c * h)) for a, b, c in cube]
        else:
            coords = [(x + a * w, y + b * l, z + c * h) for a, b, c in cube]
        self.add(coords, cube_faces)

    def plane(self, *vs):
        self.add(vs, [tuple(range(len(vs)))])

    def bake(self, col, name, m, bevel=0, parent=None):
        if self.v:
            return skin(col, name, self.v, self.f, m, bevel=bevel, parent=parent)


def box(col, name, p, size, m, bevel=0, rot=None, parent=None):
    b = Batch()
    b.box((0, 0, 0), size)
    a = b.bake(col, name, m, bevel, parent)
    a.location = p
    if rot:
        a.rotation_euler = rot
    return a


def curve(col, name, path, r, m, parent=None, cyclic=False, precision=2):
    data = D.curves.new(name, "CURVE")
    data.dimensions = "3D"
    data.bevel_depth = r
    data.bevel_resolution = precision
    data.resolution_u = 1
    spline = data.splines.new("POLY")
    spline.points.add(len(path) - 1)
    for pt, p in zip(spline.points, path):
        pt.co = (*p, 1)
    spline.use_cyclic_u = cyclic
    data.materials.append(m)
    return put(col, name, data, parent=parent)


def axial(
    col, name, pos, profile, m, N=96, ratio=1.0, closed=True, smooth=True, parent=None, span=(0, tau), bevel=0.0
):
    full = span[1] - span[0] >= tau - 0.00001
    n = N if full else N + 1
    pts = []
    faces = []
    for r, y in profile:
        for i in range(n):
            a = span[0] + (span[1] - span[0]) * i / N
            pts.append((r * cos(a), y, r * sin(a) * ratio))
    for j in range(len(profile) - (not closed)):
        p = n * j
        q = n * ((j + 1) % len(profile))
        for i in range(N):
            k = (i + 1) % n
            faces.append((p + i, q + i, q + k, p + k))
    if not full and closed:
        faces += [tuple(range(0, len(pts), n)), tuple(reversed(range(n - 1, len(pts), n)))]
    return skin(col, name, pts, faces, m, smooth, bevel, parent, closed, pos)


def rim(col, name, pos, r, w, depth, m, **kw):
    return axial(
        col,
        name,
        pos,
        [(r - w, -depth * 0.5), (r, -depth * 0.5), (r, depth * 0.5), (r - w, depth * 0.5)],
        m,
        **kw,
    )


def aim(o, target):
    o.rotation_euler = (V(target) - o.location).to_track_quat("-Z", "Y").to_euler()


def light(col, name, pos, at, watts, size, rgb, h=None, parent=None):
    data = D.lights.new(name, "AREA")
    data.shape = "RECTANGLE"
    data.size = size
    data.size_y = h if h else size
    data.color = color(rgb)[:3]
    data.energy = watts
    a = put(col, name, data, pos, parent)
    aim(a, at)
    return a


def point(col, name, pos, watts, radius, rgb, parent=None):
    data = D.lights.new(name, "POINT")
    data.color = color(rgb)[:3]
    data.energy = watts
    data.shadow_soft_size = radius
    return put(col, name, data, pos, parent)


def dupe(col, what, name, pos, rotation=(0, 0, 0), scale=(1, 1, 1), parent=None):
    a = null(col, name, pos, parent)
    a.instance_type = "COLLECTION"
    a.instance_collection = what
    a.rotation_euler = rotation
    a.scale = scale
    return a


def perspective(col, name, frame, lens, locs, points, rolls, aperture=0, parent=None, linear=False):
    pivot = null(col, name + "  |  travel", parent=parent)
    mark = null(col, name + "  |  focus", parent=parent, size=0.2)
    mark.empty_display_type = "SPHERE"
    pivot.rotation_euler.x = pi / 2
    center = V(points[0][1]) - V(locs[0][1])
    pivot.rotation_euler.z = atan2(-center.x, center.y) if center.y < 0 else 0.0
    track = pivot.constraints.new("DAMPED_TRACK")
    track.target = mark
    track.track_axis = "TRACK_NEGATIVE_Z"
    data = D.cameras.new(name)
    data.sensor_fit = "HORIZONTAL"
    data.sensor_width = 36
    data.clip_start = 0.03
    data.clip_end = 1600
    cam = put(col, name, data, parent=pivot)
    if isinstance(lens, (int, float)):
        data.lens = lens
    else:
        key(data, "lens", lens)
    key(pivot, "location", locs, linear)
    key(mark, "location", points, linear)
    key(cam, "rotation_euler", [(i, (0, 0, rad(r))) for i, r in rolls])
    if aperture:
        data.dof.use_dof = True
        data.dof.focus_object = mark
        data.dof.aperture_fstop = aperture
        data.dof.aperture_blades = 9
        data.dof.aperture_ratio = 1.36
    data.passepartout_alpha = 1
    data.display_size = 0.4
    S.timeline_markers.new(name, frame=frame).camera = cam
    if frame == 1:
        S.camera = cam
    return cam


def setup():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    global S, D
    D = bpy.data
    S = bpy.context.scene
    S.name = "01    STARWAKE    /    IGNITION"
    S.render.engine = "CYCLES"
    S.render.film_transparent = False
    S.cycles.tile_size = 4096
    S.render.compositor_precision = "FULL"
    S.cycles.samples = 80
    S.cycles.use_adaptive_sampling = True
    S.cycles.adaptive_threshold = 0.016
    S.cycles.adaptive_min_samples = 12
    S.cycles.max_bounces = 5
    S.cycles.diffuse_bounces = 2
    S.cycles.glossy_bounces = 3
    S.cycles.transmission_bounces = 3
    S.cycles.transparent_max_bounces = 9
    S.cycles.volume_bounces = 0
    S.cycles.sample_clamp_indirect = 5
    S.cycles.blur_glossy = 0.85
    S.cycles.device = "GPU"
    S.cycles.use_denoising = True
    S.cycles.denoising_use_gpu = True
    S.render.use_motion_blur = True
    S.render.motion_blur_shutter = 0.42
    S.render.use_persistent_data = True
    S.render.resolution_x = 3840
    S.render.resolution_y = 2160
    S.render.resolution_percentage = 100
    S.render.fps = FPS
    S.frame_start = 1
    S.frame_end = END
    S.render.image_settings.file_format = "PNG"
    S.render.image_settings.color_mode = "RGB"
    S.render.image_settings.color_depth = "16"
    S.render.image_settings.compression = 12
    S.render.filepath = "//Renders/Ignition_"
    S.render.dither_intensity = 1
    S.view_settings.view_transform = "AgX"
    S.view_settings.look = "AgX - Medium High Contrast"
    S.view_settings.exposure = -0.32
    world = S.world = D.worlds.new("Eos    /    06:17")
    t = world.node_tree
    backdrop = t.nodes.get("Background")
    backdrop.inputs[1].default_value = 0.66
    env = node(t, "ShaderNodeTexEnvironment", -460, 20, "Eos  •  HDR sunrise")
    env.image = D.images.load(str(SRC / "Sunrise.exr"))
    env.image.pack()
    con(t, env.outputs["Color"], backdrop.inputs[0])
    S.render.use_compositing = True
    t = D.node_groups.new("Finish    /    optical print", "CompositorNodeTree")
    S.compositor_effects.new("Scene Effect").node_group = t
    t.interface.new_socket(name="Image", in_out="OUTPUT", socket_type="NodeSocketColor")
    inp = node(t, "CompositorNodeRLayers", -730, 0)
    prev = inp.outputs[0]
    for x, tpe, th, strength, size in [(-480, "Bloom", 1.6, 0.24, 0.38), (-235, "Streaks", 7.5, 0.11, 0.2)]:
        g = node(t, "CompositorNodeGlare", x, 0, tpe + "   /   lens")
        for nm, v in [
            ("Type", tpe),
            ("Quality", "High"),
            ("Strength", strength),
            ("Threshold", th),
            ("Smoothness", 0.28),
            ("Size", size),
            ("Streaks", 2),
            ("Iterations", 4),
            ("Fade", 0.895),
            ("Color Modulation", 0.08),
        ]:
            g.inputs[nm].default_value = v
        con(t, prev, g.inputs[0])
        prev = g.outputs[0]
    sat = node(t, "CompositorNodeHueSat", 30, 0, "Print saturation")
    sat.inputs["Saturation"].default_value = 1.14
    con(t, prev, sat.inputs[0])
    out = node(t, "NodeGroupOutput", 290, 0)
    con(t, sat.outputs[0], out.inputs[0])


def gpu():
    prefs = bpy.context.preferences.addons["cycles"].preferences
    try:
        prefs.compute_device_type = "OPTIX"
    except (TypeError, ValueError):
        return
    prefs.refresh_devices()
    for d in prefs.devices:
        d.use = d.type == "OPTIX"
    S.cycles.device = "GPU" if any(d.use for d in prefs.devices) else "CPU"


def load(name):
    path = SRC / (name + ".py")
    exec(compile(path.read_text(), str(path), "exec"), globals())


if __name__ == "__main__":
    setup()
    load("markings")
    load("vehicle")
    load("thrust")
    load("body")
    load("motion")
    load("circuit")
    load("race")
    load("cylinder")
    load("city")
    load("daybreak")
    load("edit")
    load("podium")
    load("titles")
    load("round")
    load("finish")
