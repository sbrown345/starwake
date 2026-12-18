import json
import math
import random
import sys
from bisect import bisect_right
from math import cos, pi, sin, tau
from pathlib import Path

import bpy
from bpy_extras.object_utils import world_to_camera_view
from mathutils import Matrix, Vector

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).parent))
from blender_art import Model, eye, pace_car, paint, pilot_eye, road, save_camera, scene, unit
import garage

out = Path(sys.argv[sys.argv.index("--") + 1]).resolve()
course = json.loads((out / "course.json").read_text())
nose = course.get("nose", False)
sections = course["sections"]
starts = [s["start"] for s in sections]
length = course["metres"]
closed = course["laps"] == 3
offset = length * (course["lap"] - 1)
names = ["Road", "Corkscrew", "Loop", "Jump", "Tunnel", "360 Tube", "Half-pipe", "Fork"]
flare = 80
tubes = [s for s in sections if s["kind"] == 5]
jumps = [s for s in sections if s["kind"] == 3]
platform_length = 68
lip_height = 48*unit
ribs = {}
rib_colors = ["ffac41", "64efff", "59afff", "a574ff", "ff5888"]
up = Vector((0, 0, 1))
origin = Vector((0, 0, 0))
scene.name = f"Starwake | {length} m | Lap {course['lap']}"
scene.cycles.samples = 6


def section(d):
    return sections[max(0, bisect_right(starts, d) - 1)]


def phase(s, d):
    return (d - s["start"]) / (s["end"] - s["start"])


def headings():
    if course["route"]:
        yield from course["heading"]
        return
    bends = course["bend"]
    turns = [section(i*8)["kind"] != 2 for i in range(len(bends))]
    yaw = [0.26*(bends[(i+1) % len(bends)] - bend) if closed else 0.034*bend
           for i, bend in enumerate(bends)]
    base = (tau - sum(step for step, turn in zip(yaw, turns) if turn)) / sum(turns) if closed else 0
    heading = 0
    for turn, step in zip(turns, yaw):
        yield heading
        if turn:
            heading += base + step


def path():
    points = [origin]
    road_steps = [0]
    for i, heading in enumerate(headings()):
        d = i*8 + 4
        s = section(d)
        forward = Vector((sin(heading), cos(heading), 0))
        if s["kind"] == 2:
            angle = tau * phase(s, d)
            across = forward.cross(up)
            forward = forward*cos(angle) + up*sin(angle) + across*(0.18*(1-cos(angle)))
        road_steps.append(road_steps[-1] + (s["kind"] != 2))
        points.append(points[-1] + forward*8)
    if (len(points)-1)*8 != length:
        raise ValueError("Sketch and compiled distances disagree")
    if closed:
        drift = points[-1] / road_steps[-1]
        points = [p - count*drift for p, count in zip(points, road_steps)]

    def sample(i):
        if closed:
            return points[i % (len(points)-1)]
        if i < 0:
            return points[0] + i*(points[1]-points[0])
        if i >= len(points):
            return points[-1] + (i-len(points)+1)*(points[-1]-points[-2])
        return points[i]
    return [sum((sample(i+j) for j in range(-5, 6)), origin)/11 for i in range(len(points))]


centres = path()


def centre(d):
    if closed:
        d %= length
    i = max(0, min(int(d/8), len(centres)-2))
    return centres[i].lerp(centres[i+1], d/8-i)


def pose(d):
    if closed:
        d %= length
    s = section(d)
    forward = (centre(d+5)-centre(d-5)).normalized()
    if s["kind"] == 2:
        tangent = centre(s["start"]+8) - centre(s["start"])
        side = tangent.cross(up)
        side -= forward * side.dot(forward)
        side.normalize()
    else:
        side = forward.cross(up).normalized()
    normal = side.cross(forward).normalized()
    t = phase(s, d)
    angle = 0
    if s["kind"] == 1:
        angle = s["hand"]*tau*t*t*(3-2*t)
    right = side*cos(angle) - normal*sin(angle)
    return centre(d), right, forward, right.cross(forward)


