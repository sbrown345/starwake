with D.libraries.load(str(SRC / "SW07.blend"), link=False) as (a, b):
    b.collections = [name for name in a.collections if name[:2] in ("01", "02", "03", "04", "05", "06", "07")]
hero = D.collections.new("SW–07    |    Vermilion")
for c in sorted(b.collections, key=lambda c: c.name):
    hero.children.link(c)


def findpaint(name):
    return next(m for m in D.materials if m.name.startswith(name))


pearl = findpaint("Porcelain")
vermilion = findpaint("Signal")
glass = findpaint("Cerulean")
carbon = findpaint("Abyss")
steel = findpaint("Graphite")
chrome = findpaint("Titanium")
ice = findpaint("Ice")
tail = findpaint("Cherry")
cyan = findpaint("Cyan")
amber = findpaint("Amber")
for m, base, metal, rough, coat, illum in [
    (pearl, "e9edf1", 0.36, 0.24, 0.7, 0),
    (glass, "074461", 0.82, 0.117, 0.75, 0.008),
    (vermilion, "fa2807", 0.32, 0.21, 0.58, 0.022),
    (chrome, "9ba9c3", 0.9, 0.25, 0.26, 0),
    (steel, "37404f", 0.7, 0.29, 0.17, 0),
    (carbon, "161b22", 0.37, 0.37, 0.12, 0),
]:
    p = shade(m)
    m.diffuse_color = color(base)
    for k, v in [
        ("Base Color", color(base)),
        ("Metallic", metal),
        ("Roughness", rough),
        ("Coat Weight", coat),
        ("Emission Strength", illum),
    ]:
        p.inputs[k].default_value = v
for item in [ice, tail, cyan, amber]:
    item.cycles.emission_sampling = "NONE"
micro(pearl, 230, 0.2, 0.28, 0.09, 0.0003)
micro(vermilion, 260, 0.18, 0.26, 0.06, 0.00026)
micro(steel, 74, 0.245, 0.385, 0.06, 0.00035, (1, 1, 11))
micro(chrome, 65, 0.19, 0.33, 0.08, 0.00028, (1, 23, 1))
micro(carbon, 130, 0.22, 0.5, 0.22, 0.0005, (1, 23, 1))
bronze = material("Drives    •    burnt titanium", "aa6441", 0.87, 0.28, 0.24)
black = material("Drives    •    seal", "080d14", 0.13, 0.42)
alu = material("Drives    •    light alloy", "aab6c0", 0.9, 0.22, 0.37)
micro(alu, 134, 0.16, 0.3, 0.15, 0.00023, (1, 4, 1))
rimdark = material("Drives    •    steel blue", "434b59", 0.79, 0.23, 0.12)
micro(rimdark, 178, 0.18, 0.33, 0.12, 0.0004)
brass = material("Drives    •    fittings", "c99158", 0.8, 0.21, 0.18)
hot = luminous("Drive    •    chamber temperature", "45e6ff", 1.0)
arc = luminous("Drive    •    induction coils", "01baff", 1.0)
inner = luminous("Drive    •    igniter", "8bfcff", 1.0)
for ma, p in [(hot, 12.0), (arc, 5.2), (inner, 24.0)]:
    level(
        ma,
        [
            (1, 0.03),
            (7, 0.04),
            (9, 0.72),
            (12, 0.12),
            (18, 0.25),
            (28, 1.05),
            (40, 1.6),
            (50, 3.45),
            (57, 2.0),
            (63, p * 0.78),
            (69, p * 2.6),
            (74, p * 0.45),
            (91, p * 0.51),
            (108, p * 0.76),
            (131, p * 1.52),
            (143, p),
            (216, p * 0.84),
            (300, p * 0.67),
            (378, p * 0.72),
            (446, p * 1.26),
            (465, p * 1.11),
            (526, p * 0.68),
            (582, p * 0.55),
            (620, p * 0.7),
            (638, p * 1.25),
            (665, p * 0.78),
            (706, p * 0.58),
            (END, p * 0.41),
        ],
    )
