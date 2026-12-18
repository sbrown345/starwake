import argparse
import json
import math
import sys
from math import cos, pi, radians, sin, tau
from pathlib import Path

import bmesh
import bpy
from bpy_extras.object_utils import world_to_camera_view
from mathutils import Vector

SCALE = 0.032
RADIUS = 425
CENTRE = Vector((0, 0, 8)) * SCALE
LIVERIES = [
    ("Amber", ("ff9208","fff629","0766a0","ff7009",1.03,0,0.55)),
    ("Jade", ("09ec9c","e6ff29","147a93","14ffd1",0.88,19,1.18)),
    ("Violet", ("b255ff","ff238b","822d98","ff44af",1.07,-3,1.32))
]


def linear(color):
    return tuple((n / 255) ** 2.2 for n in bytes.fromhex(color)) + (1.0,)


def group(label):
    c = bpy.data.collections.new(label)
    bpy.context.scene.collection.children.link(c)
    return c


def paint(label, color, metal=0.0, rough=0.3, coat=0.0, emission=0.0):
    m = bpy.data.materials.new(label)
    rgba = linear(color)
    m.diffuse_color = rgba
    m.metallic = metal
    m.roughness = rough
    node = m.node_tree.nodes.get("Principled BSDF")
    for name, value in {
        "Base Color": rgba, "Metallic": metal, "Roughness": rough,
        "Coat Weight": coat, "Coat Roughness": 0.16,
        "Emission Color": rgba, "Emission Strength": emission,
    }.items():
        node.inputs[name].default_value = value
    return m


def mesh(collection, name, mat, pts, faces, bevel=0, smooth=False):
    data = bpy.data.meshes.new(name)
    data.from_pydata([Vector(p) * SCALE for p in pts], [], faces)
    data.materials.append(mat)
    bm = bmesh.new()
    bm.from_mesh(data)
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    bm.to_mesh(data)
    bm.free()
    data.update()
    ob = bpy.data.objects.new(name, data)
    collection.objects.link(ob)
    if smooth:
        for poly in data.polygons:
            poly.use_smooth = True
    if bevel > 0:
        edge = ob.modifiers.new("Soft edge", "BEVEL")
        edge.width = bevel * SCALE
        edge.segments = 3
        edge.limit_method = "ANGLE"
        edge.angle_limit = radians(16)
        edge.harden_normals = True
        weight = ob.modifiers.new("Panel normals", "WEIGHTED_NORMAL")
        weight.keep_sharp = True
    return ob


def loft(collection, name, mat, rings, bevel=0, smooth=False, closed=True):
    n = len(rings[0])
    points = [v for ring in rings for v in ring]
    faces = []
    for a in range(0, len(points) - n, n):
        for j in range(n):
            k = (j + 1) % n
            faces.append((a+j, a+k, a+n+k, a+n+j))
    if closed:
        faces += [tuple(range(n)), tuple(range(len(points)-n, len(points)))]
    return mesh(collection, name, mat, points, faces, bevel, smooth)


def hull(collection, name, mat, stations, bevel=0.65):
    profile = [(-0.70, 1), (0.70, 1), (1, 0.46), (1, -0.48),
               (0.76, -1), (-0.76, -1), (-1, -0.48), (-1, 0.46)]
    return loft(collection, name, mat,
                [[(x+w*u, y, z+h*v) for u, v in profile] for y, x, z, w, h in stations], bevel)


def panel(collection, name, mat, outline, delta=(0, 0, -0.24), bevel=0.06):
    return loft(collection, name, mat, [outline, [Vector(p) + Vector(delta) for p in outline]], bevel)


