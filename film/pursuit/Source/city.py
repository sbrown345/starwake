city = group("07   Eos    /    city", env)
middle = group("Arcology belt", city)
outer = group("Distant districts", city)
near = group("Viaduct row", city)
bridges = group("Transit", city)
citySigns = group("Civic type", city)
arch = group("Circuit beacons", city)
blocks = random.Random(1371507)


def mathnode(t, x, y, k, a, b=None, name=""):
    n = node(t, "ShaderNodeMath", x, y, name)
    n.operation = k
    for i, v in enumerate([a, b]):
        if v is None:
            continue
        if isinstance(v, (float, int)):
            n.inputs[i].default_value = v
        else:
            con(t, v, n.inputs[i])
    return n.outputs[0]


def rgbmix(t, x, y, a, b, f, k="MIX", label=""):
    n = node(t, "ShaderNodeMixRGB", x, y, label)
    n.blend_type = k
    for i, v in enumerate([f, a, b]):
        if isinstance(v, (float, int)):
            n.inputs[i].default_value = v
        elif isinstance(v, (str, list, tuple)):
            n.inputs[i].default_value = color(v)
        else:
            con(t, v, n.inputs[i])
    return n.outputs[0]


def atmosphere(m, density=0.00254):
    t = m.node_tree
    out = next(i for i in t.nodes if i.type == "OUTPUT_MATERIAL")
    out.location = (1510, 0)
    path = node(t, "ShaderNodeLightPath", 320, -240)
    geo = node(t, "ShaderNodeNewGeometry", 260, -790)
    dot = node(t, "ShaderNodeVectorMath", 481, -710)
    dot.operation = "DOT_PRODUCT"
    con(t, geo.outputs["Incoming"], dot.inputs[0])
    dot.inputs[1].default_value = (-0.174, -0.977, -0.12)
    sunward = mathnode(t, 676, -701, "MAXIMUM", dot.outputs["Value"], 0.0)
    sunward = mathnode(t, 877, -704, "POWER", sunward, 7.0, "Backlight")
    distance = mathnode(t, 549, -205, "MULTIPLY", path.outputs["Ray Length"], -density, "Air density")
    fall = mathnode(t, 753, -206, "EXPONENT", distance)
    scatter = rgbmix(
        t, 1054, -588, (0.192, 0.239, 0.399, 1.0), (2.68, 1.183, 0.672, 1.0), sunward, label="Distance tint"
    )
    air = node(t, "ShaderNodeEmission", 1065, -192, "Airlight")
    con(t, scatter, air.inputs[0])
    mix = node(t, "ShaderNodeMixShader", 1298, 32, "Haze")
    con(t, fall, mix.inputs[0])
    con(t, air.outputs[0], mix.inputs[1])
    con(t, shade(m).outputs[0], mix.inputs[2])
    con(t, mix.outputs[0], out.inputs[0])
    m.cycles.emission_sampling = "NONE"
    return m


def facade(title, base, tint, led, period=1.0):
    m = material(title, base, 0.685, 0.253, 0.57, 0.19)
    t = m.node_tree
    tc = node(t, "ShaderNodeTexCoord", -2280, 0)
    xyz = node(t, "ShaderNodeSeparateXYZ", -2080, 30)
    con(t, tc.outputs["Object"], xyz.inputs[0])
    u = mathnode(t, -1921, 295, "ADD", xyz.outputs["X"], xyz.outputs["Y"])
    u = mathnode(t, -1740, 309, "MULTIPLY", u, 0.445 / period, "Pane")
    v = mathnode(t, -1740, -190, "MULTIPLY", xyz.outputs["Z"], 0.303 / period, "Storey")
    uf = mathnode(t, -1548, 472, "FRACT", u)
    vf = mathnode(t, -1548, -222, "FRACT", v)
    col = mathnode(t, -1347, 512, "GREATER_THAN", uf, 0.082)
    row = mathnode(t, -1347, -203, "GREATER_THAN", vf, 0.254)
    mask = mathnode(t, -1134, 282, "MULTIPLY", col, row, "Mullions")
    ux = mathnode(t, -1528, 266, "FLOOR", u)
    vy = mathnode(t, -1528, 18, "FLOOR", v)
    levels = node(t, "ShaderNodeCombineXYZ", -1318, 96)
    con(t, ux, levels.inputs[0])
    con(t, vy, levels.inputs[1])
    levels.inputs[2].default_value = blocks.uniform(0.1, 12)
    noise = node(t, "ShaderNodeTexWhiteNoise", -1116, -5, "Tenants")
    con(t, levels.outputs[0], noise.inputs[0])
    lighted = mathnode(t, -914, -30, "GREATER_THAN", noise.outputs[0], 0.846)
    brightness = mathnode(t, -706, -34, "MULTIPLY", lighted, mask)
    blinds = mathnode(t, -885, -327, "GREATER_THAN", vf, 0.681)
    lights = mathnode(t, -510, -38, "MULTIPLY", brightness, blinds, "Interior lights")
    surface = rgbmix(t, -926, 456, base, tint, noise.outputs["Value"])
    window = rgbmix(t, -637, 388, "172032", surface, mask)
    con(t, window, shade(m).inputs["Base Color"])
    rough = mathnode(t, -604, 667, "MULTIPLY", noise.outputs["Value"], 0.22)
    end = mathnode(t, -353, 683, "ADD", rough, 0.128)
    con(t, end, shade(m).inputs["Roughness"])
    strip = mathnode(t, -268, -41, "MULTIPLY", lights, 2.24)
    con(t, strip, shade(m).inputs["Emission Strength"])
    shade(m).inputs["Emission Color"].default_value = color(led)
    return atmosphere(m)


