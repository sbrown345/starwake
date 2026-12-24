crossing = group("08   Daybreak    /    aerial checkpoint", env)


def skyGate(y, R):
    rimZ = HERO.free((y - END_RAMP) / HERO.forward)
    holder = null(crossing, "Bastion    /    aerial checkpoint", (0, y, rimZ))
    steelset = Kit(crossing)
    arcs = Kit(crossing)
    glowset = Kit(crossing)
    for s in (-1, 1):
        x = s * (R + 2.09)
        p0 = V((x, y, rimZ))
        steelset.box(cladding, (x, y, rimZ - 103), (3.28, 5.7, 201))
        for side in (-1, 1):
            steelset.box(foil, (x + side * 1.57, y, rimZ - 99), (1.01, 4.64, 194))
            steelset.box(exrail, (x + side * 1.43, y - 2.74, rimZ - 64.12), (0.57, 0.38, 121))
            steelset.box(district[1], (x + side * 1.47, y - 2.931, rimZ - 62.94), (0.18, 0.22, 119))
            steelset.box(exframe, (x + side * 1.27, y, rimZ + 8.41), (1.02, 1.63, 6.98))
            steelset.box(redline, (x + side * 1.27, y, rimZ + 11.97), (1.06, 1.66, 0.33))
        steelset.box(graph, p0, (4.6, 7.8, 11.7))
        steelset.box(ceramic, (x, y, rimZ + 4.98), (4.86, 7.83, 0.76))
        steelset.box(exred, (x, y, rimZ - 4.27), (4.87, 7.92, 2.16))
        for j in range(4):
            steelset.box(foil, (x, y, rimZ - 8.57 - 3.43 * j), (4.26, 6.79, 1.35))
            steelset.box(amberline, (x, y, rimZ - 8.22 - 3.43 * j), (4.33, 6.84, 0.23))
        for k in range(9):
            steelset.box(coldwall, (x, y - 3.94, rimZ + 2.94 - k * 0.62), (2.54, 0.131, 0.124))
        for h in (0, 1):
            for i in range(10):
                phi = (0.084 + i * 0.133) * s + h * pi
                a, b = phi - 0.062, phi + 0.062
                for r, w, d, t, m in [
                    (R, 0.83, 0.0, 2.29, graph),
                    (R + 0.37, 0.76, 0.0, 1.96, exrail),
                    (R + 0.16, 0.867, 0.73, 0.46, concrete),
                    (R + 0.36, 0.23, -1.28, 0.13, hotwhite),
                    (R + 0.67, 0.22, -1.28, 0.13, teal),
                    (R, 0.12, 0, 1.79, coldwall),
                    (R + 0.98, 0.21, -0.97, 0.28, exred),
                ]:
                    target = glowset if m in (hotwhite, teal, coldwall) else arcs
                    railBatch(target, m, a, b, d - t * 0.5, d + t * 0.5, r, w, 4)
                if i % 3 == 0:
                    for j in range(3):
                        lamps(arcs, exrail, phi + 0.041 * (j - 1), -0.23, R + 1.02, 0.26, 2.77, 0.64)
                lamps(arcs, exblue, phi + 0.062, 0, R + 0.349, 0.25, 2.63, 0.58)
        light(
            lightset,
            "Checkpoint    /    edge",
            (s * (R - 1.24), y, rimZ),
            (0, y, rimZ),
            1920,
            5.1,
            "64defc",
            2.54,
        )
    steelset.bake("Anchor    /    carbon")
    for kit, n in [(arcs, "Frame"), (glowset, "Pulse")]:
        for m, b in kit.store.items():
            o = b.bake(crossing, n + "   /   " + m.name, m, parent=holder)
            o.location.z = -TUBE_R
    for s in (-1, 1):
        for z in (0.123, 0.581):
            rim(crossing, "Clearance wire", (0, y + z, rimZ), R + 0.391, 0.041, 0.034, teal, N=256)


skyGate(GATE, 15.6)


