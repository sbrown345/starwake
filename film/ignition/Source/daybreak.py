crossing = group("08   Daybreak    /    aerial checkpoint", env)


def skyGate(y, R):
    rimZ = vertical(y) + 0.97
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


skyGate(583, 15.6)


def landing():
    k = Kit(riser)
    for side in (-1, 1):
        k.box(foil, (side * 15.72, 914, -52), (2.76, 237, 96.8))
        for y in (816, 853, 913):
            k.box(graph, (side * 16.28, y, -106), (6.21, 8, 212))
            strut(k, foil, (side * 16.177, y, -16), (side * 16.177, y - 18, -1.65), 2.33, 3.06)
        k.box(exblue, (side * 15.61, 972, -3.52), (4.45, 353, 5.57))
        k.box(redline, (side * 17.92, 972, -1.81), (0.53, 353, 0.46))
        k.box(amberline, (side * 16.75, 796.73, -3.41), (0.74, 0.55, 4.23))
        for x in [3.48, 10.5]:
            for i in range(20):
                k.box(whitepaint, (x * side, 799 + 8 * i, 0.00045), (0.11, 4, 0.00037))
        k.box(exblue, (side * 15.73, 520.83, ramp(520.83) - 2.34), (3.84, 5, 3.73), (0.147, 0, 0))
        k.box(exrail, (side * 15.73, 520.83, ramp(520.83) - 2.37), (3.87, 4.37, 0.18), (0.147, 0, 0))
        for i in range(4):
            k.box(
                amberline,
                (side * 17.73, 520.83, ramp(520.83) - 2.34 + i * 0.427),
                (0.28, 5.1, 0.19),
                (0.147, 0, 0),
            )
    for j in range(24):
        k.box(amberline if j % 3 else bright, (j * 1.474 - 16.92, 796.92, -0.73), (0.97, 0.098, 0.19))
    k.bake("Recovery")


landing()
