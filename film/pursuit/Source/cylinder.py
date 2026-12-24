bore = group("04   Inversion    /    cylinder", env)
ribs = group("05   Recessed lighting", env)
threshold = group("06   Throat    /    access", env)
vaultblue = material("Bore    /    midnight", "192539", 0.53, 0.257, 0.31)
micro(vaultblue, 11, 0.17, 0.32, 0.12, 0.0016, (1, 0.44, 1))
titan = material("Bore    /    plate", "455a6b", 0.76, 0.236, 0.32)
micro(titan, 13, 0.21, 0.34, 0.11, 0.0016)
heat = material("Bore    /    nickel", "987358", 0.82, 0.28, 0.12)
wallpaint = material("Bore    /    enamel", "c1cbd7", 0.42, 0.245, 0.37)
amberwall = luminous("Bore    /    arc lights", "ff5415", 6.85)
coldwall = luminous("Bore    /    runners", "00d7ff", 8.45)
hotwhite = luminous("Bore    /    white", "bbebff", 9.88)
stencil = luminous("Bore    /    directions", "ff9318", 2.1)
dusk = material("Bore    /    smoked glass", "061c2b", 0.59, 0.15, 0.62)


def onBore(a, y, r):
    return V((sin(a) * r, y, TUBE_R - cos(a) * r))


def railBatch(kit, mat, begin, end, y1, y2, radius, thickness, n=1):
    batch = kit.part(mat)
    for i in range(n):
        a = begin + (end - begin) * i / n
        b = begin + (end - begin) * (i + 1) / n
        batch.add(
            [
                onBore(angle, y, r)
                for r in (radius, radius + thickness)
                for angle, y in ((a, y1), (b, y1), (b, y2), (a, y2))
            ],
            cube_faces,
        )


def lamps(kit, mat, a, y, r, w, l, t, twist=0):
    matRot = Matrix.Rotation(-a, 3, "Y")
    if twist:
        matRot = matRot @ Matrix.Rotation(twist, 3, "Z")
    kit.box(mat, onBore(a, y, r), (w, l, t), matRot)


load("ribbon")


def lock():
    structure = Kit(threshold)
    for y in (MOUTH, THROAT):
        f = -1 if y == MOUTH else 1
        for i in range(48):
            idx = min(i, 47 - i)
            if idx < 8:
                continue
            a = i * tau / 48
            b = (i + 1) * tau / 48
            railBatch(structure, exblue, a + 0.0008, b - 0.0008, y - 1.92, y + 1.92, 17.18, 3.8, 3)
            for d, r, h, w, m in [
                (0.34, 18.0, 3.1, 2.33, exrail),
                (1.58, 17.46, 2.71, 1.08, titan),
                (2.34, 17.13, 2.56, 0.79, exblack),
                (2.323, 19.78, 0.34, 0.26, bright),
                (2.595, 17.145, 0.44, 0.7, coldwall),
                (2.43, 17.46, 0.07, 0.67, bright),
                (0.14, 21.38, 0.7, 1.66, exred),
            ]:
                railBatch(
                    structure, m, a + 0.003, b - 0.003, y + f * d - w * 0.5, y + f * d + w * 0.5, r, h, 3
                )
            for u in (0.023, 0.106):
                lamps(structure, exrail, a + u, y + f * 2.837, 18.25, 0.19, 0.215, 1.77)
            if idx % 3 == 0:
                for j in (0, 1, 2):
                    lamps(
                        structure, amberline, (a + b) * 0.5, y + f * 2.91, 17.86 + 0.35 * j, 1.08, 0.16, 0.17
                    )
            else:
                lamps(structure, exrail, (a + b) * 0.5, y + f * 2.84, 18.15, 1.26, 0.21, 0.983)
        for side in (-1, 1):
            box(
                threshold,
                "Mouth support",
                (side * 17.82, y, 3.52),
                (3.34, 5.12, 14.8),
                exframe,
                0.46,
                (0, side * 0.34, 0),
            )
            for q in (-1, 1):
                box(
                    threshold,
                    "Mouth shield",
                    (side * 17.82, y + q * 2.57, 3.52),
                    (2.54, 0.27, 14.3),
                    exred,
                    0.12,
                    (0, side * 0.34, 0),
                )
                box(
                    threshold,
                    "Mouth LED",
                    (side * 17.39, y + q * 2.781, 3.57),
                    (0.23, 0.15, 13.72),
                    bright,
                    0.041,
                    (0, side * 0.34, 0),
                )
            for j in range(8):
                box(
                    threshold,
                    "Gusset",
                    (side * (13.8 + j * 0.48), y + f * 3.07, 1.22 + j * 0.93),
                    (0.57, 0.62, 0.85),
                    exrail,
                    0.04,
                    (0, side * 0.34, 0),
                )
    structure.bake("Iris")


lock()
for i in range(1 + int((THROAT - MOUTH) / 16)):
    y = MOUTH + 16 * i
    for k in range(3):
        a = (k + 0.5) * tau / 3
        p = onBore(a, y, 15.99)
        light(
            lightset,
            "Rib    /    wall wash",
            p,
            (0, y + 2, 17),
            1450 if k != 1 else 1170,
            6.3,
            "56cfff" if k != 1 else "ff6a35",
            1.58,
        )
for i in range(9):
    y = MOUTH + 10 + i * 36
    a = (i / 9) * tau
    p = onBore(a, y, 9.7)
    light(lightset, "Rib    /    follow", p, onBore(a, y, 18), 1320, 8.1, "a5ccff", 3.4)


def fill():
    rail = null(crew, "07    /    reflection rig", parent=wheel)
    stepKeys(rail, "location", [(f, heroLine(f)) for f in times])
    stepKeys(rail, "rotation_euler", [(f, (0, -axisRotation(f), 0)) for f in times])
    for title, pos, w, h, kel, powr in [
        ("Racing softbox", (-3.8, 2.3, 5.1), 6.5, 2.4, "badfff", 650),
        ("Rim", (5.75, -1.22, 2.53), 1.16, 7.24, "ffa66a", 440),
        ("Sill", (-3.95, 0.12, 1.03), 1.26, 5.42, "87cbff", 187),
    ]:
        obj = light(lightset, title, pos, (0, 0, 0.26), powr, w, kel, h, rail)
        key(
            obj.data,
            "energy",
            [
                (f, powr * v)
                for f, v in [
                    (1, 0),
                    (118, 0),
                    (153, 0.54),
                    (179, 0.9),
                    (224, 1.14),
                    (263, 1.3),
                    (289, 0.51),
                    (362, 0.6),
                    (441, 0.66),
                    (476, 1.01),
                    (527, 0.81),
                    (602, 0.57),
                    (632, 0.82),
                    (680, 1.28),
                    (792, 0.89),
                ]
            ],
        )


fill()