facades = [
    facade("Eos    /    curtain wall", "28436b", "0f1723", "ffd0a3"),
    facade("Eos    /    obsidian glass", "2e3152", "13152c", "aceaff", 1.12),
    facade("Eos    /    jade glass", "295066", "0d2338", "fff2b4", 0.83),
    facade("Eos    /    bronze", "68495e", "1a2332", "ffad77", 1.12),
]
cladding = atmosphere(material("Eos    /    steel", "384360", 0.62, 0.39, 0.2))
ceramic = atmosphere(material("Eos    /    stone", "98a1b5", 0.38, 0.43, 0.15))
graph = atmosphere(material("Eos    /    graphite", "10192a", 0.55, 0.41, 0.14))
foil = atmosphere(material("Eos    /    tinted titanium", "444c66", 0.78, 0.29, 0.37))
concrete = atmosphere(material("Eos    /    cast concrete", "34394b", 0.24, 0.62, 0.08))
district = [
    atmosphere(luminous("Eos    /    lights", hex, 3.95))
    for hex in ("70e5ff", "ff9038", "ffa4ab", "fff4dd", "3f86ff")
]
warning = atmosphere(luminous("Eos    /    aircraft lights", "ff2312", 12.4))
safety = atmosphere(luminous("Eos    /    arc", "aadeff", 5.1))


