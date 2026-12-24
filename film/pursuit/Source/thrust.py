def gradient(t, x, y, colors, name):
    ramp = node(t, "ShaderNodeValToRGB", x, y, name)
    r = ramp.color_ramp
    r.interpolation = "EASE"
    r.elements.remove(r.elements[1])
    for i, (position, c) in enumerate(colors):
        e = r.elements.new(position) if i else r.elements[0]
        e.position = position
        e.color = color(c)
    return ramp


thrust = group("10   Plasma stream", hero)


def flame(name, stops, power, contrast):
    m = D.materials.new(name)
    m.diffuse_color = color("3589f2")
    m.cycles.emission_sampling = "NONE"
    t = m.node_tree
    t.nodes.clear()
    coords = node(t, "ShaderNodeTexCoord", -1140, 20)
    axis = node(t, "ShaderNodeSeparateXYZ", -867, 400)
    stretch = node(t, "ShaderNodeVectorMath", -932, -75, "Longitudinal flow")
    stretch.operation = "MULTIPLY"
    stretch.inputs[1].default_value = (5.4, 1.7, 5.4)
    con(t, coords.outputs["Generated"], stretch.inputs[0])
    con(t, coords.outputs["Generated"], axis.inputs[0])
    fuzz = node(t, "ShaderNodeTexNoise", -702, -102, "Mixing layer")
    fuzz.noise_dimensions = "4D"
    fuzz.inputs["Scale"].default_value = 3.9
    fuzz.inputs["Roughness"].default_value = 0.55
    fuzz.inputs["Detail"].default_value = 3.0
    key(fuzz.inputs["W"], "default_value", [(1, 0.0), (END, 177.6)], True)
    con(t, stretch.outputs[0], fuzz.inputs[0])
    noise = node(t, "ShaderNodeMapRange", -483, 36, "Turbulence")
    for i, v in enumerate([0.27, 0.74, 1 - contrast, 1 + contrast]):
        noise.inputs[1 + i].default_value = v
    con(t, fuzz.outputs[0], noise.inputs[0])
    ramp = gradient(t, -668, 403, stops, "Exhaust temperature")
    con(t, axis.outputs["Y"], ramp.inputs[0])
    boost = node(t, "ShaderNodeMath", -229, 72, "Throttle")
    boost.operation = "MULTIPLY"
    geo = node(t, "ShaderNodeNewGeometry", -892, -620)
    facing = node(t, "ShaderNodeVectorMath", -620, -508)
    facing.operation = "DOT_PRODUCT"
    con(t, geo.outputs["Normal"], facing.inputs[0])
    con(t, geo.outputs["Incoming"], facing.inputs[1])
    edgeFade = node(t, "ShaderNodeMapRange", -388, -458, "Feather")
    edgeFade.inputs[1].default_value = 0.001
    edgeFade.inputs[2].default_value = 0.57
    con(t, facing.outputs[1], edgeFade.inputs[0])
    soft = node(t, "ShaderNodeMath", -147, -224, "Flow")
    soft.operation = "MULTIPLY"
    con(t, noise.outputs[0], soft.inputs[0])
    con(t, edgeFade.outputs[0], soft.inputs[1])
    con(t, soft.outputs[0], boost.inputs[0])
    key(
        boost.inputs[1],
        "default_value",
        [
            (f, p * power)
            for f, p in [
                (1, 0),
                (60, 0),
                (67, 1.7),
                (71, 2.8),
                (75, 0.13),
                (103, 0.18),
                (117, 1.8),
                (128, 1.44),
                (142, 0.89),
                (160, 0.77),
                (203, 0.45),
                (234, 0.74),
                (285, 1.03),
                (318, 0.72),
                (366, 0.88),
                (415, 0.92),
                (448, 1.39),
                (470, 0.94),
                (525, 0.62),
                (564, 0.45),
                (605, 0.77),
                (622, 0.57),
                (637, 1.44),
                (656, 0.87),
                (686, 0.66),
                (739, 0.62),
                (END, 0.42),
            ]
        ],
    )
    em = node(t, "ShaderNodeEmission", 27, 235, "Plasma")
    con(t, ramp.outputs[0], em.inputs[0])
    con(t, boost.outputs[0], em.inputs[1])
    transparent = node(t, "ShaderNodeBsdfTransparent", 40, 439)
    add = node(t, "ShaderNodeAddShader", 287, 311)
    con(t, transparent.outputs[0], add.inputs[0])
    con(t, em.outputs[0], add.inputs[1])
    out = node(t, "ShaderNodeOutputMaterial", 510, 311)
    con(t, add.outputs[0], out.inputs[0])
    return m