def machine():
    body = group("01   Chassis   /   SW–07")
    cockpit = group("02   Canopy & cooling")
    pods = group("03   Outriggers")
    engines = group("04   Twin ion drives")
    wing = group("05   Aero surfaces")
    trim = group("06   Racing livery")
    mounts = group("07   Exhaust coordinates")
    ice = paint("Porcelain   /   pearl", "f9fbff", 0.19, 0.29, 0.45)
    red = paint("Signal   /   vermilion", "ff3316", 0.22, 0.245, 0.42, 0.22)
    dark_red = paint("Merlot   /   edge", "a20b13", 0.29, 0.25, 0.4)
    deep = paint("Abyss   /   carbon", "101528", 0.16, 0.34, 0.17)
    steel = paint("Graphite blue   /   alloy", "434e69", 0.72, 0.3, 0.12)
    chrome = paint("Titanium   /   machined", "a5bdd6", 0.79, 0.23, 0.32)
    glass = paint("Cerulean   /   mirror", "026599", 0.84, 0.14, 0.75, 0.08)
    cyan = paint("Cyan   /   plasma", "05bfff", 0.15, 0.23, 0, 4.2)
    core = paint("Ice   /   arc", "94ffff", 0.2, 0.19, 0, 9.6)
    stop = paint("Cherry   /   tail", "ff0836", 0.04, 0.2, 0, 5.0)
    sun = paint("Amber   /   marker", "ff9d16", 0, 0.21, 0, 4.0)

    hull(body, "Keel", deep, [(-59,0,-5,22,7), (-42,0,-3,54,12), (21,0,-1,52,9), (86,0,1,9,5)], 1.3)
    hull(body, "Lower lip", steel, [(-54,0,-10,22,2), (-40,0,-11,58,4), (32,0,-7,49,2), (88,0,1,10,2)])
    hull(body, "Monocoque", ice, [(-48,0,4,28,9), (-17,0,7,36,12), (38,0,7,29,10), (90,0,3,9,5)], 1.25)
    hull(trim, "Centre flash", red, [(-48,0,9,5.4,5), (28,0,14,5,5), (91,0,4,3.2,5)])
    hull(body, "Crash spine", deep, [(-41,0,12,23,5), (-13,0,15,27,8), (26,0,15,23,7), (65,0,11,12,4)])
    hull(cockpit, "Ceramic windshield surround", ice, [(-38,0,16,22,5), (-1,0,18,26,7.5), (28,0,18,22,6.8), (62,0,12,12,5)], 1.4)
    glass_stations = [(-32,21,13,2), (-28,22,18,4), (-16,23,22,11), (-4,24,22,14.4),
                      (11,24,21,15), (24,23,20,13), (41,20,16,9), (55,15,11,5), (58,14,8,3)]
    seal = loft(cockpit, "Carbon windscreen seal", deep, [
        [((rx+2.1)*sin(tau*i/40), y*1.045, z-2.2+(rz+0.6)*cos(tau*i/40)) for i in range(40)]
        for y,z,rx,rz in glass_stations
    ], smooth=True)
    seal.modifiers.new("Rubber seal", "SUBSURF").render_levels = 2
    dome = loft(cockpit, "Sapphire canopy", glass, [
        [(rx*sin(tau*i/40), y, z+rz*cos(tau*i/40)) for i in range(40)] for y,z,rx,rz in glass_stations
    ], smooth=True)
    rounded = dome.modifiers.new("Continuous curvature", "SUBSURF")
    rounded.levels = 2
    rounded.render_levels = 2
    for j in range(5):
        y, h = -46 + j*4, 15 + 2.1*j
        w = 17 - j * 0.55
        hull(cockpit, "Extractor %d" % (j+1), steel, [(y,0,h,w,1.1), (y+2,0,h+1.2,w,0.85)], 0.34)

    hull(body, "Rear bumper", deep, [(-60,0,2,25,6),(-46,0,8,26,6)])
    for x in (-17,-10,-4,4,10,17):
        hull(body, "Venturi fin", chrome, [(-62,x,-10,1,5),(-52,x,-6,1.35,7)], 0.36)
    hull(body, "Telemetry spine", steel, [(-61,0,6,13,5),(-50,0,8,15,6)])
    for x in range(-8,9,4):
        hull(trim, "Rear running light", stop, [(-61.4,x,6,1.15,2.4),(-61,x,6,1.2,2.6)], 0.1)

    hull(body, "Forward inlet", deep, [(55,0,16.2,10,1.2),(61,0,14.5,10.5,1.85),(68,0,13.2,7.9,1.4)])
    hull(trim, "Windscreen edge", chrome, [(55,0,17.1,11.2,0.8),(58,0,16.7,10.8,0.6)])
    for side in (-1, 1):
        label = ("Port" if side < 0 else "Starboard") + "   /   "
        x = side * 41
        hull(pods, label + "Nacelle", deep, [(-55,x,0,20,16),(-19,x,2,23,17),(48,side*31,4,12,9)], 1.2)
        hull(pods, label + "Shoulder", ice,
             [(-50,x,7,20,12),(-28,x,9,23,14),(20,side*39,8,18,11),(67,side*31,5,6,5)], 1.35)
        hull(trim, label + "Racing stripe", red,
             [(-50,x,14,6.5,5.55),(-28,x,18,7,5.62),(20,side*39,15,6,4.55),(67,side*31,7,3.2,3.45)], 0.45)
        for j in range(3):
            y, z = -24 + j*6.5, 24.16 - j*0.55
            hull(pods, label + "Intake", deep, [(y,x,z,10.2,0.75),(y+3,x,z-0.54,9.4,0.73)], 0.36)
        hull(pods, label + "Skirt", steel,
             [(-46,side*62,-4,9,4),(-15,side*61,-3,14,5),(41,side*39,3,14,3)], 0.78)
        hull(wing, label + "Wing shoe", ice,
             [(-46,side*64,1,7,5),(-15,side*65,3,10,6),(38,side*42,5,11,4)], 0.78)
        hull(wing, label + "Outer rail", red,
             [(-44,side*69,3,2,6),(-16,side*73,3,3,5),(34,side*50,4,2,4)])
        hull(trim, label + "Ion strip", cyan,
             [(-41,side*71,-0.5,1.2,0.76),(-15,side*75,-0.6,1.4,0.72),(34,side*52,2,0.7,0.55)], 0.27)
        hull(wing, label + "Front blade", dark_red,
             [(35,side*29,5,8,3.5),(64,side*21,4,8,3.5),(80,side*11,3,5,2.5)])
        hull(wing, label + "Winglet", ice,
             [(38,side*31,6.6,7,3.6),(67,side*22,6,8,3),(83,side*11,4.6,3.5,2)])
        hull(trim, label + "Canard leading edge", deep,
             [(38,side*40,6,1.6,3),(56,side*35,5.3,1.8,2.8),(76,side*19,5,2,1.6)], 0.42)
        hull(trim, label + "Belt line", red,
             [(39,side*38.1,8,1.75,2.5),(58,side*32.6,8.2,1.95,1.6),(76,side*17,6.5,1.45,1.75)], 0.26)
        hull(wing, label + "Front splitter", deep,
             [(32,side*39,-2,8,4),(62,side*28,-1,8,4),(86,side*12,2,5,1.8)], 0.5)
        hull(wing, label + "Lamp housing", steel,
             [(48,side*37,4,3,3),(65,side*28,4.4,3.5,3),(79,side*16,4.3,2,2)], 0.4)
        hull(trim, label + "Headlamp", cyan,
             [(47,side*40,4.6,1.8,1.4),(68,side*29.5,4.8,2.1,1.8),(79,side*17.4,4.4,1.6,1.5)], 0.27)
        hull(trim, label + "Navigation light", core,
             [(63,side*29,6.2,1.3,1.2),(77,side*18,5.1,1.4,0.85)], 0.15)

        def nozzle(mat, name, bands, closed=False):
            return loft(engines, label + name, mat, [
                [(x+radius*cos(i*tau/48), y, -1+0.83*radius*sin(i*tau/48)) for i in range(48)]
                for radius, y in bands], smooth=True, closed=closed)

        nozzle(steel, "Turbine duct", [(17,-44),(19.6,-51),(18.5,-58),(16.5,-62),(13.9,-62)], True)
        nozzle(chrome, "Machined lip", [(19.2,-56),(19.35,-57.4),(16.65,-62.12),(15.8,-62.5),(14.8,-62.2)])
        nozzle(deep, "Ceramic liner", [(15,-62.4),(14,-63),(11.25,-62.6),(1,-62.4)])
        nozzle(cyan, "Plasma halo", [(13,-62.93),(12,-63.2),(9.3,-63.1),(8.8,-62.93)])
        nozzle(core, "Arc", [(11.1,-63.4),(10,-63.48)])
        nozzle(cyan, "Drive", [(8.3,-63.05),(6.2,-63.12),(3.5,-63.3)], True)
        nozzle(core, "Core", [(5.6,-63.3),(5.5,-63.57)], True)
        for i in range(12):
            a = tau*(i+0.5)/12
            panel(engines, label + "Lip segment", deep, [
                (x+d*cos(a+u), y, -1+0.83*d*sin(a+u))
                for d, y, u in ((17.4,-61.62,-0.025),(17.4,-61.62,0.025),(14.65,-62.92,0.03),(14.65,-62.92,-0.03))
            ], (0,0.46,0), 0.025)
        anchor = bpy.data.objects.new("Exhaust.L" if side < 0 else "Exhaust.R", None)
        anchor.location = Vector((x,-63.35,-1)) * SCALE
        anchor.empty_display_type = "CIRCLE"
        anchor.empty_display_size = 0.12
        anchor.rotation_euler.x = pi / 2
        mounts.objects.link(anchor)

        fin = 65 * side
        panel(wing, label + "Tail fin", red, [(fin,-48,4),(side*69,-52,36),(side*69,-35,36),(fin,34,4)],
              (-4*side,0,0), 0.54)
        panel(trim, label + "Wing flash", ice, [(side*65.77,-35,9),(side*68.58,-45,32.2),
              (side*68.58,-37,32.2),(side*65.77,13,9)], (side*0.24,0,0))
        def badge_face(y, z):
            return (side*(65.75 + (z-9)/8 + 0.35), y, z)

        panel(trim, label + "Flash underline", deep, [
            badge_face(y,z) for y,z in [(-32,10.6),(-27,14.1),(-0.2,14.1),(7.6,10.6)]
        ], (side*0.16,0,0), 0.04)
        for j in range(3):
            y = -33.3 + 6.4*j
            panel(trim, label + "Starwake roundel", red, [
                badge_face(y+u,z) for u,z in [(0,16.1),(-5.8,24.4),(-1.7,24.4),(4.3,16.1)]
            ], (side*0.21,0,0), 0.05)
        hull(wing, label + "Fin crown", ice,
             [(-52,side*67,36,2.32,1.4),(-45,side*67,36.2,2.84,1.4),(-34,side*67,36,2.2,1.3)], 0.4)
        hull(trim, label + "Amber beacon", sun, [(-52.25,side*67,36,1.75,0.65),(-51.97,side*67,36,2.1,0.73)], 0.1)
        for j in range(3):
            y = 21 + 3.5*j
            panel(trim, label + "Flow mark", deep,
                  [(side*34,y,19.14-j*0.7),(side*45,y+0.6,19.14-j*0.7),
                   (side*45,y+2.3,18.79-j*0.7),(side*34,y+1.7,18.79-j*0.7)])
        hull(wing, label + "Wing strut", steel,
             [(-55,side*29,11,2.4,8.7),(-44,side*29,12,2.35,8.7)], 0.4)
        for section, mat, z, height, depth in [
            ("Airfoil",deep,14,6,10), ("Spoiler",ice,19.8,2.6,10), ("Brake",stop,16.25,2.4,1.6)
        ]:
            y = -59 if mat == stop else -58
            panel(wing, label + section, mat, [(side*8,y,z),(side*64,y+7,z+4),
                  (side*64,y+7+depth,z+5),(side*8,y+depth,z+1)], (0,0,height), 0.45)
        for j in (0, 1):
            hull(wing, label + "Support web", steel, [
                (-55,side*(21+j*3),11,0.7,6), (-45,side*(19+j*4),12,0.7,5)
            ], 0.26)
        panel(trim, label + "Spoiler barcode", red,
              [(side*38,-54.4,24.8),(side*53,-52.5,25.9),(side*53,-42.5,26.9),(side*38,-44.4,25.8)])
        hull(trim, label + "Tail filament", core,
             [(-59.3,side*15,17.8,1.2,0.49),(-58.8,side*15,17.8,1.4,0.56)], 0.12)

    return [body, cockpit, pods, engines, wing, trim, mounts]