def skyscraper(n):
    col = D.collections.new("Eos    /    tower %02d" % n)
    k = Kit(col)
    r = random.Random(7327 + n)
    steelwork = r.choice([cladding, graph, graph, ceramic, foil])
    panels = r.choice(facades)
    linings = r.choice(district)
    width = r.uniform(17, 33)
    length = r.uniform(24, 39)
    height = 347
    x = width / 2
    y = length / 2
    k.box(panels, (0, 0, -height * 0.5), (width, length, height))
    step = 3.3 * r.randint(2, 7)
    for s in (-1, 1):
        for side in (-1, 1):
            k.box(steelwork, (s * x, side * y, -174), (0.84, 0.82, 348))
            k.box(graph, (s * x, side * y, 0.36), (1.23, 1.46, 1.01))
            k.box(warning, (s * x, side * y, 1.21), (0.26, 0.27, 0.68))
    for j in range(1, r.randint(9, 16)):
        z = -step * j
        if z < -320:
            break
        k.box(steelwork, (0, 0, z), (width + 0.63, length + 0.58, 0.84))
        k.box(graph, (0, 0, z - 1.14), (width + 0.25, length + 0.2, 1.58))
        if j % 4 == 0:
            k.box(linings, (0, 0, z - 0.47), (width + 0.56, length + 0.55, 0.095))
    for s in (-1, 1):
        for sign in (-1, 1):
            w, d = (x, y) if sign > 0 else (y, x)

            def panel(ma, u, z, W, D, H, p=0):
                loc = (s * (w + p), u, z)
                extent = (D, W, H)
                if sign < 0:
                    loc = (u, s * (w + p), z)
                    extent = (W, D, H)
                k.box(ma, loc, extent)

            if n % 4 != 3:
                count = r.choice([3, 5, 8, 12])
                for i in range(1, count):
                    a = -d + 2 * d * i / count
                    panel(steelwork, a, -166, 0.39, 0.67, 329, 0.22)
                    if i == 1 or n % 5 == 1 and i % 3 == 2:
                        panel(linings, a, -19, 0.17, 0.19, 30, 0.66)
            else:
                for i in range(37):
                    panel(foil, 0, -2.11 - i * 3.33, 2 * d, 0.46, 0.35, 0.1)
            if n % 3 == 1:
                panel(graph, 0.63 * d, -148, 0.4 * d, 2.57, 306)
                panel(steelwork, 0.63 * d, -139, 0.29 * d, 3.13, 283)
                panel(linings, 0.75 * d, -41, 0.18, 3.25, 77)
            elif n % 3 == 2:
                panel(cladding, -d * 0.45, -30, 0.5 * d, 0.79, 53, 0.4)
                for i in range(12):
                    panel(graph, -d * 0.45, -6 - i * 0.76, 0.46 * d, 0.19, 0.41, 0.876)
            for j in range(2):
                panel(linings, 0, -1.25 - j * 0.5, 2 * d - 0.5, 0.4, 0.22, 0.27)
    k.box(graph, (0, 0, 0.16), (width + 0.42, length + 0.43, 0.5))
    for i in range(4):
        x1 = r.uniform(-x * 0.48, x * 0.48)
        y1 = r.uniform(-y * 0.72, y * 0.72)
        w = r.uniform(4, x * 0.86)
        d = r.uniform(2, y * 0.5)
        h = r.uniform(2, 6.6)
        k.box(steelwork, (x1, y1, h * 0.5), (w, d, h))
        k.box(graph, (x1, y1, h + 0.4), (w + 0.48, d + 0.48, 0.76))
        k.box(linings, (x1, y1, h - 0.43), (w + 0.12, d + 0.14, 0.195))
    for i in range(2 + n % 5):
        x1 = r.uniform(-x * 0.82, x * 0.82)
        y1 = r.uniform(-y * 0.82, y * 0.82)
        h = r.uniform(3, 25)
        k.box(foil, (x1, y1, h * 0.5), (0.285, 0.285, h))
        k.box(graph, (x1, y1, h * 0.25), (0.44, 0.44, h * 0.5))
        k.box(warning, (x1, y1, h + 0.14), (0.33, 0.33, 0.64))
    if n % 5 == 0:
        k.box(panels, (0, 0, 8.4), (width * 0.72, length * 0.61, 15.73))
        for i in range(6):
            k.box(steelwork, (0, 0, 8 + i * 1.48), (width * 0.74, length * 0.63, 0.27))
        k.box(linings, (0, 0, 16.3), (width * 0.76, length * 0.64, 0.27))
    k.bake("Tower %02d" % n)
    return col


towers = [skyscraper(i) for i in range(17)]


def tower(col, x, y, top, scale=1, style=0, rot=0):
    if y > THROAT and abs(x) < 26 + 17 * scale and top > -36:
        x = (1 if x > 0 else -1) * (31 + 17 * scale + abs(x) * 0.31)
    n = style % len(towers)
    return dupe(
        col,
        towers[n],
        "Eos    /    block %02d" % n,
        (x, y, top),
        (0, 0, rot),
        (scale, scale, max(0.89, scale)),
    )


for side in (-1, 1):
    for n in range(29):
        y = -95 + n * 45 + blocks.uniform(-4, 4)
        top = blocks.uniform(-29, 73)
        if 56 < y < 280:
            top = blocks.uniform(21, 92)
        if THROAT + 20 < y < THROAT + 128:
            top = blocks.uniform(-33, 1.6)
        if THROAT - 58 < y < THROAT + 26:
            top = blocks.uniform(8, 37)
        if 292 < y < 407:
            top = blocks.uniform(24, 82)
        scale = blocks.uniform(0.62, 0.96)
        x = side * blocks.uniform(35, 45)
        tower(near, x, y, top, scale, blocks.randrange(17))
    for i in range(3):
        for j in range(23):
            x = side * (80 + i * 44 + blocks.uniform(-5.6, 7))
            y = -188 + j * 53 + blocks.uniform(-6, 6)
            if THROAT - 2 < y < THROAT + 137:
                top = blocks.uniform(-12, 29)
            else:
                top = blocks.uniform(-30, 104 + 14 * i)
            tower(
                middle,
                x,
                y,
                top,
                blocks.uniform(0.83, 1.13),
                blocks.randrange(17),
                blocks.uniform(-0.24, 0.24),
            )