basin = group("09   Catch deck    /    Solstice", env)
arcade = group("10   Finish    /    Dusk gallery", env)
indigo = material("Gallery    /    midnight", "0b1121", 0.52, 0.39, 0.25)
crown = material("Gallery    /    porcelain", "536781", 0.66, 0.273, 0.3)
graphite = material("Gallery    /    rail", "131c2b", 0.69, 0.23, 0.26)
edgeIce = luminous("Gallery    /    winter", "7fdfff", 4.7)
edgeFire = luminous("Gallery    /    ember", "fa3912", 5.0)
runLight = luminous("Catch deck    /    marker", "b1f6ff", 6.3)
glassLane = material("Catch deck    /    anthracite", "212836", 0.48, 0.26, 0.54)
micro(glassLane, 4.5, 0.235, 0.32, 0.061, 0.0017, ratio=(1, 0.4, 1))
shade(glassLane).inputs["Coat Roughness"].default_value = 0.189


def runway_lights():
    distance = 1008
    y0 = DECK
    k = Kit(basin)
    box(
        basin,
        "Catch deck    /    continuous",
        (0, y0 + distance / 2, -0.72),
        (36, distance, 1.44),
        glassLane,
        0.067,
    )
    for s in [-1, 1]:
        k.box(exblue, (s * 15.8, y0 + distance / 2, -2.69), (4.33, distance, 3.09))
        k.box(exframe, (s * 9.8, y0 + distance / 2, -3.53), (3.07, distance, 5.36))
        k.box(exrail, (s * 17.61, y0 + distance / 2, 0.169), (0.54, distance, 0.889))
        k.box(graph, (s * 17.62, y0 + distance / 2, 0.694), (0.73, distance, 0.202))
        k.box(teal, (s * 17.79, y0 + 123, -2.66), (0.823, 246, 0.194))
        k.box(edgeFire, (s * 17.34, y0 + distance / 2, 0.56), (0.114, distance, 0.066))
        k.box(edgeIce, (s * 16.536, y0 + distance / 2, 0.001), (0.125, distance, 0.001))
        k.box(exwhite, (s * 16.16, y0 + distance / 2, 0.001), (0.178, distance, 0.001))
        k.box(cyan, (s * 15.91, y0 + distance / 2, 0.001), (0.042, distance, 0.001))
        k.box(graphite, (s * 14.04, y0 + distance / 2, 0.001), (1.95, distance, 0.001))
        for i in range(74):
            y = y0 + 7 + 12 * i
            for x in (3.5, 10.5):
                k.box(whitepaint, (s * x, y, 0.00037), (0.12, 6, 0.0004))
            k.box(exwhite if i % 2 else exred, (s * 17.29, y - 0.5, 0.165), (0.113, 11.92, 0.434))
            k.box(exred if i % 2 else edgeIce, (s * 16.982, y - 0.5, 0.001), (0.244, 11.93, 0.001))
            if i < 18:
                for j in range(3):
                    k.box(
                        runLight if j == 0 else exwhite,
                        (s * 14, y - 3 + j * 0.86, 0.0022),
                        (1.85, 0.27, 0.0005),
                        (0, 0, s * 0.423),
                    )
            else:
                k.box(exrail, (s * 14.76, y, 0.0022), (0.26, 9.67, 0.0005))
        for i in range(4):
            x = s * (3.97 + i * 3.75)
            k.box(exblue, (x, y0 + 0.36, -1.38), (3.64, 1.11, 2.21))
            for j in range(7):
                k.box(
                    amberline if i >= 2 else edgeIce,
                    (x + 0.44 * (j - 3), y0 - 0.211, -1.181),
                    (0.26, 0.13, 0.33),
                )
        for i in range(0, 420, 12):
            y = DECK + i
            k.box(exblue, (s * 17.69, y, 0.34), (0.63, 0.393, 1.49))
            k.box(runLight, (s * 17.69, y, 1.139), (0.525, 0.396, 0.123))
            k.box(exrail, (s * 17.68, y, -1.783), (0.81, 0.479, 3.979))
            k.box(amberline, (s * 18.09, y, -2.11), (0.08, 0.311, 2.75))
        for i in range(13):
            y = DECK + 11 + i * 54
            k.box(foil, (s * 13.62, y, -110), (4.02, 6.85, 211))
            k.box(concrete, (s * 13.5, y, -11.2), (4.63, 7.3, 17.17))
            strut(k, exframe, (s * 13.42, y, -26), (s * 13.9, y + 18, -3), 2.4, 2.6)
            strut(k, graph, (s * 13.42, y, -14.4), (s * 17.12, y, -2.8), 2.82, 3)
        for i in range(6):
            y = DECK + 13 + i * 25
            h = 8.6 + i * 1.2
            a = (s * 19.2, y, -12)
            b = (s * 21.66, y + 0.5, h)
            strut(k, graphite, a, b, 2.67, 3.2)
            strut(k, crown, (s * 18.88, y - 1.56, -6), (s * 21.14, y - 1.1, h), 0.66, 1.09)
            strut(k, teal, (s * 18.414, y - 1.31, -5), (s * 20.58, y - 1.1, h - 0.92), 0.18, 0.43)
            k.box(exred, (s * 21.61, y + 0.55, h - 1.33), (3.3, 3.7, 1.86))
            k.box(amberline, (s * 21.61, y + 0.55, h - 0.088), (3.32, 3.72, 0.32))
            k.box(foil, (s * 21.61, y + 0.55, h + 0.23), (3.34, 3.73, 0.33))
    k.bake("Vector    /    receiver")
    for side in (-1, 1):
        for y in [889, 937, 990, 1024]:
            light(
                lightset,
                "Receiver    /    pylon",
                (side * 16.85, y, 3.43),
                (0, y + 4, 0),
                876,
                11,
                "39c6ff",
                1.1,
            )
    for j in range(2):
        for i in range(-23, 23):
            box(
                basin,
                "Finish stripe",
                ((i + 0.5) * 0.7, 1038 + 0.7 * j, 0.00087),
                (0.7, 0.7, 0.00026),
                exwhite if (i + j) % 2 else carbon,
            )