def bake_circuit():
    samples = []
    for d in range(0, length + 1, 32):
        pos, side, forward, _ = pose(d)
        look = centre(d+160) - pos
        lateral = 466*look.dot(side)/(68+look.dot(forward))
        samples.append(f"{lateral*68*(160+68)/160**2:.2f}")
    rows = [", ".join(samples[i:i+10]) for i in range(0, len(samples), 10)]
    (out / "CircuitView.mc").write_text(
        "import Toybox.Lang;\n\nfunction circuitBends() as Array<Float> {\n    return [\n        "
        + ",\n        ".join(rows) + "\n    ];\n}\n")


if closed and not course["route"] and course["lap"] == 1:
    bake_circuit()


def point(p, x=0, height=0):
    return p[0] + p[1]*x + p[3]*height


def strip(model, a, b, left, right, height, color):
    model.quad(color, point(a, left, height), point(a, right, height),
               point(b, right, height), point(b, left, height))


def ring(p, a, radius, level):
    return point(p, sin(a)*radius, level - cos(a)*radius)


def bore(p, depth):
    t = min(depth/flare, 1)
    curl = t*t*(3-2*t)
    level = 30 + 18*curl
    row = [ring(p, j*tau/16, 48, level) for j in range(16)]
    for j in range(-3, 4):
        row[j] = point(p, road*j/3).lerp(ring(p, j*tau/16, 48, 48), curl)
    hub = point(p, height=level)
    guides = [v.lerp(hub, 0.012) for v in row]
    if depth == 0:
        for j in range(-3, 4):
            guides[j] = row[j] + p[3]*0.1
    return row, guides, hub