for i in range(408):
    x = blocks.choice((-1, 1)) * blocks.uniform(206, 866)
    y = blocks.uniform(-352, 1374)
    z = blocks.uniform(-20, 210)
    if 600 < y < 859 and abs(x) < 510:
        z = z * 0.48
    tower(outer, x, y, z, blocks.uniform(0.67, 1.72), blocks.randrange(17), blocks.uniform(-0.47, 0.47))
for i in range(142):
    x = blocks.uniform(-249, 249)
    y = blocks.choice([blocks.uniform(910, 1460), blocks.uniform(-731, -184)])
    tower(
        outer,
        x,
        y,
        blocks.uniform(-20, 115),
        blocks.uniform(0.89, 1.27),
        blocks.randrange(17),
        blocks.uniform(-0.45, 0.45),
    )
for i in range(41):
    x = blocks.uniform(-124, 124)
    y = blocks.uniform(335, 960)
    tower(outer, x, y, blocks.uniform(-124, -42), blocks.uniform(0.79, 1.44), blocks.randrange(17))
box(outer, "Shrouded lower decks", (0, 310, -221), (2800, 2800, 12), graph)


def strut(k, m, a, b, w, h):
    axis = V(b) - V(a)
    k.box(m, (V(a) + V(b)) * 0.5, (w, h, axis.length), axis.to_track_quat("Z", "Y").to_matrix())


def siding():
    k = Kit(bridges)
    for side in (-1, 1):
        for i in range(6):
            y = 55 + i * 42
            k.box(concrete, (side * 12.43, y, -108), (3.3, 5.27, 208))
            k.box(foil, (side * 12.43, y, -8), (4.4, 5.62, 9.76))
            strut(k, cladding, (side * 17.06, y, -2.76), (side * 12.34, y, -12.96), 1.87, 2.28)
            k.box(warning, (side * 15.96, y, -4.51), (0.42, 5.13, 0.23))
        for y, z in [(109, 43), (210, 36)]:
            base = side * 20.28
            dest = side * 24.74
            strut(k, cladding, (base, y, -26), (dest, y, z), 2.31, 4.2)
            strut(k, foil, (base + side * 0.9, y, -26), (dest + side * 0.9, y, z), 2.2, 3.61)
            strut(k, ceramic, (base - side * 1.25, y, -26), (dest - side * 1.25, y, z), 0.41, 3.91)
            strut(k, safety, (base - side * 1.51, y, -26), (dest - side * 1.51, y, z), 0.24, 1.87)
            strut(k, district[1], (base, y - 2.17, -26), (dest, y - 2.17, z), 0.46, 0.32)
            k.box(graph, (dest, y, z + 1.24), (4.5, 5.3, 3.3))
            k.box(district[1], (dest, y, z + 0.21), (4.58, 5.49, 0.65))
            k.box(warning, (dest, y, z + 3.8), (0.62, 0.73, 2.15))
            for d in (-1, 1):
                for j in range(6):
                    a = (side * 17.82, y + d * (16 + 6.21 * j), 0.59)
                    b = (dest - side * 0.54, y + d * 1.3, z - 1.34 - (5 - j) * 1.04)
                    strut(k, foil, a, b, 0.235, 0.267)
                    strut(
                        k,
                        safety if j == 0 else district[0],
                        V(a) - V((side * 0.12, 0, 0)),
                        V(b) - V((side * 0.12, 0, 0)),
                        0.06,
                        0.095,
                    )
                    k.box(exframe, a, (1.024, 1.25, 1.93))
            for j in range(9):
                k.box(cladding, (dest, y, z - 1 - j * 0.693), (4.62, 5.08, 0.21))
        for i, y in enumerate((54, 79, 129, 174, 218, 253, 274, THROAT + 17)):
            m = teal if (side == 1) == (i % 2 == 0) else amberline
            sidepos = 20.53 + (0.32 if i % 3 == 2 else 0)
            k.box(graph, (sidepos * side, y, 4.63), (1.01, 0.85, 13.71))
            k.box(foil, (sidepos * side, y, 10.24), (0.82, 4.47, 12.5))
            k.box(exblack, (sidepos * side, y - 0.08, 10.36), (0.98, 4.22, 11.97))
            for line in (-1, 1):
                k.box(m, (sidepos * side, y + 2.14 * line, 10.36), (1.13, 0.093, 12))
            pos = ((sidepos - 0.52) * side, y, 13.58)
            flights(citySigns, "Triple flash", pos, 2.93, m, (0, -side, 0), bevel=0.017, depth=0.012)
            label(
                citySigns,
                "Ordinal",
                ("07" if i % 3 != 0 else "01"),
                (pos[0], pos[1], 10.89),
                2.05,
                letterlight,
                (0, -side, 0),
                spacing=1.02,
                slant=0.19,
            )
            for j in range(3):
                for a in (-1, 1):
                    k.box(m, (pos[0], y + a * 0.41, 6.18 + j * 1.09), (0.08, 1.15, 0.27), (a * 0.72, 0, 0))
        for k1 in range(8):
            y = 53 + k1 * 32
            for j in range(2):
                k.box(exblue, (side * 16.99, y + j * 1.5, 0.64), (0.63, 0.64, 1.28))
                k.box(whitepaint, (side * 16.99, y + j * 1.5, 1.26), (0.78, 0.78, 0.12))
                k.box(teal, (side * 16.97, y + j * 1.5, 1.37), (0.66, 0.66, 0.16))
    for y, z, d in [
        (-102, 7, 9),
        (37, 36, 5.2),
        (130, 48, 6),
        (191, 56, 12),
        (268, 42, 7),
        (END_RAMP + 110, -28, 11),
        (END_RAMP + 219, -44, 8),
        (END_RAMP + 298, 136, 13),
    ]:
        k.box(graph, (0, y, z), (249, d, 1.72))
        k.box(foil, (0, y, z - 1.13), (254, d * 0.77, 0.72))
        k.box(cladding, (0, y, z + 0.8), (252, d * 0.92, 1.7))
        k.box(district[1], (0, y, z + 0.17), (251, d + 0.21, 0.26))
        for j in range(-14, 15):
            k.box(district[0], (8 * j, y, z + 1.33), (5.92, d + 0.18, 0.32))
        if z > 28:
            for side in (-1, 1):
                k.box(foil, (side * 22, y, z - 2), (4, 5, 9))
                k.box(warning, (side * 22, y, z + 3), (3.9, 4.61, 0.63))
    k.bake("Suspension")