def view(camera, yaw, angle, distance=RADIUS):
    a, b = radians(yaw), radians(angle)
    pos = Vector((sin(a)*cos(b), -cos(a)*cos(b), sin(b)))
    camera.location = CENTRE + pos * (distance*SCALE)
    camera.rotation_euler = (CENTRE - camera.location).to_track_quat("-Z", "Y").to_euler()


def studio():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.name = "Starwake   /   SW–07"
    scene.world = bpy.data.worlds.new("Blue hour")
    world = scene.world.node_tree.nodes.get("Background")
    world.inputs[0].default_value = linear("7b97de")
    world.inputs[1].default_value = 0.45
    scene.render.engine = "CYCLES"
    scene.cycles.samples = 40
    scene.cycles.use_denoising = False
    scene.cycles.max_bounces = 3
    scene.cycles.glossy_bounces = 2
    scene.cycles.diffuse_bounces = 1
    scene.cycles.sample_clamp_indirect = 2
    scene.view_settings.view_transform = "Standard"
    scene.view_settings.exposure = -1.55
    scene.render.resolution_x = 1536
    scene.render.resolution_y = 1024
    scene.render.resolution_percentage = 100
    scene.render.fps = 30
    scene.render.film_transparent = True
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGBA"
    scene.render.image_settings.color_depth = "8"
    scene.render.filepath = "//Turntable/"
    scene.render.use_persistent_data = True
    scene.render.use_file_extension = True
    scene.unit_settings.system = "METRIC"
    machine()
    rig = group("08   Neon studio")

    def light(name, xyz, w, h, color, energy, target=(0, 0, 0)):
        lam = bpy.data.lights.new(name, "AREA")
        lam.shape = "RECTANGLE"
        lam.size = w
        lam.size_y = h
        lam.color = linear(color)[:3]
        lam.energy = energy
        ob = bpy.data.objects.new(name, lam)
        rig.objects.link(ob)
        ob.location = xyz
        ob.rotation_euler = (Vector(target) - ob.location).to_track_quat("-Z", "Y").to_euler()

    light("Softbox", (-3.4,-3,6.8), 5.8, 2.6, "f8faff", 655)
    light("Red sunset", (6,2,2.5), 4.8, 2.3, "ff7557", 810)
    light("Overhead strip", (1.8,2.1,6), 1.25, 6, "bacfff", 370)
    light("Cool rim", (-5,3.2,1.4), 2.4, 5.5, "48beff", 870)
    light("Cloud", (-1,5.8,3.9), 7, 1.75, "e8fcff", 880)
    light("Tail light", (0,-6,1), 6, 1.6, "f4d0f0", 235)
    light("Track bounce", (1,-1,-3.1), 6, 4, "3862fb", 140)
    lens = bpy.data.cameras.new("Turntable")
    lens.sensor_fit = "HORIZONTAL"
    lens.sensor_width = 36
    lens.lens = RADIUS * lens.sensor_width / 192
    cam = bpy.data.objects.new("Turntable", lens)
    rig.objects.link(cam)
    scene.camera = cam
    scene.frame_start = 1
    scene.frame_end = 180
    for n in range(181):
        view(cam, 2*n, 27)
        cam.keyframe_insert(data_path="location", frame=1+n)
        cam.keyframe_insert(data_path="rotation_euler", frame=1+n)
    for frame, title in [(1, "Chase"), (19,"Drift"), (46,"Profile"), (91,"Nose"), (136,"Reverse profile")]:
        scene.timeline_markers.new(title, frame=frame)
    scene.frame_set(19)
    for area in bpy.context.screen.areas:
        if area.type == "VIEW_3D":
            space = area.spaces.active
            space.region_3d.view_perspective = "CAMERA"
            space.overlay.show_overlays = False
            space.shading.type = "SOLID"
            space.shading.color_type = "MATERIAL"
    return scene