plume = flame(
    "Drive    •    wake",
    [(0, "000000"), (0.25, "0e0c3b"), (0.6, "30238f"), (0.82, "044eff"), (0.98, "1c9fff"), (1, "1f91fd")],
    0.49,
    0.97,
)
plume2 = flame(
    "Drive    •    shock diamonds",
    [
        (0, "000000"),
        (0.15, "0e187f"),
        (0.24, "134df2"),
        (0.32, "0f2895"),
        (0.45, "2172ff"),
        (0.5, "2059bf"),
        (0.61, "25acff"),
        (0.69, "136cff"),
        (0.8, "5cefff"),
        (0.88, "20dfff"),
        (0.95, "b7ffff"),
        (1, "68daff"),
    ],
    1.75,
    0.66,
)
plume3 = flame(
    "Drive    •    afterburner",
    [(0, "000000"), (0.34, "1764e9"), (0.64, "50d4ff"), (0.96, "ffffff"), (1, "ffffff")],
    5.3,
    0.45,
)
travel = [
    (1, 0),
    (60, 0),
    (65, 0.052),
    (71, 0.33),
    (76, 0.06),
    (88, 0.048),
    (102, 0.094),
    (111, 0.12),
    (119, 1.46),
    (141, 1.1),
    (177, 0.69),
    (187, 0.6),
    (199, 0.72),
    (209, 0.42),
    (235, 0.61),
    (260, 0.75),
    (285, 1.27),
    (310, 0.75),
    (368, 0.83),
    (405, 0.79),
    (446, 1.27),
    (465, 1.36),
    (486, 1.04),
    (521, 0.77),
    (578, 0.56),
    (606, 0.79),
    (621, 0.51),
    (637, 1.43),
    (669, 0.79),
    (710, 0.68),
    (758, 0.61),
    (END, 0.52),
]
for side in (-1, 1):
    ctr = (1.312 * side, -2.205, -0.032)
    for mat, profile in [
        (plume, [(0.021, -4.7), (0.25, -3.6), (0.412, -1.6), (0.375, -0.34), (0.32, -0.014)]),
        (
            plume2,
            [
                (0.014, -3.31),
                (0.14, -2.5),
                (0.076, -2.26),
                (0.23, -1.92),
                (0.126, -1.49),
                (0.241, -1.26),
                (0.153, -0.951),
                (0.25, -0.676),
                (0.217, -0.311),
                (0.31, -0.011),
            ],
        ),
        (plume3, [(0.001, -1.27), (0.081, -0.78), (0.18, -0.49), (0.235, -0.196), (0.253, -0.012)]),
    ]:
        o = axial(thrust, "Exhaust   /   " + mat.name, ctr, profile, mat, N=48, ratio=0.83, closed=False)
        o.visible_shadow = False
        o.visible_diffuse = False
        key(o, "scale", [(f, (1 if p else 0.001, max(0.001, p), 1 if p else 0.001)) for f, p in travel])
    spill = point(thrust, "Plume   /   bounce", (1.312 * side, -2.68, -0.126), 50, 0.42, "47c9ff")
    key(
        spill.data,
        "energy",
        [
            (f, e)
            for f, e in [
                (1, 0),
                (9, 0.4),
                (25, 1),
                (44, 4),
                (58, 7),
                (65, 124),
                (71, 224),
                (79, 12),
                (103, 32),
                (116, 213),
                (145, 109),
                (318, 90),
                (368, 103),
                (432, 205),
                (456, 232),
                (482, 126),
                (562, 66),
                (610, 82),
                (626, 115),
                (638, 192),
                (670, 126),
                (711, 74),
                (END, 47),
            ]
        ],
    )
downwash = light(thrust, "Flux   /   underbody", (0, 0, -0.537), (0, 0, -3), 120, 3.13, "2ec6ff", 3.2)
downwash.data.shape = "ELLIPSE"
downwash.data.size = 3.54
downwash.data.size_y = 2.28
key(
    downwash.data,
    "energy",
    [
        (1, 0),
        (36, 14),
        (64, 30),
        (83, 73),
        (119, 185),
        (154, 92),
        (278, 98),
        (426, 136),
        (470, 129),
        (499, 80),
        (603, 89),
        (616, 107),
        (622, 236),
        (631, 123),
        (665, 102),
        (END, 87),
    ],
)

downwash.visible_glossy = False
for side in (-1, 1):
    rib = light(
        thrust,
        "Flux   /   skids",
        (side * 1.169, -0.19, -0.531),
        (side * 1.242, 0.02, -2.1),
        34,
        0.178,
        "20caff",
        2.57,
    )
    rib.data.shape = "ELLIPSE"
    key(
        rib.data,
        "energy",
        [
            (1, 0),
            (50, 1.3),
            (73, 3.9),
            (109, 7.8),
            (118, 26.42),
            (164, 12.3),
            (278, 11),
            (326, 18.1),
            (442, 13.63),
            (495, 8.4),
            (601, 7.1),
            (621, 27.5),
            (637, 13.4),
            (669, 10.4),
            (END, 9.4),
        ],
    )
    box(thrust, "Hot rail", (side * 1.153, -0.407, -0.469), (0.174, 1.62, 0.037), cyan, 0.014, (0.016, 0, 0))
