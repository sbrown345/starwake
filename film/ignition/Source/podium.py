podium = group("05    Studio    |    podium")
space = group("Scenery   /   black glass", podium)
studioLights = group("Stage lighting", podium)
origin = null(podium, "Stage origin    /    pad", (2500, 0, 90))
winner = dupe(podium, hero, "Winner    /    SW–07", (0, 0, 0.97), scale=(0.96, 1.12, 1), parent=origin)
key(
    winner,
    "location",
    [
        (424, (0, 0, 0.951)),
        (443, (0, 0, 0.988)),
        (475, (0, 0, 0.928)),
        (510, (0, 0, 0.982)),
        (553, (0, 0, 0.943)),
        (594, (0, 0, 0.979)),
    ],
)
key(
    winner,
    "rotation_euler",
    [
        (425, (0.023, 0.018, 0.0)),
        (461, (0.012, -0.018, 0.025)),
        (490, (0, 0.02, 0.022)),
        (528, (0.012, 0, 0.005)),
        (590, (0.0, -0.012, -0.02)),
    ],
)
blackglass = material("Podium    /    polished floor", "141823", 0.72, 0.178, 0.69)
shade(blackglass).inputs["Coat Roughness"].default_value = 0.236
micro(blackglass, 2.7, 0.251, 0.373, 0.049, 0.0013, (1, 0.54, 1))
matte = material("Podium    /    stage black", "040610", 0.09, 0.68)
edging = material("Podium    /    bead-blasted rim", "394353", 0.67, 0.242, 0.28)
drop = material("Podium    /    midnight haze", "050916", 0.0, 0.91, 0, 0.39)


def cyc():
    t = drop.node_tree
    tc = node(t, "ShaderNodeTexCoord", -958, 90)
    pos = node(t, "ShaderNodeSeparateXYZ", -720, 94)
    con(t, tc.outputs["Generated"], pos.inputs[0])
    back = gradient(
        t,
        -479,
        107,
        [
            (0, "1a2d61"),
            (0.037, "173360"),
            (0.087, "132047"),
            (0.19, "030516"),
            (0.352, "040413"),
            (1.0, "00000a"),
        ],
        "Blue hour",
    )
    con(t, pos.outputs["Z"], back.inputs[0])
    con(t, back.outputs["Color"], shade(drop).inputs["Emission Color"])
    shade(drop).inputs["Emission Strength"].default_value = 0.73
    pts = []
    fs = []
    for zz in [-0.15, 34]:
        for i in range(96):
            pts.append((32 * cos(i * tau / 96), 32 * sin(i * tau / 96), zz))
    for i in range(96):
        j = (i + 1) % 96
        fs.append((i, i + 96, j + 96, j))
    skin(space, "Cyclorama", pts, fs, drop, True, parent=origin)


cyc()
box(space, "Infinity floor", (0, 0, -0.415), (68, 68, 0.83), blackglass, parent=origin)
box(space, "Fly roof", (0, 0, 33.5), (68, 68, 0.43), matte, parent=origin)
ringed = luminous("Podium    /    inner bevel", "68c6ff", 1.05)
practical = luminous("Podium    /    inner diverge", "ff6d2e", 2.1)


def padRing(r, w, m, d=0.0009):
    o = rim(space, "Radial inlay", (0, 0, 0.001), r, w, d, m, N=384, parent=origin, smooth=False)
    o.rotation_euler.x = pi / 2


for r, w, m in [
    (3.24, 0.012, edging),
    (3.29, 0.006, edging),
    (3.72, 0.019, edging),
    (3.96, 0.008, practical),
    (3.992, 0.012, edging),
    (4.38, 0.032, edging),
    (4.53, 0.023, ringed),
    (4.61, 0.009, ringed),
    (4.71, 0.019, edging),
    (5.21, 0.069, edging),
    (12.32, 0.073, edging),
]:
    padRing(r, w, m)
ticks = Batch()
hotTicks = Batch()
for j in range(180):
    a = tau * j / 180
    (hotTicks if j % 15 == 0 else ticks).box(
        (4.176 * cos(a), 4.176 * sin(a), 0.00123),
        (0.231 if j % 5 == 0 else 0.08, 0.039 if j % 5 == 0 else 0.013, 0.0011),
        (0, 0, a),
    )