def hardware(scene, device):
    if device == "CPU":
        scene.cycles.device = "CPU"
        return
    prefs = bpy.context.preferences.addons["cycles"].preferences
    prefs.compute_device_type = device
    prefs.refresh_devices()
    if not any(d.type == device for d in prefs.devices):
        raise ValueError("No render device of type " + device)
    for d in prefs.devices:
        d.use = d.type == device
    scene.cycles.device = "GPU"


def inspect(scene, out):
    cam = scene.camera.copy()
    cam.animation_data_clear()
    scene.collection.objects.link(cam)
    scene.camera = cam
    scene.render.resolution_x = 864
    scene.render.resolution_y = 720
    scene.cycles.samples = 68
    for yaw, pitch in [(0,27), (36,24), (79,14), (134,16), (180,19), (-21,71)]:
        view(cam, yaw, pitch)
        scene.render.filepath = str(out / f"View_{yaw}.png")
        bpy.ops.render.render(write_still=True)


def grid_path(t, title, sway=0):
    u = t*t*(3-2*t)
    lift = 1-u
    high = (19 if title else 35)*u + 158*lift
    pitch = (0.34 if title else 0.238)*u + 1.32*lift
    target = ((61 if title else 119)*u + 102*lift)/412
    co, si = cos(pitch), sin(pitch)
    behind = high*(co-target*si)/(si+target*co)
    shift = -65*lift - 50*sin(tau*t) + 68*sway
    lean = -0.64*lift - 0.24*sin(tau*t) + 0.034*sway
    return high, behind, pitch, shift, lean


