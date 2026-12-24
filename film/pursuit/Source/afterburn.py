def driveLight(original):
    m = original.copy()
    m.name = "SW–07    /    " + original.name.split("•")[-1].strip()
    t = m.node_tree
    if t.animation_data:
        t.animation_data.action = t.animation_data.action.copy()
    em = next(n for n in t.nodes if n.type == "EMISSION")
    port = em.inputs["Strength"]
    flow = port.links[0].from_socket
    amp = node(t, "ShaderNodeMath", 34, 64, "Reheat")
    amp.operation = "MULTIPLY"
    con(t, flow, amp.inputs[0])
    con(t, amp.outputs[0], port)
    key(
        amp.inputs[1],
        "default_value",
        [
            (f, 1 + (a - 1) * (0.42 if original == plume2 else 1))
            for f, a in [
                (1, 1),
                (157, 1),
                (178, 0.23),
                (180, 0.33),
                (185, 5.87),
                (190, 3.85),
                (202, 4.67),
                (214, 3.05),
                (231, 1.72),
                (251, 1),
                (END, 1),
            ]
        ],
    )
    return m


def reheat():
    lamps = {m: driveLight(m) for m in [plume, plume2, plume3]}
    for o in thrust.objects:
        if o.type != "MESH" or o.active_material not in lamps:
            continue
        core = o.active_material == plume3
        diamonds = o.active_material == plume2
        slot = o.material_slots[0]
        lamp = lamps[slot.material]
        slot.link = "OBJECT"
        slot.material = lamp
        o.animation_data.action = o.animation_data.action.copy()

        def delta(width, length):
            load = max(0, length - 1)
            if core:
                length += load * 0.824
            if diamonds:
                width *= 1 - min(0.224, load * 0.19)
                length -= load * 0.21
            return (width, length, width)

        key(
            o,
            "delta_scale",
            [
                (f, delta(width, length))
                for f, width, length in [
                    (1, 1, 1),
                    (155, 1, 1),
                    (177, 0.81, 0.31),
                    (180, 0.81, 0.35),
                    (185, 1.16, 2.75),
                    (190, 1.10, 2.53),
                    (201, 1.08, 2.29),
                    (210, 1.13, 3.85),
                    (220, 1.08, 2.43),
                    (237, 0.99, 1.24),
                    (255, 1, 1),
                    (END, 1, 1),
                ]
            ],
        )
    for side in (-1, 1):
        hot = point(thrust, "SW–07    /    pressure glow", (side * 1.312, -3.75, -0.121), 0, 0.68, "1cbeff")
        key(
            hot.data,
            "energy",
            [(1, 0), (180, 0), (185, 385), (193, 251), (206, 261), (222, 128), (245, 0), (END, 0)],
        )


def lines():
    grid = group("04   Cloudway    /    induction lights", runway)
    for tile, rgb, x, w, length, offset, energy in [
        ("lit core", "86faff", 4.13, 0.114, 4.81, 0.0, 6.2),
        ("return", "168eff", 4.32, 0.039, 5.87, -0.23, 4.55),
        ("witness", "ff8416", 4.13, 0.117, 0.92, 3.67, 6.6),
        ("edge", "ff7338", 9.85, 0.23, 4.85, 1.39, 3.7),
    ]:
        strip = D.materials.new("Cloudway    /    " + tile)
        strip.diffuse_color = color(rgb)
        strip.cycles.emission_sampling = "NONE"
        t = strip.node_tree
        t.nodes.clear()
        clear = node(t, "ShaderNodeBsdfTransparent", -144, 296)
        emission = node(t, "ShaderNodeEmission", -144, 116)
        emission.inputs[0].default_value = color(rgb)
        key(
            emission.inputs[1],
            "default_value",
            [
                (f, gain * energy)
                for f, gain in [
                    (1, 0),
                    (151, 0),
                    (168, 0.17),
                    (181, 0.23),
                    (188, 1),
                    (213, 1),
                    (238, 0.59),
                    (254, 0),
                    (END, 0),
                ]
            ],
        )
        add = node(t, "ShaderNodeAddShader", 111, 296)
        out = node(t, "ShaderNodeOutputMaterial", 311, 296)
        con(t, clear.outputs[0], add.inputs[0])
        con(t, emission.outputs[0], add.inputs[1])
        con(t, add.outputs[0], out.inputs[0])
        faces, points = [], []
        for side in (-1, 1):
            for row in range(16):
                mid = 74.25 + offset + row * 9.26
                i = len(points)
                faces.append((i, i + 1, i + 2, i + 3))
                for u, v in [(-1, -1), (1, -1), (1, 1), (-1, 1)]:
                    points.append((side * x + u * w / 2, mid + v * length / 2, 0.00049))
        panel = skin(grid, "Inlay    /    " + tile, points, faces, strip)
        panel.visible_shadow = False
        panel.visible_diffuse = False


reheat()
lines()


def spray():
    particles = group("05    Drift    /    mist", crew)
    stream = random.Random(7224)
    for heading, tint in [("Dawn", "ffd39e"), ("Arc", "a6e7ff")]:
        m = D.materials.new("Air    /    " + heading)
        m.cycles.emission_sampling = "NONE"
        m.diffuse_color = color(tint)
        t = m.node_tree
        t.nodes.clear()
        distance = node(t, "ShaderNodeCameraData", -890, 183)
        scatter = node(t, "ShaderNodeMapRange", -644, 183, "Falloff")
        scatter.interpolation_type = "SMOOTHERSTEP"
        for i, value in enumerate((7.0, 31, 1, 0)):
            scatter.inputs[i + 1].default_value = value
        con(t, distance.outputs["View Distance"], scatter.inputs[0])
        amplitude = node(t, "ShaderNodeMath", -415, 160, "Glint")
        amplitude.operation = "MULTIPLY"
        con(t, scatter.outputs[0], amplitude.inputs[0])
        key(
            amplitude.inputs[1],
            "default_value",
            [(1, 0), (175, 0), (196, 8.1), (218, 13.8), (243, 0), (END, 0)],
        )
        em = node(t, "ShaderNodeEmission", -145, 161)
        em.inputs[0].default_value = color(tint)
        con(t, amplitude.outputs[0], em.inputs[1])
        trans = node(t, "ShaderNodeBsdfTransparent", -145, 356)
        add = node(t, "ShaderNodeAddShader", 100, 320)
        out = node(t, "ShaderNodeOutputMaterial", 307, 318)
        con(t, trans.outputs[0], add.inputs[0])
        con(t, em.outputs[0], add.inputs[1])
        con(t, add.outputs[0], out.inputs[0])
        points, faces = [], []
        for j in range(325):
            sign = stream.choice((-1, 1))
            x = stream.uniform(2.76, 12.1) * sign
            y = stream.uniform(96, 226)
            z = stream.uniform(0.21, 11.7)
            radius = stream.uniform(0.009, 0.035)
            start = len(points)
            points.extend((x + cos(i * tau / 8) * radius, y, z + sin(i * tau / 8) * radius) for i in range(8))
            faces.append(tuple(range(start, start + 8)))
        setOfDrops = skin(particles, heading, points, faces, m)
        setOfDrops.visible_shadow = False
        setOfDrops.visible_diffuse = False
        setOfDrops.visible_glossy = False
        setOfDrops.display_type = "WIRE"


spray()