siding()


def skylineRoads():
    low = Kit(bridges)
    for n in range(6):
        turn = (n % 2) * 2 - 1
        y = END_RAMP + 43 + n * 28
        x0 = -110 * turn
        w = 6.5 + n % 2

        def pt(t):
            return V((x0 + t * turn * 280, y + 64 * sin(t * 3.8 + n * 0.72), -29 - n * 9 - 16 * cos(pi * t)))

        for i in range(48):
            a = pt(i / 48)
            b = pt((i + 1) / 48)
            side = (b - a).cross(V((0, 0, 1))).normalized() * w
            up = V((0, 0, 1.4))
            low.part(concrete).add(
                [
                    a - side - up,
                    a + side - up,
                    b + side - up,
                    b - side - up,
                    a - side,
                    a + side,
                    b + side,
                    b - side,
                ],
                cube_faces,
            )
            for w1 in (-1.0, 1.0):
                strut(low, district[(n + 1) % 5], a + side * w1, b + side * w1, 0.44, 0.42)
            if i % 7 == 0:
                low.box(foil, (a.x, a.y, a.z - 96), (4.4, 5.7, 192))
        for j in range(6):
            a = pt(j / 6)
            low.box(district[1], a, (2.1, 1.23, 0.6))
    for y in [END_RAMP + 37, END_RAMP + 115, END_RAMP + 187]:
        for side in [-1, 1]:
            x = side * blocks.uniform(32.0, 47.0)
            for dx in (-1, 1):
                low.box(foil, (x + dx * 2, y, -105), (1.53, 2.11, 213))
            low.box(graph, (x, y, -7), (7.7, 7.81, 2.1))
            low.box(safety, (x, y, -5.93), (7.89, 7.95, 0.32))
            low.box(warning, (x, y, 3.44), (3.82, 3.71, 0.27))
    low.bake("Stack    /    viaduct")


skylineRoads()