def grid(cam, t, title, sway=0):
    high, behind, pitch, shift, _ = grid_path(t, title, sway)
    base = 68/412
    body = base*(0.68 + (0.1*t*t*(3-2*t) if title else 0))
    clearance = base*(30 if title else 35)
    origin = Vector((-shift*base, -behind, high-clearance))/body
    cam.location = CENTRE + origin*SCALE
    cam.rotation_euler = (pi/2 - pitch, 0, 0)
    return (behind*cos(pitch)+(high-clearance)*sin(pitch))/body


def finish_angles(ms):
    if ms < 800:
        t = ms / 800
        p = 0.32*t / (1.32-t)
        return 134-38*p*p, 14-6*p
    if ms < 1550:
        t = (ms-800) / 750
        u = t*(2-t)
        return 96-72*u, 8+21*u
    t = min(1, (ms-1550)/900)
    u = t*t*(3-2*t)
    return 24+12*u, 29-8*u


def livery(parts, palette):
    hull, stripe, glass, plume, width, sweep, height = palette
    for name, color in [("Porcelain",hull), ("Signal",stripe), ("Merlot",stripe), ("Cerulean",glass),
                        ("Cyan",plume), ("Cherry",plume)]:
        m = next(m for m in bpy.data.materials if m.name.startswith(name))
        m.diffuse_color = linear(color)
        shader = m.node_tree.nodes.get("Principled BSDF")
        shader.inputs["Base Color"].default_value = linear(color)
        shader.inputs["Emission Color"].default_value = linear(color)
    for ob in parts:
        if ob.type != "MESH":
            continue
        if any(tag in ob.name for tag in ("Tail fin", "Wing flash", "Flash underline", "Starwake roundel",
                                          "Fin crown", "Amber beacon")):
            ob.scale.z = height
            ob.location.y = SCALE * sweep
        if "Shoulder" in ob.name or "Canard" in ob.name:
            ob.scale.y = 1 + sweep/120
        if "Spoiler" in ob.name or "Airfoil" in ob.name or "Brake" in ob.name:
            ob.location.z = (height-1)*0.5
        ob.scale.x = width
    return width