ticks.bake(space, "Azimuth engraving", edging, parent=origin)
hotTicks.bake(space, "Index", ringed, parent=origin)
for j in range(6):
    a = j * tau / 6
    p = axial(
        space,
        "Pad    /    arc",
        (0, 0, 0.0017),
        [(4.4, -0.00036), (4.48, -0.00036), (4.48, 0.00036), (4.4, 0.00036)],
        practical,
        34,
        1.0,
        True,
        False,
        origin,
        span=(a + 0.164, a + 0.439),
    )
    p.rotation_euler.x = pi / 2
for x, y, z, w, h, u, he, name in [
    (3.8, 1.8, 7.4, 6.4, 2.6, 633, "fff4e5", "Key"),
    (-3.9, -1.8, 5.6, 6.77, 1.08, 613, "69baff", "Top edge"),
    (1.3, -6.8, 2.36, 0.56, 5.83, 437, "ff470c", "Sepia edge"),
    (5.4, -0.68, 1.9, 1.11, 3.8, 217, "9fccff", "Rake"),
    (-5.28, 4.75, 1.78, 1.48, 5.23, 228, "899dff", "Lamp fill"),
    (-4.3, -4.7, 2.32, 2.1, 2.68, 248, "ff4b0c", "Horizon"),
    (0, 0, 7.65, 7.32, 0.48, 418, "e2efff", "Roof"),
]:
    o = light(studioLights, name, (x, y, z), (0, 0, 1.18), u, w, he, h, origin)
    if name in ("Horizon", "Lamp fill", "Sepia edge"):
        o.visible_glossy = False
    key(o.data, "energy", [(430, 0.65 * u), (450, u * 0.88), (477, u * 0.95), (509, u), (576, 0.92 * u)])
light(studioLights, "Baffle glow", (-2.94, -3.9, 2.36), (1, 0, 0.34), 59, 1.92, "ff430e", 1.27, origin)
light(studioLights, "Port flare", (-1.92, -5.5, 3.55), (0, 0, 1.0), 61, 0.42, "ff602d", 3.82, origin)
sweep = light(
    studioLights, "Moving strip    /    canopy", (6, 0, 4.5), (0, 0, 1.14), 1600, 0.59, "ebffff", 8, origin
)
key(
    sweep,
    "location",
    [
        (431, (-4.7, 3.57, 4.58)),
        (458, (1.48, 4.45, 5.13)),
        (491, (6.34, -2.11, 4.13)),
        (536, (-4.82, -3.52, 3.31)),
        (578, (-6.74, -4.17, 4.41)),
    ],
)
key(
    sweep.data,
    "energy",
    [(431, 272), (447, 797), (468, 375), (489, 279), (504, 427), (519, 148), (526, 8), (534, 0), (576, 0)],
)
aimpoint = null(studioLights, "Strip focus", (0, 0, 1.16), origin, 0.25)
co = sweep.constraints.new("DAMPED_TRACK")
co.target = aimpoint
co.track_axis = "TRACK_NEGATIVE_Z"
titlecam = perspective(
    cameras,
    "07   Starwake",
    433,
    [(428, 53), (447, 46), (463, 42), (489, 48), (576, 51)],
    [
        (426, (-1.99, 3.81, 1.337)),
        (438, (-1.451, 4.78, 1.462)),
        (450, (-0.46, 7.04, 2.12)),
        (465, (3.64, 10.99, 4.49)),
        (489, (7.43, 11.02, 5.21)),
        (536, (8.62, 10.37, 4.53)),
        (593, (9.61, 10.38, 4.37)),
    ],
    [
        (427, (-0.918, 2.47, 1.148)),
        (440, (-0.73, 2.29, 1.19)),
        (450, (-0.24, 0.927, 1.257)),
        (467, (0, 0.34, 1.53)),
        (494, (0, 0.31, 1.984)),
        (576, (0, 0.24, 2.029)),
    ],
    [(426, -18), (445, -6.8), (468, 4.72), (494, 0), (576, 0)],
    4.3,
    origin,
)
focus = titlecam.parent.constraints[0].target
titlecam.parent.constraints.clear()
tracking = titlecam.parent.constraints.new("TRACK_TO")
tracking.target = focus
tracking.track_axis = "TRACK_NEGATIVE_Z"
tracking.up_axis = "UP_Y"
key(
    titlecam.data.dof,
    "aperture_fstop",
    [(433, 9.24), (447, 6.24), (458, 4.92), (476, 12.0), (490, 22.0), (576, 22.0)],
)
