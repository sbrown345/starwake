ribbon = material("Bore    /    vitrified lane", "222933", 0.485, 0.285, 0.32, 1.0)
micro(ribbon, 5, 0.218, 0.346, 0.102, 0.0017, ratio=(1, 0.5, 1))


def mapped(m, albedo, signal, power):
    t = m.node_tree
    note = node(t, "ShaderNodeTexCoord", -1182, 548, "Track UV")
    for i, name, socket in [(0, albedo, "Base Color"), (1, signal, "Emission Color")]:
        tex = node(
            t, "ShaderNodeTexImage", -795 + i * 312, 507 + i * 83, "Ceramic" if not i else "Embedded lighting"
        )
        tex.image = D.images.load(str(SRC / (name + ".png")))
        tex.image.pack()
        con(t, note.outputs["UV"], tex.inputs["Vector"])
        con(t, tex.outputs[0], shade(m).inputs[socket])
    shade(m).inputs["Emission Strength"].default_value = power
    m.cycles.emission_sampling = "NONE"


mapped(ribbon, "Ribbon-Carbon", "Ribbon-Signal", 6.65)
shade(ribbon).inputs["Coat Roughness"].default_value = 0.156


def roadPoint(a, y):
    q = curveAmount(y)
    return (TUBE_R * (a + (sin(a) - a) * q), y, TUBE_R * (1 - cos(a)) * q + ramp(y))


def install():
    edge = 18 / TUBE_R
    ids = {}
    points = []
    coordinates = []
    faces = []
    count = 224
    skyCount = 416
    angles = [-edge + 2 * edge * i / count for i in range(count)] + [
        edge + (tau - 2 * edge) * i / skyCount for i in range(skyCount)
    ]

    def vertex(i, y):
        k = (i % len(angles), y)
        if k not in ids:
            a = angles[k[0]]
            if a > pi:
                a -= tau
            ids[k] = len(points)
            points.append(roadPoint(a, y))
            coordinates.append((abs(a) / pi, (y - MOUTH) / 16))
        return ids[k]

    def segment(y1, y2, whole):
        end = len(angles) if whole else count
        lower = [vertex(i, y1) for i in range(end + 1)]
        upper = [vertex(i, y2) for i in range(end + 1)]
        faces.extend((lower[i], lower[i + 1], upper[i + 1], upper[i]) for i in range(end))

    for k in range(42):
        segment(-56 + k * 8, -56 + (k + 1) * 8, False)
    for k in range(64):
        segment(ENTRY + k * 0.5, ENTRY + (k + 1) * 0.5, False)
    for k in range(int((THROAT - MOUTH) / 8)):
        segment(MOUTH + k * 8, MOUTH + (k + 1) * 8, True)
    for k in range(70):
        segment(THROAT + k * 0.5, THROAT + (k + 1) * 0.5, False)
    o = skin(bore, "Orbit    /    continuous banking surface", points, faces, ribbon, True)
    uv = o.data.uv_layers.new(name="Arc length")
    uv.uv.foreach_set("vector", [q for f in faces for v in f for q in coordinates[v]])
    surface = o.modifiers.new("Backing    /    outside", "SOLIDIFY")
    surface.thickness = 0.138
    surface.offset = -1
    surface.use_rim = False
    o["Span"] = f"−56 m to {END_RAMP} m"
    o["Shape"] = "One welded surface, radius 17 m. Internal lighting is behind the glaze."
    o["Vertical exit"] = "Slope 0.156. Gravity 9.81 m/s²."
    return o


liner = install()


def lips():
    steelwork = Kit(riser)
    for s in (-1, 1):
        for y1, y2 in ((ENTRY, MOUTH), (THROAT, END_RAMP)):
            p = []
            joints = []
            fill = []
            for i in range(int(y2 - y1) * 2 + 1):
                y = y1 + 0.5 * i
                x, y, z = roadPoint(s * 18 / TUBE_R, y)
                p.append((x, y, z - 0.051))
                joints.append((x, y, z - 0.38))
                fill.append((x, y, z - 0.224))
            curve(riser, "Outer trim", p, 0.055, teal)
            curve(riser, "Keel", joints, 0.294, exframe)
            curve(riser, "Inlay", fill, 0.086, amberline)
        for j in range(12):
            y = THROAT + 2.9 * j
            x, y, z = roadPoint(s * 18 / TUBE_R, y)
            steelwork.box(exblue, (x, y, z - 1.24), (0.61, 1.63, 1.39), (rampPitch(y), 0, 0))
    steelwork.bake("Anchor")


lips()