def sprites(scene, out):
    directory = out / "poses"
    directory.mkdir(exist_ok=True)
    cam = scene.camera.copy()
    cam.data = cam.data.copy()
    cam.animation_data_clear()
    scene.collection.objects.link(cam)
    scene.camera = cam
    span = 240
    scene.render.resolution_x = span * 3
    scene.render.resolution_y = span * 3
    scene.cycles.samples = 24
    scene.cycles.use_animated_seed = False
    data = {}
    for light in list(scene.objects):
        if light.type != "LIGHT":
            continue
        light.data.energy *= 0.5
        mirror = light.copy()
        mirror.location.x *= -1
        mirror.rotation_euler.z *= -1
        scene.collection.objects.link(mirror)
    sockets = [scene.objects["Exhaust." + side].location.copy() for side in ("L","R")]

    def render(key, distance=RADIUS, nozzles=sockets):
        lens = cam.data
        lens.lens = distance * lens.sensor_width / span
        lens.shift_x = lens.shift_y = 0
        bpy.context.view_layer.update()
        cx, cy, _ = world_to_camera_view(scene, cam, CENTRE)
        lens.shift_x, lens.shift_y = cx-0.5, cy-0.5

        def project(v):
            u, v, _ = world_to_camera_view(scene, cam, v)
            return (round((u-0.5)*span, 3), round((0.5-v)*span, 3))

        if max(map(abs, project(CENTRE))) > 0.01:
            raise ValueError("Lens shift failed")
        left, right = [project(p) for p in nozzles]
        axis = project(CENTRE + Vector((0, -24*SCALE, 0)))
        data[key] = [*left, *right, round(axis[0]/24, 4), round(axis[1]/24, 4)]
        scene.render.filepath = str(directory / f"{key}.png")
        bpy.ops.render.render(write_still=True)

    for angle in range(0, 181, 2):
        if angle > 36 and angle % 6 != 0:
            continue
        view(cam, angle, 25.5)
        render("Drive" + str(angle))
    for title, prefix in [(False, "Start"), (True, "Dive")]:
        for i in range(101):
            render(prefix + str(i), grid(cam, i/100, title))
    for angle in range(1, 33):
        render("Idle" + str(angle), grid(cam, 1, True, angle/32))
    for i in range(124):
        yaw, pitch = finish_angles(i*20)
        view(cam, yaw, pitch)
        render("Pass" + str(i))

    start = radians(25.5)
    eye = CENTRE + Vector((0, -cos(start), sin(start))) * (RADIUS * SCALE)
    nose = Vector((0, 26, 43))*SCALE
    width = 545.6
    for i in range(37):
        t = i / 36
        u = t*t*(3-2*t)
        name = "Bonnet" if i == 36 else f"Board{i}"
        cam.location = eye.lerp(nose, u)
        cam.rotation_euler = (pi/2 - (start*(1-u) + math.atan2(40, 250)*u), 0, 0)
        cam.data.lens = cam.data.sensor_width * (RADIUS*0.68*(1-u)/width + 250*u/466)
        cam.data.shift_x = 0
        cam.data.shift_y = (317-220.5)*(1-u)/width
        bpy.context.view_layer.update()
        points = []
        for socket in sockets:
            x, y, z = world_to_camera_view(scene, cam, socket)
            if z <= 0 or abs(x-0.5) > 0.5 or y < 0:
                points = []
                break
            points.extend((round((x-0.5)*width, 3), round((0.5-y)*width, 3)))
        data[name] = points
        scene.render.filepath = str(directory / f"{name}.png")
        bpy.ops.render.render(write_still=True)

    for name, paint in LIVERIES:
        hull_width = livery(scene.objects, paint)
        for angle in range(0, 37, 6):
            view(cam, angle, 23)
            render(name + str(angle))
        for tilt in (43, 62, 78):
            view(cam, 0, tilt)
            render(name + "Over" + str(tilt))
        nozzles = [Vector((p.x*hull_width, p.y, p.z)) for p in sockets]
        for pitch, distance in [(2, 1100), (7, 400), (14, 400)]:
            yaws = (0, 8, 16, 24, 32, 40) if pitch == 14 else (0, 4, 8, 12, 16, 20, 24, 32, 40)
            for angle in yaws:
                view(cam, angle, pitch, distance)
                render(f"{name}Low{pitch}x{angle}", distance, nozzles)
    (out / "mounts.json").write_text(json.dumps(data, indent=2) + "\n")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("directory", type=Path)
    parser.add_argument("--device", default="CPU", choices=("CPU","OPTIX","CUDA","METAL","HIP"))
    parser.add_argument("--sprites", action="store_true")
    parser.add_argument("--proof", action="store_true")
    parser.add_argument("--turntable", action="store_true")
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1:])
    out = args.directory.resolve()
    out.mkdir(exist_ok=True, parents=True)
    if not bpy.app.background:
        raise RuntimeError("Use Blender in background mode")
    if bpy.data.filepath:
        scene = bpy.context.scene
    else:
        scene = studio()
        bpy.context.preferences.filepaths.save_version = 0
        bpy.ops.wm.save_as_mainfile(filepath=str(out / "Starwake-SW07.blend"), compress=True)
    hardware(scene, args.device)
    if args.turntable:
        scene.render.resolution_x = 768
        scene.render.resolution_y = 512
        scene.render.filepath = str(out / "frames") + "/"
        scene.cycles.samples = 32
        bpy.ops.render.render(animation=True)
    if args.proof:
        inspect(scene, out)
    if args.sprites:
        sprites(scene, out)


if __name__ == "__main__":
    main()