def gallery():
    k = Kit(arcade)
    for ring in range(6):
        y = 1037 + ring * 9
        for s in (-1, 1):
            a = (s * 19.94, y, -7)
            b = (s * 17.86, y, 12.25)
            c = (s * 8.52, y, 18.31)
            for p, q in [(a, b), (b, c), (c, (0, y, 18.31))]:
                strut(k, crown, p, q, 1.7, 1.57)
                strut(k, exblue, (p[0] * 1.005, y - 0.83, p[2]), (q[0] * 1.005, y - 0.83, q[2]), 1.08, 0.28)
                if ring < 4:
                    strut(
                        k,
                        edgeIce if ring % 2 else amberline,
                        (p[0] * 0.994, y - 1.026, p[2] - 0.12),
                        (q[0] * 0.994, y - 1.026, q[2] - 0.12),
                        0.16,
                        0.19,
                    )
    k.box(indigo, (0, 1513, 18.99), (51, 880, 1.71))
    k.box(indigo, (0, 1800, 7.1), (61, 3, 40))
    for s in [-1, 1]:
        k.box(indigo, (s * 20.19, 1511, 6.56), (1.84, 849, 36.9))
        k.box(graphite, (s * 19.17, 1511, 3.55), (0.33, 849, 7.5))
        for x, z, mat in [
            (18.04, 1.2, edgeIce),
            (18.994, 1.63, edgeFire),
            (19, 1.85, edgeFire),
            (18.96, 6.4, exframe),
        ]:
            k.box(mat, (s * x, 1511, z), (0.26, 849, 0.095))
        for i in range(62):
            y = 1086 + i * 11.65
            k.box(graphite, (s * 18.76, y, 12.24), (0.79, 1.87, 13.77))
            k.box(exblue, (s * 18.76, y, 3.62), (0.74, 1.94, 4.3))
            k.box(foil, (s * 18.53, y, 3.55), (0.67, 1.35, 4))
            k.box(crown, (s * 14.96, y, 17.59), (9.03, 1.7, 0.89))
            if i < 11:
                tint = edgeIce if s < 0 else edgeFire
                k.box(tint, (s * 18.15, y, 4.1), (0.105, 1.09, 3.52))
                k.box(tint, (s * 15.2, y, 17.12), (4.69, 1.57, 0.07))
        for i in range(12):
            y = 1062 + i * 19
            light(
                lightset,
                "Gallery    /    strip",
                (s * 14.97, y, 9.47),
                (s * 0.4, y - 0.5, 0.83),
                930 if i < 9 else 543,
                10.83,
                "39bcff" if s < 0 else "ff6746",
                0.74,
            )
    k.bake("Dusk    /    concourse")


runway_lights()
gallery()