level(
    tail,
    [
        (1, 0.14),
        (9, 0.3),
        (13, 5.0),
        (37, 3.5),
        (138, 9),
        (146, 5),
        (451, 5),
        (595, 4.31),
        (611, 8),
        (629, 6.2),
        (668, 5.7),
        (END, 6.22),
    ],
)
level(
    cyan,
    [
        (1, 0.06),
        (26, 0.1),
        (38, 3),
        (64, 5),
        (100, 3.4),
        (488, 3.2),
        (611, 3.2),
        (622, 6),
        (635, 3.6),
        (END, 2.8),
    ],
)
pods = group("08   Drive internals", hero)
trim = group("09   Flight details", hero)
for ob in list(hero.all_objects):
    if " / " not in ob.name:
        continue
    tag = ob.name.split(" / ")[-1].strip()
    if tag in ["Plasma halo", "Core", "Arc", "Drive", "Lip segment"] or "Lip segment" in tag:
        D.objects.remove(ob, do_unlink=True)


def motor(s):
    x = s * 1.312
    z = -0.032
    tag = "R   /   " if s > 0 else "L   /   "
    center = (x, -2.017, z)

    def ring(label, r, w, y, d, mat, b=0.002, n=128):
        return rim(
            pods, tag + label, (x, center[1] + y, z), r, w, d, mat, N=n, ratio=0.83, bevel=b, smooth=False
        )

    ring("Chamber", 0.461, 0.46, -0.015, 0.02, black, 0.002)
    ring("Torque collar", 0.495, 0.019, -0.003, 0.02, alu, 0.002)
    ring("Inlet gasket", 0.478, 0.038, -0.018, 0.032, black)
    ring("Armature", 0.444, 0.036, -0.029, 0.062, rimdark)
    ring("Outer filament", 0.463, 0.008, -0.041, 0.009, arc, 0.0015)
    ring("Heat shield", 0.415, 0.017, -0.066, 0.066, bronze, 0.003)
    ring("Chamber flare", 0.396, 0.104, -0.031, 0.008, hot)
    ring("Spin cage", 0.394, 0.017, -0.101, 0.076, steel, 0.003)
    ring("Machining", 0.4, 0.004, -0.121, 0.006, alu, 0.0006)
    ring("Rim light", 0.373, 0.012, -0.133, 0.009, arc, 0.001)
    ring("Winding", 0.36, 0.018, -0.072, 0.023, brass)
    ring("Inner induction", 0.346, 0.067, -0.12, 0.012, hot)
    ring("Inboard shoulder", 0.315, 0.046, -0.148, 0.04, black, 0.002)
    ring("Limiter", 0.313, 0.009, -0.172, 0.012, alu, 0.001)
    ring("Primary annulus", 0.293, 0.022, -0.173, 0.018, arc, 0.002)
    ring("Inner gasket", 0.268, 0.017, -0.177, 0.025, rimdark)
    ring("Reheat cavity", 0.265, 0.249, -0.046, 0.021, inner)
    root = null(pods, tag + "Rotor   /   axis", (x, -2.105, z), size=0.06)
    root.scale = (1, 1, 0.83)
    rotor = null(pods, tag + "Rotor   /   spin", parent=root, size=0.07)
    key(
        rotor,
        "rotation_euler",
        [
            (k, (0, s * ang, 0))
            for k, ang in [
                (1, 0),
                (15, 0.16),
                (29, 1.45),
                (46, 6.78),
                (70, 21.45),
                (145, 88.5),
                (433, 407),
                (END, 797),
            ]
        ],
    )
    blades = Batch()
    edges = Batch()
    stator = Batch()
    fins = Batch()
    shoes = Batch()
    dots = Batch()

    def polar(r, a, y, ratio=0.83):
        return (r * cos(a), y, r * sin(a) * ratio)

    for j in range(31):
        a = tau * j / 31
        p = lambda r, b, y: polar(r, a + s * b, y, 1)
        for k in range(16):
            u = k / 16
            v = (k + 1) / 16

            def edge(w, r, d):
                return p(0.081 + 0.182 * w, 0.34 * w**1.7 + r * (0.18 - 0.05 * w), d - 0.019 * w - 0.019 * r)

            blades.plane(edge(u, 0, 0), edge(v, 0, 0), edge(v, 1, 0), edge(u, 1, 0))
            edges.plane(
                edge(u, 0, -0.0002), edge(v, 0, -0.0002), edge(v, 0.14, -0.0002), edge(u, 0.14, -0.0002)
            )
    vane = blades.bake(pods, tag + "Compressor vanes", rimdark, parent=rotor)
    edgeMesh = edges.bake(pods, tag + "Blade edges", alu, parent=rotor)
    for ob in (vane, edgeMesh):
        bm = bmesh.new()
        bm.from_mesh(ob.data)
        bmesh.ops.remove_doubles(bm, verts=list(bm.verts), dist=0.000003)
        for face in bm.faces:
            face.smooth = True
        bm.to_mesh(ob.data)
        bm.free()
    axial(
        pods,
        tag + "Axle nose",
        center,
        [(0.001, -0.239), (0.025, -0.236), (0.053, -0.219), (0.083, -0.181), (0.109, -0.121), (0.11, -0.068)],
        alu,
        ratio=0.83,
        closed=False,
    )
    ring("Hub race", 0.111, 0.025, -0.13, 0.025, rimdark)
    ring("Hub filament", 0.103, 0.006, -0.145, 0.013, arc, 0.0015)
    ring("Starter", 0.065, 0.062, -0.22, 0.011, hot)
    ring("Core", 0.036, 0.035, -0.242, 0.01, inner)
    for j in range(48):
        a = tau * j / 48
        b = tau / 48
        if j % 2 == 0:
            for k, r in enumerate((0.319, 0.397)):
                y = -0.15 + k * 0.055
                r1, r2 = r, r + 0.036
                fins.add(
                    [
                        polar(t, ang, off)
                        for off in (y, y - 0.026)
                        for t, ang in [(r1, a), (r2, a + 0.04), (r2, a + 0.04 + b * 1.58), (r1, a + b * 1.48)]
                    ],
                    cube_faces,
                )
        w = 0.021
        stator.add(
            [
                polar(t, ang, off)
                for off in (-0.06, -0.081)
                for t, ang in [(0.44, a - w), (0.479, a - w), (0.479, a + w), (0.44, a + w)]
            ],
            cube_faces,
        )
        dots.box(polar(0.454, a, -0.084), (0.011, 0.009, 0.011))
        if j % 4 == 0:
            shoes.add(
                [
                    polar(t, ang, off)
                    for off in (-0.045, -0.089)
                    for t, ang in [(0.401, a - 0.058), (0.5, a - 0.036), (0.5, a + 0.038), (0.401, a + 0.052)]
                ],
                cube_faces,
            )
    for geo, mat, label, b in [
        (fins, alu, "Heat exchange petals", 0.0025),
        (stator, rimdark, "Stator", 0.001),
        (dots, brass, "Retaining pins", 0.002),
        (shoes, steel, "Locking lugs", 0.003),
    ]:
        a = geo.bake(pods, tag + label, mat, b)
        a.location = center
    for k in range(12):
        a = tau * k / 12
        for r, radial, y, w, m in [
            (0.46, 0.024, -0.094, 0.012, chrome),
            (0.46, 0.012, -0.101, 0.006, black),
            (0.342, 0.009, -0.183, 0.009, bronze),
        ]:
            p = V(center) + V(polar(r, a, y))
            rim(pods, tag + "Fastener", p, radial, radial * 0.93, w, m, N=6, smooth=False, bevel=0.001)
    for j in range(24):
        a = tau * j / 24
        led = luminous(tag + "Capacitor %02d" % j, "2adfff", 0.1)
        t = 6 + round(1.64 * j)
        level(
            led,
            [
                (1, 0.02),
                (t, 0.025),
                (t + 2, 6.5),
                (t + 5, 1.7),
                (53, 2.5),
                (67, 11),
                (78, 3.9),
                (426, 4),
                (472, 1.7),
            ],
        )
        axial(
            pods,
            tag + "Telltale %02d" % j,
            center,
            [(0.422, -0.178), (0.438, -0.178), (0.438, -0.166), (0.422, -0.166)],
            led,
            16,
            0.83,
            True,
            False,
            span=(a + 0.042, a + 0.212),
            bevel=0.0012,
        )