def rib(model, s, d, row, hub):
    hue = rib_colors[((d-s["start"])//32-1) % len(rib_colors)]
    inner = [v.lerp(hub, 1/48) for v in row]
    ribs[d] = dict(center=hub, left=inner[-4], right=inner[4], top=inner[8], bottom=inner[0])
    for sign in (-1, 1):
        m = d + sign*8
        wall, _, axis = bore(pose(m), min(m-s["start"], s["end"]-m))
        rim = [v.lerp(w, 2/8) for v, w in zip(row, wall)]
        rim_hub = hub.lerp(axis, 2/8)
        edge = [v.lerp(rim_hub, 0.8/48) for v in rim]
        bands = [(inner, edge, hue), (edge, rim, "fffddd" if sign < 0 else "513774")]
        for a, b, color in bands:
            if sign < 0:
                a, b = b, a
            for j in range(-8, 8):
                model.quad(color, a[j], a[j+1], b[j+1], b[j])


def portal(model, p, mouth, inside):
    hub = point(p, height=30)
    outer = [hub.lerp(v, 1.27 if j % 4 in (1, 2) else 1.21) for j, v in enumerate(mouth)]
    for j in range(-8, 8):
        u, v = mouth[j], mouth[j+1]
        for scale, color in [(1.06, "ffac41"), (1.09, "fff2b2"), (1.12, "201c44")]:
            a, b = hub.lerp(mouth[j], scale), hub.lerp(mouth[j+1], scale)
            model.quad(color, u, v, b, a)
            u, v = a, b
        model.quad("554889" if j % 2 else "434379", u, v, outer[j+1], outer[j])
        model.quad("322557", outer[j], outer[j+1], inside[j+1], inside[j])


def markings(d):
    if d % 32 < 16:
        yield 10, 0.44, "a5c3f2"
    yield 29, 0.65, "45eaff"
    yield 32, 1.9, "efffff" if d % 16 else "254576"
    yield 35, 1.1, "ff2361"


def enclosure(model, s, d, p, q):
    tube = s["kind"] == 5
    start, end = s["start"], s["end"]
    depths = [min(m-start, end-m) if tube else 0 for m in (d, d+8)]
    a, lines_a, hub = bore(p, depths[0])
    b, lines_b, _ = bore(q, depths[1])
    nearest = min(depths)
    throat = tube and nearest < flare
    if d == start and (tube or section(start-1)["kind"] != 5):
        portal(model, p, a, b)
    if d+8 == end:
        portal(model, q, b, a)
    if d > start and (d-start) % 32 == 0:
        if tube:
            rib(model, s, d, a, hub)
        elif section(start-1)["kind"] != 5:
            ribs[d] = dict(center=hub, left=a[-4], right=a[4], top=a[8], bottom=a[0])
    for j in range(-8, 8):
        panel = j if j >= 0 else -j-1
        floor = panel < 3
        if floor and not tube:
            continue
        shade = "271f4c" if j % 2 else "151735"
        if floor and throat:
            shade = ["232a48", "293259", "363166"][panel]
        if tube and nearest == 0:
            bands = [(0.22, "ffac41"), (0.3, "fff2b2"), (0.7, "564779"),
                     (0.78, "fff2b2"), (1, "ffac41")]
        elif not tube and (d-start) % 32 == 0:
            hue = rib_colors[(d//96) % len(rib_colors)]
            bands = [(0.1, "fffddd"), (0.38, hue), (1, shade)]
        else:
            bands = [(1, shade)]
        u, v = a[j], a[j+1]
        for t, tint in bands:
            x, y = a[j].lerp(b[j], t), a[j+1].lerp(b[j+1], t)
            model.quad(tint, u, v, y, x)
            u, v = x, y

    bore_markings(model, lines_a, lines_b, d, tube, throat)


def bore_markings(model, a, b, d, tube, throat):
    for j in range(-8, 8, 2):
        if abs(j) <= 2 and not tube:
            continue
        model.quad("707ad1", a[j], b[j], b[j].lerp(b[j+1], 0.045), a[j].lerp(a[j+1], 0.045))
    if throat:
        for sign in (-1, 1):
            for x, width, tint in markings(d):
                panel = int(x*3/road)
                i, j = sign*panel, sign*(panel+1)
                low, high = ((x+edge*width/2)*3/road - panel for edge in (-1, 1))
                model.quad(tint, a[i].lerp(a[j], low), a[i].lerp(a[j], high),
                           b[i].lerp(b[j], high), b[i].lerp(b[j], low))


def jump(t):
    return (48 + 2240*t) * (1-t)*unit


def ramp_height(d):
    for s in jumps:
        gap = s["start"] - d
        if 0 <= gap < platform_length:
            return lip_height*(1-gap/platform_length)
    return 0


def platform(start, name, color):
    deck = Model()
    coords = []
    rows = []
    for m in range(start, start+platform_length+1, 4):
        p = pose(m)
        height = ramp_height(m)
        t = (m-start)/platform_length
        span = 0.56 + 0.44*t if name == "Precision0" else 1
        rows.append([(point(p, road*span*x/4, height), (0.5 + span*x/8/(1+t), 2*t/(1+t)))
                     for x in range(-4, 5)])
    for a, b in zip(rows, rows[1:]):
        for col in range(8):
            corners, uv = zip(a[col], a[col+1], b[col+1], b[col])
            coords.extend(uv)
            deck.quad(color, *corners)
    mesh = deck.link(f"{start:05} m | {name}").data
    uv = mesh.uv_layers.new()
    for loop, coord in zip(uv.data, coords):
        loop.uv = coord
    if name in bpy.data.materials:
        mesh.materials[0] = bpy.data.materials[name]
        return
    mat = paint(color).copy()
    mat.name = name
    mesh.materials[0] = mat
    nodes = mat.node_tree.nodes
    image = nodes.new("ShaderNodeTexImage")
    image.image = bpy.data.images.load(str(Path(__file__).parent / "resources/drawables" / f"{name}.png"))
    image.image.pack()
    mat.node_tree.links.new(image.outputs["Color"], nodes["Emission"].inputs["Color"])


def ease(t):
    t = min(1, max(0, t))
    return t*t*(3-2*t)


def fork_offset(s, d):
    return ease((min(d-s["start"], s["end"]-d) - 128)/160)


def bank(s, d):
    return 174*ease(min(d-s["start"], s["end"]-d)/(0.19*(s["end"]-s["start"])))


def pavement(s, d, lateral, side):
    x, lift, slope = lateral, 0, 0
    if s["kind"] == 7:
        t = fork_offset(s, d)
        x += side*94*t
        if side > 0:
            lift = 64*t
    elif s["kind"] == 6 and abs(x) > 66:
        slope = side*bank(s, d)/182
        lift = (x-side*66)*slope
    return x*unit, lift*unit, slope


def channel(track, s, d, p, q):
    def edge(x, sign, level=0):
        r, a, _ = pavement(s, d, x, sign)
        t, b, _ = pavement(s, d+8, x, sign)
        return point(p, r, a+level), point(q, t, b+level)

    def band(left, right, side, color, level=0):
        a, b = edge(left, side, level)
        c, e = edge(right, side, level)
        track.quad(color, a, c, e, b)

    if s["kind"] == 6:
        band(-66, 66, 0, "14254b")
        for side in (-1, 1):
            band(side*66, side*248, side, "243467")
            for x, w, tint in [(66, 4, "38e5ee"), (136, 2, "475b9c"), (233, 5, "fb548c"), (245, 3, "85fbff")]:
                band(side*(x-w), side*(x+w), side, tint, 0.12)
    else:
        for sign, lo, hi, body, edge_color in [(-1, -248, 38, "232a48", "65fbfc"), (1, 38, 248, "38214f", "ff7946")]:
            band(lo, hi, sign, body)
            for x in (lo, hi-5):
                band(x, x+5, sign, edge_color, 0.1)
            if d % 32 < 16:
                mid = (lo+hi)/2
                band(mid-2, mid+2, sign, "ffd46c" if sign > 0 else "8e9ecc", 0.12)


def deck_strip(track, d, p, q, color):
    strip(track, p, q, -road, road, 0, color)
    for sign in (-1, 1):
        for x, w, tint in markings(d):
            strip(track, p, q, sign*x-w/2, sign*x+w/2, 0.1, tint)


for s in jumps:
    platform(s["start"]-platform_length, "JumpRamp", "f7a336")
    platform(s["end"], "Precision0" if s.get("narrow") else "JumpLand", "35ccab")


for s in sections:
    a, b, kind = s["start"], s["end"], s["kind"]
    title = f"{a:05} m | {names[kind]}"
    track = Model()
    scene.timeline_markers.new(title, frame=1+a//8)
    near, far = a, b
    for leap in jumps:
        if b <= leap["start"]:
            far = min(far, leap["start"]-platform_length)
        if a >= leap["end"]:
            near = max(near, leap["end"]+platform_length)
    for d in range(a, b, 8):
        p, q = pose(d), pose(min(b, d+8))
        if kind == 3:
            for sign in (-1, 1):
                h0, h1 = jump(phase(s, d)), jump(phase(s, min(b, d+8)))
                tint = "ffd479" if (d-a) % 64 < 16 else "84557e"
                x = sign*16
                track.quad(tint, point(p, x-0.6, h0), point(p, x+0.6, h0),
                           point(q, x+0.6, h1), point(q, x-0.6, h1))
            continue
        if kind in (4, 5):
            enclosure(track, s, d, p, q)
        if kind == 5 or d >= far or d+8 <= near:
            continue
        if kind in (6, 7):
            channel(track, s, d, p, q)
            continue
        color = ["232a48", "372457", "163e57", "", "181932"][kind]
        deck_strip(track, d, pose(near) if d < near else p, pose(far) if d+8 > far else q, color)
    if track.points:
        track.link(title)


if not closed:
    runout = Model()
    for start, end in [(-32, 0), (length, length+400)]:
        for d in range(start, end, 8):
            deck_strip(runout, d, pose(d), pose(d+8), "232a48")
    extension = runout.link("Starting grid and finish runout")

for metre in ([0] if closed else [0, length]):
    line = Model()
    width = 409*unit/22
    for row in range(3):
        p = pose(metre-5+10*row/3)
        q = pose(metre-5+10*(row+1)/3)
        for col in range(-11, 11):
            strip(line, p, q, col*width, (col+1)*width, 0.16, "fbffff" if (col+row)%2 else "18132b")
    line.link(f"{metre:05} m | Start / finish")


def pad_anchor(pad):
    d = pad["metre"]
    s = section(d)
    p = pose(d)
    if s["kind"] == 5:
        return ring(p, pi*pad["lane"], 47, 48)
    height = jump(phase(s, d)) + 5 if s["kind"] == 3 else ramp_height(d) + 0.25
    x, rise, _ = pavement(s, d, pad["lane"]*193, 1 if pad["lane"] > 0 else -1)
    return point(p, x, height + rise)


def pad_tiles(pad):
    for offset in ([84, 28] if pad["repair"] else [0]):
        yield dict(pad, metre=pad["metre"]-offset)


for pad in (piece for source in course["pads"] for piece in pad_tiles(source)):
    d = pad["metre"]
    p = pose(d)
    anchor = pad_anchor(pad)
    tile = Model()
    color = "42efbd" if pad["repair"] else "ff9326"
    kind = section(d)["kind"]
    if kind == 3:
        for j in range(24):
            u, v = j*tau/24, (j+1)*tau/24
            tint = color if pad["repair"] else ("74fcff" if j % 6 else "ffcf66")
            tile.quad(tint, ring(p,u,10,0), ring(p,u,12,0), ring(p,v,12,0), ring(p,v,10,0))
        if pad["repair"]:
            for x, y in [(10,0),(-10,0),(0,10),(0,-10)]:
                for w, h in [(2.25,0.8),(0.8,2.25)]:
                    tile.quad("ffffff", point(p,x-w,y-h), point(p,x+w,y-h),
                              point(p,x+w,y+h), point(p,x-w,y+h))
        tile.link(f"{d:05} m | {'Repair' if pad['repair'] else 'Boost'} gate", anchor - p[0])
    else:
        side = p[1]
        if kind == 5:
            angle = pi*pad["lane"]
            side = p[1]*cos(angle) + p[3]*sin(angle)
        if kind == 6:
            _, _, tilt = pavement(section(d), d, pad["lane"]*193, 1 if pad["lane"] > 0 else -1)
            side = side + p[3]*tilt
        depth = 28 if pad["repair"] else 12
        r, f = side*(193*0.36*unit), p[2]*depth
        if kind in (6, 7):
            anchors = [pad_anchor(dict(pad, metre=d+k)) for k in (-depth, depth)]
            f = (anchors[1]-anchors[0])/2
        if ramp_height(d):
            f += p[3]*(depth*lip_height/platform_length)
        tile.quad(color, -r-f, r-f, r+f, -r+f)
        lift = side.cross(p[2])*0.1
        if pad["repair"]:
            for h, w in [(0.72,0.16), (0.16,0.72)]:
                tile.quad("f3ffff", lift-w*r-h*f, lift+w*r-h*f, lift+w*r+h*f, lift-w*r+h*f)
        else:
            for i in (-0.8,-0.3,0.2):
                for sign in (-1,1):
                    tip = lift + (i+0.31)*f
                    root = lift + sign*0.85*r + i*f
                    tile.quad("fff4b6", root, tip, tip+0.25*f, root+0.25*f)
        tile.link(f"{d:05} m | {'Repair' if pad['repair'] else 'Boost'}", anchor)

craft = pace_car()
lens = bpy.data.cameras.new("Nose" if nose else "Chase | 68 m")
lens.lens = lens.sensor_width = 36
lens.clip_start = 2 if nose else 38
lens.clip_end = 3500
camera = bpy.data.objects.new("Nose" if nose else "Chase", lens)
scene.collection.objects.link(camera)
scene.camera = camera
camera.rotation_mode = craft.rotation_mode = "QUATERNION"
scene.render.fps = 30
scene.frame_start, scene.frame_end = 1, 1 + length//8


def orient(obj, axes):
    rot = Matrix(axes).transposed().to_quaternion()
    if obj.rotation_quaternion.dot(rot) < 0:
        rot.negate()
    obj.rotation_quaternion = rot


def lift_at(s, d):
    return jump(phase(s, d)) if s["kind"] == 3 else ramp_height(d)


def place_car(obj, d, lane):
    if closed:
        d %= length
    p = pose(d)
    s = section(d)
    _, side, forward, normal = p
    lift = lift_at(s, d)
    if s["kind"] == 5:
        angle = pi*lane
        side = p[1]*cos(angle) + p[3]*sin(angle)
        normal = side.cross(forward)
        obj.location = ring(p, angle, 48, 48)
    else:
        x, rise, grade = pavement(s, d, lane*193, 1 if lane > 0 else -1)
        lift += rise
        side = (side + normal*grade).normalized()
        normal = side.cross(forward)
        obj.location = point(p, x, lift)
    orient(obj, (side, forward, normal))


def move(driver, lane=0, boost_ms=0, bank=0):
    place_car(craft, driver, lane)
    d = driver + (68 if nose else 0)
    if closed:
        d %= length
    p = pose(d)
    s = section(d)
    t = phase(s, d)
    seat = section(driver)
    flight = phase(seat, driver) if seat["kind"] == 3 else 0
    air = 4*flight*(1-flight)
    pan = 16*sin((offset+driver)*0.006) - 11*min(1, boost_ms/460)
    horizon = 214 + pan*0.6 if nose else 133 + pan
    if s["kind"] == 2:
        horizon += 72*sin(t*pi)
    if air:
        horizon += air*(0.5-flight)*105
    wall_side = 1 if lane > (0.17 if s["kind"] == 7 else 0) else -1
    lateral, rise, _ = pavement(s, d, lane*193, wall_side)
    if nose:
        lateral += bank*15*unit
        roll = bank * (0.14 if closed and not course["route"] else 0.125)
    else:
        lateral -= lane*46*unit
        roll = bank*0.045
    lift = lift_at(seat, driver) + rise
    height = pilot_eye if nose else (352-horizon)*unit
    eye = point(p, lateral, height + lift-air*92*unit)
    for tube in tubes:
        if tube["start"]-192 <= d < tube["end"]:
            w = min(1, 1+(d-tube["start"])/192, (tube["end"]-d)/192)
            blend = w*w*(3-2*w)
            tube_horizon = 207 + 12*sin((offset+d)*0.3/32)
            horizon += (tube_horizon-horizon)*blend
            phi = pi*lane*(1 if section(driver)["kind"] == 5 else 0.42)
            orbit = (48-pilot_eye)*blend if nose else 43 - 105*unit
            if d < tube["start"]:
                roll *= 1-blend
                orbit *= blend
                x = lateral*(1-blend)
            else:
                roll = 0
                x = 0
            z = pilot_eye if nose else (352-horizon)*unit + (5-14*unit)*blend
            eye = point(p, x + orbit*sin(phi), z + orbit*(1-cos(phi)))
            break
        if nose and section(driver)["kind"] == 5 and tube["end"] <= d < tube["end"]+68:
            roll = 0
            eye = point(p, 0, height + lift)
            break
    camera.location = eye - p[2]*68
    lens.shift_y = (horizon-233)/466
    side = (p[1] + p[3]*roll).normalized()
    orient(camera, (side, side.cross(p[2]), -p[2]))


for frame in range(1, scene.frame_end+1):
    move((frame-1)*8)
    for obj in (camera, craft):
        obj.keyframe_insert("location", frame=frame)
        obj.keyframe_insert("rotation_quaternion", frame=frame)
    lens.keyframe_insert("shift_y", frame=frame)

overview = bpy.data.cameras.new("Course survey")
overview.type = "ORTHO"
atlas = bpy.data.objects.new("Course survey", overview)
scene.collection.objects.link(atlas)
atlas.rotation_euler = (math.radians(32), 0, math.radians(-25))
rotation = atlas.rotation_euler.to_matrix()
bounds = [rotation.transposed() @ p for p in centres]
low = Vector([min(p[i] for p in bounds) for i in range(3)])
high = Vector([max(p[i] for p in bounds) for i in range(3)])
extent = max(high.x-low.x, high.y-low.y)
overview.ortho_scale = extent + 210
overview.clip_end = 2*extent + 4000
atlas.location = rotation @ ((low+high)*0.5 + up*(extent+1500))
scene.frame_set(1)

nodes = scene.world.node_tree.nodes
links = scene.world.node_tree.links
direction = nodes.new("ShaderNodeTexCoord")
split = nodes.new("ShaderNodeSeparateXYZ")
gradient = nodes.new("ShaderNodeValToRGB")
ramp = gradient.color_ramp
ramp.elements[0].color = (1, 0.16, 0.11, 1)
ramp.elements[1].color = (0.003, 0.004, 0.026, 1)
ramp.elements.new(0.14).color = (0.24, 0.025, 0.22, 1)
ramp.elements.new(0.34).color = (0.032, 0.008, 0.102, 1)
links.new(direction.outputs["Generated"], split.inputs[0])
links.new(split.outputs["Z"], gradient.inputs[0])
links.new(gradient.outputs[0], nodes.get("Background").inputs[0])


def roadside_towers(model):
    styles = [
        ("101638", "78eaff", (8, 12, 32, 56, 60, 88, 108)),
        ("20143e", "ff829f", (8, 24, 28, 52, 76, 96, 100)),
        ("181637", "ffb387", (12, 36, 40, 60, 84, 88, 112)),
        ("101c42", "6ed5ff", (8, 12, 36, 56, 80, 104, 108)),
    ]
    seeds = []
    seed = 151
    for i in range(128):
        seed = (seed*25173 + 13849) & 65535
        if i and seed >> 14 == seeds[-1] >> 14:
            seed ^= 16384
        seeds.append(seed)
    for d in range(192, length, 192):
        s = section(d)
        if s["kind"] != 0 or (not course["route"] and section(s["start"]-1)["kind"] == 3):
            continue
        i = d//192
        seed = seeds[(i + length//64) & 127]
        sign = 1 if i % 2 else -1
        face, tint, windows = styles[seed >> 14]
        p = pose(d)
        roof = eye - (148 - ((seed >> 6) & 255))*unit
        corner = point(p, sign*(316 + (seed & 63))*unit, roof)
        width = (104 + ((seed >> 2) & 63))*unit
        left = min(0, sign*width)
        first = len(model.points)
        model.box(left, 0, -576*unit, width, 32, 576*unit, face, "302c64", "bc6c88")
        model.box(left+0.2*width, 6, 0, 0.55*width, 18, 0.05, "684977")
        for row in (0, *windows):
            z = -row*4.5*unit
            x, w = (0.16*width, 0.58*width) if row else (0, width)
            model.quad(tint, (left+x,-0.04,z), (left+x+w,-0.04,z),
                       (left+x+w,-0.04,z-0.55), (left+x,-0.04,z-0.55))
        for row in (0, 8, 12, 24, 44, 48, 72, 92, 96, 108):
            z = -row*4.5*unit
            x = -sign*0.04
            model.quad("8784c0", (x,0,z), (x,32,z), (x,32,z-0.52), (x,0,z-0.52))
        model.points[first:] = [corner + p[1]*x + p[2]*y + up*z for x,y,z in model.points[first:]]


district = Model()
roadside_towers(district)
rng = random.Random(151)
floor = min(p.z for p in centres) - 135
for i, p in enumerate(centres[::32]):
    right = pose(i*256)[1]
    for sign in (-1, 1):
        for row in range(3):
            v = p + right * (sign * (185 + rng.random()*600))
            h = rng.uniform(36, 112)
            district.box(v.x, v.y, floor, 40, 40, h, "251a49", "392962", "805081")
            district.box(v.x, v.y, floor+h-3, 40.5, 40.5, 1.5, rng.choice(["faa0a1", "6dd3f5"]))
for start, end in zip(centres[::32],centres[32::32]):
    for j in range(16):
        p = start.lerp(end,j/16)
        district.box(p.x-2200, p.y, floor, 4400, 0.8, 0.4, "522356")
mid = (centres[0]+centres[-1])*0.5
span = length+2400
district.box(mid.x-span, mid.y-span, floor-3, 2*span, 2*span, 2, "0d0b27")
city = district.link("Undercity")
save_camera(out / "Track.blend")
scene.camera = atlas
city.hide_render = True
if not closed:
    extension.hide_render = True
dusk = ramp.elements[0].color[:]
ramp.elements[0].color = (0.006, 0.009, 0.031, 1)
scene.render.resolution_x = scene.render.resolution_y = 1100
scene.render.filepath = str(out / "overview.png")
bpy.ops.render.render(write_still=True)
ramp.elements[0].color = dusk
city.hide_render = False
if not closed:
    extension.hide_render = False
scene.camera = camera
scene.render.resolution_x = scene.render.resolution_y = 466
for obj in (camera, craft, lens):
    obj.animation_data_clear()


def project(world):
    pt = world_to_camera_view(scene, camera, world)
    if pt.z > 0:
        return [466*pt.x, 466*(1-pt.y)]


def reference_rings():
    for metre, points in ribs.items():
        if world_to_camera_view(scene, camera, points["center"]).z >= lens.clip_start:
            yield dict(metre=metre, **{key: project(v) for key, v in points.items()})


def rival_hulls():
    groups = garage.machine()
    parts = [part for group in groups for part in group.objects]
    hulls = []
    for name, palette in garage.LIVERIES:
        garage.livery(parts, palette)
        bpy.context.view_layer.update()
        model = Model()
        for part in parts:
            if part.type != "MESH":
                continue
            start = len(model.points)
            for v in part.data.vertices:
                local = (part.matrix_world @ v.co - garage.CENTRE) / garage.SCALE
                model.points.append(local * (1.47 * unit / 3) + Vector((0, 0, 5)))
            color = bytes(round(v**(1/2.2)*255) for v in part.active_material.diffuse_color[:3]).hex()
            for face in part.data.polygons:
                model.faces.append([start + i for i in face.vertices])
                model.colors.append(color)
        obj = model.link(name)
        hulls.append(obj.data)
        bpy.data.objects.remove(obj, do_unlink=True)
    bpy.data.batch_remove(parts + groups)
    return hulls


def opponent(index):
    obj = bpy.data.objects.new(f"Rival {index}", hulls[index % len(hulls)])
    obj.rotation_mode = "QUATERNION"
    scene.collection.objects.link(obj)
    return obj


def car_center(obj):
    return obj.location + obj.rotation_quaternion @ Vector((0, 0, 5))


def reference_traffic(active):
    graph = bpy.context.evaluated_depsgraph_get()
    for index, obj in active.items():
        center = car_center(obj)
        pt = world_to_camera_view(scene, camera, center)
        if not (lens.clip_start <= pt.z <= lens.clip_end and 0 <= pt.x < 1 and 0 < pt.y <= 1):
            continue
        ray = center - camera.location
        start = camera.location + ray*(lens.clip_start/pt.z)
        hit, _, _, _, target, _ = scene.ray_cast(graph, start, ray, distance=(center-start).length)
        if not hit or target == obj:
            local = obj.rotation_quaternion.inverted() @ -ray
            yaw = math.degrees(math.atan2(local.x, -local.y))
            pitch = math.degrees(math.atan2(local.z, math.hypot(local.x, local.y)))
            yield dict(id=index, center=project(center), yaw=yaw, pitch=pitch)


hulls = rival_hulls() if any(shot.get("traffic") for shot in course["shots"]) else []
opponents = {}
results = []
for index, shot in enumerate(course["shots"]):
    move(shot["metre"], shot["lane"], shot.get("boostMs", 0), shot.get("bank", 0))
    active = {}
    for rival in shot.get("traffic", []):
        i = rival["id"]
        if i not in opponents:
            opponents[i] = opponent(i)
        active[i] = opponents[i]
        place_car(active[i], shot["metre"] + rival["gap"], rival["lane"])
    for i, obj in opponents.items():
        obj.hide_render = obj.hide_viewport = i not in active
    bpy.context.view_layer.update()
    scene.render.filepath = str(out / f"reference-{index}.png")
    bpy.ops.render.render(write_still=True)
    car = None if nose else project(car_center(craft))
    pad = next((pad for pad in course["pads"] if pad["metre"] == shot.get("padMetre")), None)
    ground = project(pad_anchor(dict(pad, metre=shot.get("tileMetre", pad["metre"])))) if pad else None
    results.append(dict(shot, name=names[shot["kind"]], referenceCar=car, referencePad=ground,
                        referenceTraffic=list(reference_traffic(active)),
                        referenceRings=list(reference_rings()),
                        carError=None if nose else math.dist(shot["car"], car),
                        padError=math.dist(shot["pad"], ground) if ground and shot.get("pad") else None))
(out / "comparison.json").write_text(json.dumps(results, indent=2))