for side in (-1, 1):
    motor(side)


for ma in [arc, hot, inner] + [m for m in D.materials if "Capacitor" in m.name]:
    shade(ma).inputs["Base Color"].default_value = color("102432")
    shade(ma).inputs["Metallic"].default_value = 0.4
for ma in [tail, amber, cyan]:
    shade(ma).inputs["Base Color"].default_value = color("151019")
painted = material("Type    •    cold enamel", "ebf3fa", 0.17, 0.28)
ink = material("Type    •    ink", "080e16", 0.24, 0.36, 0.18)
orange = material("Type    •    warning", "ff9221", 0.25, 0.32, 0.15)
typeMetal = material("Type    •    titanium etch", "a6b8c8", 0.61, 0.35)
sill = material("Aero    •    brake matrix", "370311", 0.6, 0.29)
for s in (-1, 1):
    tag = "R    /    " if s > 0 else "L    /    "
    x = s * 1.312
    z = -0.032
    socket = (x, -2.266, z)
    spindle = Batch()
    wire = Batch()
    screws = Batch()
    hashes = Batch()
    ferrules = Batch()

    def ann(name, r, w, d, m, y, n=128):
        return rim(
            pods,
            tag + name,
            (x, -2.017 + y, z),
            r,
            w,
            d,
            m,
            N=n,
            ratio=0.83,
            smooth=False,
            bevel=min(0.0007, w * 0.17),
        )

    for r, w, d, m, y in [
        (0.066, 0.014, 0.008, black, -0.226),
        (0.064, 0.003, 0.01, brass, -0.226),
        (0.05, 0.008, 0.009, alu, -0.233),
        (0.037, 0.028, 0.008, steel, -0.248),
        (0.033, 0.024, 0.006, black, -0.255),
        (0.022, 0.005, 0.003, arc, -0.26),
        (0.016, 0.0155, 0.003, chrome, -0.26),
        (0.116, 0.004, 0.011, steel, -0.143),
        (0.137, 0.015, 0.007, black, -0.12),
        (0.151, 0.01, 0.009, alu, -0.118),
        (0.295, 0.002, 0.007, bronze, -0.178),
        (0.32, 0.004, 0.016, black, -0.179),
        (0.345, 0.007, 0.007, bronze, -0.178),
        (0.371, 0.003, 0.013, alu, -0.178),
        (0.413, 0.004, 0.009, brass, -0.17),
        (0.483, 0.003, 0.006, brass, -0.036),
    ]:
        ann("Spindle", r, w, d, m, y)
    ann("Key", 0.008, 0.0078, 0.003, black, -0.264, 6)
    for i in range(60):
        a = i * tau / 60

        def on(r, d, t=a):
            return (x + r * cos(t), -2.017 + d, z + 0.83 * r * sin(t))

        ang = (0, -a, 0)
        if i % 5 == 0:
            rim(
                pods,
                tag + "Stud",
                on(0.116, -0.152),
                0.009,
                0.0055,
                0.009,
                brass,
                N=6,
                smooth=False,
                bevel=0.0007,
            )
            screws.box(on(0.116, -0.157), (0.0052, 0.0025, 0.0052), ang)
            rim(
                pods,
                tag + "Torx",
                on(0.311, -0.18),
                0.009,
                0.0085,
                0.01,
                alu,
                N=12,
                smooth=False,
                bevel=0.0006,
            )
            screws.box(on(0.311, -0.187), (0.008, 0.0023, 0.008), ang)
        if i % 3 == 0:
            ferrules.box(on(0.386, -0.128), (0.009, 0.024, 0.0055), ang)
        if i % 2 == 0:
            spindle.box(on(0.061, -0.236), (0.009, 0.009, 0.003), ang)
        for sub in range(3):
            b = a + sub * tau / 180
            hashes.box(
                on(0.302, -0.18, b),
                (0.007 if i % 5 == 0 and sub == 0 else 0.0035, 0.0013, 0.0018),
                (0, -b, 0),
            )
        wire.box(on(0.141, -0.119), (0.015, 0.012, 0.004), ang)
    for b, m, n in [
        (spindle, steel, "Scalloped nut"),
        (hashes, painted, "Timing marks"),
        (wire, chrome, "Wire guard"),
        (screws, black, "Sockets"),
        (ferrules, alu, "Rim tooling"),
    ]:
        b.bake(pods, tag + n, m, 0.0003)
    for k in range(10):
        ann("Turned rings", 0.08 + k * 0.00185, 0.0005, 0.001, steel, -0.187 + k * 0.0038)
    for a in (0, pi):

        def engraving(height, angle):
            return (x + height * sin(angle), -2.201, z + 0.83 * height * cos(angle))

        th = (0 if a == 0 else 1) * pi
        for i, l in enumerate("SW07    //    MK.IV    " if th == 0 else "ION     //    82 000    "):
            an = th + (i - 11) * 0.034
            if l != " ":
                label(
                    pods,
                    tag + "Etch",
                    l,
                    engraving(0.33, an),
                    0.0145,
                    painted,
                    (cos(an), 0, -0.83 * sin(an)),
                    (sin(an), 0, 0.83 * cos(an)),
                )
    for i in range(6):
        a = tau * (i + 0.5) / 6
        axial(
            pods,
            tag + "Outer gasket",
            (x, -1.982, z),
            [(0.554, 0.051), (0.57, 0.073), (0.59, 0.111), (0.586, 0.11), (0.565, 0.072)],
            rimdark,
            32,
            0.83,
            span=(a - 0.47, a + 0.47),
        )
    bolt = Batch()
    matrix = Batch()
    bars = Batch()
    for i in range(74):
        u = (i + 0.5) / 74
        matrix.box(
            (s * (8.1 + 55.78 * u) * 0.032, (-59.014 + 6.98 * u) * 0.032, (17.47 + 4 * u) * 0.032),
            (0.004, 0.002, 0.068),
            (0, -s * 0.071, s * 0.125),
        )
    matrix.bake(trim, tag + "Segmented brake screen", sill)
    for dx, dy, m in [(0.19, 0.49, ink), (0.25, 0.49, typeMetal)]:
        pts = []
        for u in (0, 0.5, 1):
            pt = (s * (8 + 56 * u), -59 + 7 * u + dy, 22.4 + 4 * u + 0.1 * dy + dx * 0.04)
            pts.append(V(pt) * 0.032)
        curve(trim, tag + "Spoiler seal", pts, 0.004 if m == ink else 0.0018, m)
    right = (1, 0.125 * s, 0.071 * s)
    up = (0, 1, 0.1)

    def foil(u, v, off=0.165):
        a = (u - 8) / 56
        return V((s * u, -59 + 7 * a + v, 22.4 + 4 * a + 0.1 * v + off)) * 0.032

    wordmark(trim, tag + "Wing branding", "STARWAKE", foil(24, 5.15), 0.79, ink, right, up)
    wordmark(trim, tag + "Wing ID", "07", foil(45.4, 5, 0.44), 0.27, painted, right, up)
    for u in (14, 34.5, 56, 61):
        for v in (1.58, 8.7):
            p = foil(u, v)
            bolt.box(p, (0.021, 0.021, 0.003), (rad(5.7), rad(-s * 4.1), s * 0.127))
    bolt.bake(trim, tag + "Flush wing bolts", steel, 0.001)

    def top(xx, yy, offset=0.13):
        return V(((41 - 2 * (yy + 28) / 48 + xx) * s, yy, 23 - 4 * (yy + 28) / 48 + offset)) * 0.032

    wordmark(
        trim,
        tag + "Top racing number",
        "07",
        top(0.0, 7, 0.66),
        0.273,
        painted,
        (1, 0, 0),
        (-0.042 * s, 1, -0.085),
    )
    for yy in (-5, 16):
        for edge in (-1, 1):
            curve(trim, tag + "Nacelle seam", [top(t * edge, yy) for t in (6, 12.35)], 0.0032, ink)
    for edge in (-1, 1):
        curve(trim, tag + "Pinstripe", [top(8.25 * edge, t) for t in (-8, 18)], 0.0058, ink)
    label(
        trim,
        tag + "Serial number",
        "SEVEN    /    SW–07",
        top(10, 4),
        0.035,
        ink,
        (0.042 * s, -1, 0.083),
        (1, 0, 0),
        spacing=1.08,
    )
    for k in range(6):
        bars.box(top(-10, -4 + 1.9 * k), (0.085, 0.036, 0.006), (rad(-4.7), 0, 0))
    bars.bake(trim, tag + "Gill vents", carbon, 0.002)
    for k in range(14):
        y = -42.6 + k * 1.94
        out = 71.18 + (y + 44) / 28 * 5
        box(
            trim,
            tag + "Rail clip",
            (s * out * 0.032, y * 0.032, 0.117),
            (0.009, 0.021, 0.14),
            ink,
            0.002,
            (0, 0, -s * 0.183),
        )
    R = (0, s, 0)
    U = (0.125 * s, 0, 1)

    def fin(y, z, offset=0.12):
        return V((s * (65.25 + (z - 9) / 8 + offset), y, z)) * 0.032

    label(
        trim,
        tag + "Fin stamp",
        "SW     /     07",
        fin(-13, 12.25, 1.29),
        0.068,
        painted,
        R,
        U,
        spacing=1.12,
        slant=0.18,
    )
    for zf in (12, 24, 32):
        p = fin(-47 - (zf - 4) / 8, zf, 0.25)
        box(trim, tag + "Rudder lock", p, (0.021, 0.043, 0.041), chrome, 0.006, (0, s * 0.124, 0))
    curve(
        trim,
        tag + "End plate gasket",
        [fin(-47.1 - (zf - 4) / 8, zf, 0.255) for zf in (6, 34)],
        0.005,
        carbon,
    )
    for zf in (8.8, 15, 21, 28):
        y = 34 - (zf - 4) * 69 / 32 - 3.0
        curve(trim, tag + "Airfoil joint", [fin(y - 3, zf, 0.315), fin(y, zf + 0.1, 0.315)], 0.005, carbon)
    for i in range(6):
        y = -37.1 + i * 4.74
        out = 71 + (y + 44) / 28 * 5
        box(
            trim,
            tag + "Pylon shoe",
            (s * (out + 0.24) * 0.032, y * 0.032, -0.08),
            (0.018, 0.051, 0.029),
            chrome,
            0.006,
            (0, 0, -s * 0.184),
        )
    for j in range(8):
        y = 48 + 1.54 * j
        off = 40.3 - (y - 47) * 0.514
        box(
            trim,
            tag + "Running lights",
            (s * off * 0.032, y * 0.032, 0.17),
            (0.065, 0.027, 0.072),
            ice,
            0.006,
            (0, 0, s * 0.46),
        )
    for k in range(4):
        p = (s * (0.476 - k * 0.057), -1.934, 0.093)
        box(trim, tag + "Sensor", (p[0], p[1], p[2]), (0.026, 0.037, 0.018), chrome, 0.004)
label(
    trim,
    "Rear bulkhead   /   ID",
    "S W   –   0 7",
    (0, -1.947, -0.024),
    0.085,
    typeMetal,
    spacing=1.2,
    slant=0.19,
)
for f in (1, -1):
    for k in range(26):
        x = f * (0.071 + k * 0.011)
        box(trim, "Brake grille", (x, -1.968, 0.189), (0.0034, 0.003, 0.131), sill, 0.0006)
