bodykit = group("11   Splitters & optics", hero)
gunmetal = material("Aero    /    nickel", "46526b", 0.77, 0.277, 0.23)
micro(gunmetal, 81, 0.153, 0.33, 0.108, 0.00028, (1, 1, 13))
visor = material("Aero    /    dichroic lens", "032c4c", 0.31, 0.133, 0.72, 0.17, "108ada")
shade(visor).inputs["Coat Roughness"].default_value = 0.058
lampline = luminous("Aero    /    projector", "c3f5ff", 10.6)
wingline = luminous("Aero    /    accent line", "01aafe", 4.3)
grating = material("Aero    /    honeycomb", "101521", 0.5, 0.34)
gasket = material("Aero    /    matte rubber", "10141b", 0.09, 0.56)
for obj in list(hero.all_objects):
    if obj.name.endswith("Headlamp") or obj.name.endswith("Navigation light"):
        obj.hide_render = True
        obj.hide_viewport = True
    if obj.name.startswith("Running lights"):
        obj.hide_render = True
        obj.hide_viewport = True


def compositePanel(col, name, mat, vs, delta, b=0.003):
    p = [V(q) for q in vs]
    n = len(p)
    faces = [list(range(n)), list(range(n, 2 * n))]
    faces.extend((j, (j + 1) % n, (j + 1) % n + n, j + n) for j in range(n))
    return skin(col, name, p + [v + V(delta) for v in p], faces, mat, False, b, fix=True)


def airfoil(name, m, rows, b=0.007):
    p = [
        (x + w * s, y, z + h * t)
        for x, y, z, w, h in rows
        for s, t in [
            (-0.72, 1),
            (0.72, 1),
            (1, 0.61),
            (1, -0.42),
            (0.72, -1),
            (-0.72, -1),
            (-1, -0.42),
            (-1, 0.61),
        ]
    ]
    faces = [list(range(8)), list(range(len(p) - 8, len(p)))]
    for i in range(len(rows) - 1):
        t = i * 8
        for j in range(8):
            k = (j + 1) % 8
            faces.append((j + t, k + t, k + t + 8, j + t + 8))
    return skin(bodykit, name, p, faces, m, False, b, fix=True)


airfoil(
    "Ventral splitter",
    carbon,
    [
        (0, 2.114, -0.047, 1.067, 0.057),
        (0, 2.668, 0.011, 0.636, 0.059),
        (0, 2.92, 0.025, 0.335, 0.053),
        (0, 3.132, 0.027, 0.265, 0.028),
    ],
    0.009,
)
airfoil(
    "Ram duct housing",
    gunmetal,
    [(0, 2.812, 0.115, 0.306, 0.126), (0, 2.949, 0.114, 0.302, 0.112), (0, 3.052, 0.092, 0.266, 0.069)],
)
airfoil("Ram duct", ink, [(0, 2.92, 0.12, 0.267, 0.088), (0, 3.072, 0.101, 0.224, 0.052)])
airfoil(
    "Blade    /    central fairing",
    pearl,
    [
        (0, 2.69, 0.186, 0.354, 0.075),
        (0, 2.899, 0.176, 0.325, 0.087),
        (0, 3.044, 0.164, 0.285, 0.039),
        (0, 3.116, 0.132, 0.234, 0.018),
    ],
)
airfoil(
    "Blade    /    redline",
    vermilion,
    [
        (0, 2.62, 0.26, 0.128, 0.043),
        (0, 2.888, 0.221, 0.129, 0.049),
        (0, 3.045, 0.176, 0.107, 0.035),
        (0, 3.125, 0.136, 0.081, 0.022),
    ],
    0.005,
)
for i in range(-15, 16):
    box(
        bodykit,
        "Intake    /    lamella",
        (0.014 * i, 3.074, 0.089),
        (0.004, 0.009, 0.063 if abs(i) < 12 else 0.044),
        chrome,
        0.0008,
    )
box(bodykit, "Intake    /    blade", (0, 3.079, 0.081), (0.401, 0.011, 0.007), steel, 0.001)
flights(bodykit, "Nose insignia", (0, 2.938, 0.267), 0.127, painted, right=(-1, 0, 0), up=(0, -1, 0.37))
wordmark(bodykit, "Nose number", "07", (0, 2.549, 0.355), 0.138, painted, right=(-1, 0, 0), up=(0, -1, 0.168))
for s in (-1, 1):
    tag = "R    /    " if s > 0 else "L    /    "
    airfoil(
        tag + "Front blade",
        carbon,
        [
            (1.538 * s, 1.164, -0.082, 0.233, 0.046),
            (1.183 * s, 1.99, -0.075, 0.364, 0.048),
            (0.76 * s, 2.486, -0.025, 0.301, 0.036),
            (0.438 * s, 2.789, 0.022, 0.189, 0.027),
        ],
        0.009,
    )
    airfoil(
        tag + "Vane",
        gunmetal,
        [
            (1.476 * s, 1.226, 0.021, 0.073, 0.068),
            (1.178 * s, 1.953, 0.076, 0.123, 0.072),
            (0.775 * s, 2.394, 0.073, 0.136, 0.05),
            (0.563 * s, 2.625, 0.058, 0.128, 0.047),
        ],
        0.007,
    )
    edge = [
        (x * s, y, z)
        for x, y, z in (
            (1.661, 1.31, -0.098),
            (1.443, 1.99, -0.091),
            (0.988, 2.485, -0.038),
            (0.552, 2.789, 0.019),
        )
    ]
    curve(bodykit, tag + "Leading welt", edge, 0.0098, vermilion)
    edge = [
        (x * s, y, z)
        for x, y, z in (
            (1.632, 1.345, -0.091),
            (1.413, 1.986, -0.089),
            (0.975, 2.46, -0.036),
            (0.533, 2.783, 0.019),
        )
    ]
    curve(bodykit, tag + "De-ice wire", edge, 0.0036, chrome)
    for j in range(3):
        p = [
            (1.217 * s, 1.75 + j * 0.15, -0.052),
            (1.57 * s, 1.43 + j * 0.13, -0.061),
            (1.45 * s, 1.644 + j * 0.138, -0.091),
        ]
        compositePanel(bodykit, tag + "Outboard dive plane", carbon, p, (0, 0, -0.021), 0.002)
    lamp = []
    for y, x, w, h, z in [
        (1.42, 1.273, 0.056, 0.055, 0.152),
        (1.711, 1.223, 0.087, 0.091, 0.147),
        (2.145, 0.962, 0.113, 0.093, 0.155),
        (2.405, 0.713, 0.116, 0.069, 0.157),
        (2.594, 0.458, 0.055, 0.033, 0.144),
    ]:
        lamp.append((s * x, y, z, w, h))
    airfoil(tag + "Light tunnel", carbon, lamp, 0.006)
    airfoil(
        tag + "Glass",
        visor,
        [(x + s * 0.038, y + 0.017, z, w * 0.95, h * 0.78) for x, y, z, w, h in lamp],
        0.0045,
    )
    lens = [
        (x * s, y, z)
        for x, y, z in [
            (1.396, 1.6, 0.155),
            (1.314, 1.82, 0.159),
            (1.121, 2.147, 0.162),
            (0.857, 2.419, 0.159),
            (0.62, 2.571, 0.15),
            (0.546, 2.604, 0.145),
        ]
    ]
    curve(bodykit, tag + "Daytime filament", lens, 0.018, lampline)
    curve(bodykit, tag + "Cobalt strand", [(x, y, z - 0.039) for x, y, z in lens], 0.0083, wingline)
    for i in range(8):
        f = i / 7
        x = 1.249 - 0.555 * f
        y = 1.948 + 0.587 * f + 0.068 * sin(pi * f)
        box(
            bodykit,
            tag + "Lens divider",
            (s * x, y, 0.15),
            (0.024, 0.051, 0.107),
            steel,
            0.003,
            (0, 0, s * 0.79),
        )
    for k in range(5):
        x = (0.619 + 0.102 * k) * s
        y = 2.578 - 0.072 * k - 0.007 * k * k
        root = null(bodykit, tag + "Projector", (x, y, 0.153), size=0.051)
        root.rotation_euler.z = -s * (0.56 + 0.061 * k)
        for m, r, w, d, offset in [
            (black, 0.059, 0.058, 0.072, 0),
            (alu, 0.046, 0.012, 0.016, 0.045),
            (visor, 0.035, 0.034, 0.02, 0.052),
            (lampline, 0.021, 0.02, 0.011, 0.064),
        ]:
            rim(
                bodykit,
                tag + "LED",
                (0, offset, 0),
                r,
                w,
                d,
                m,
                N=28,
                parent=root,
                smooth=False,
                bevel=0.0013,
            )
    curve(
        bodykit,
        tag + "Deck seam",
        [
            (s * x, y, z)
            for x, y, z in [
                (0.726, 1.274, 0.538),
                (0.613, 1.643, 0.52),
                (0.483, 2.036, 0.422),
                (0.392, 2.295, 0.354),
                (0.304, 2.66, 0.302),
            ]
        ],
        0.0051,
        steel,
    )
    curve(
        bodykit,
        tag + "Flash seam",
        [
            (s * x, y, z)
            for x, y, z in [
                (0.167, 2.127, 0.413),
                (0.145, 2.462, 0.361),
                (0.121, 2.713, 0.303),
                (0.103, 2.942, 0.252),
            ]
        ],
        0.0032,
        steel,
    )
    for k in range(5):
        x = s * (0.947 - 0.022 * k)
        y = 0.982 + 0.081 * k
        z = 0.552 - 0.0161 * k
        box(
            bodykit,
            tag + "Air bleed",
            (x, y, z),
            (0.164 - 0.007 * k, 0.035, 0.022),
            ink,
            0.008,
            (-0.188, 0, s * 0.074),
        )
    for k in range(3):
        y = 1.582 + 0.103 * k
        box(
            bodykit,
            tag + "Temperature sensor",
            (s * (0.755 - 0.033 * k), y, 0.466 - 0.021 * k),
            (0.153, 0.084, 0.014),
            carbon,
            0.003,
            (rad(-12), 0, s * 0.09),
        )
    airfoil(
        tag + "Underwing duct",
        carbon,
        [
            (s * 1.97, -1.345, -0.134, 0.18, 0.118),
            (s * 2.08, -0.433, -0.111, 0.28, 0.144),
            (s * 1.739, 0.807, -0.058, 0.302, 0.123),
            (s * 1.439, 1.432, -0.025, 0.14, 0.08),
        ],
        0.019,
    )
    curve(
        bodykit,
        tag + "Side intake pinstripe",
        [
            (s * x, y, z)
            for x, y, z in [
                (2.235, -1.32, 0.199),
                (2.369, -0.52, 0.217),
                (1.757, 1.04, 0.22),
                (1.643, 1.19, 0.206),
            ]
        ],
        0.009,
        pearl,
    )
    for j in range(8):
        f = j / 7
        loc = (s * (2.18 - 0.358 * f), -0.011 + 0.73 * f, 0.121 + 0.014 * f)
        box(bodykit, tag + "Cooling louvre", loc, (0.042, 0.044, 0.136), steel, 0.006, (-0.2, 0, s * 0.47))
    airfoil(
        tag + "Pitot mast",
        gunmetal,
        [
            (s * 0.771, -0.384, 0.581, 0.031, 0.032),
            (s * 0.89, -0.181, 0.63, 0.031, 0.025),
            (s * 0.972, -0.092, 0.664, 0.028, 0.025),
        ],
        0.004,
    )
    airfoil(
        tag + "Optic",
        vermilion,
        [
            (s * 0.951, -0.162, 0.663, 0.044, 0.031),
            (s * 0.958, -0.115, 0.666, 0.091, 0.056),
            (s * 0.972, 0.023, 0.672, 0.025, 0.025),
        ],
        0.005,
    )
    box(bodykit, tag + "Position repeater", (s * 0.96, -0.171, 0.667), (0.123, 0.024, 0.034), ice, 0.006)
    for j in range(5):
        x = s * (0.192 + j * 0.033)
        box(
            bodykit, tag + "Nose vent", (x, 2.039, 0.466), (0.016, 0.073, 0.092), carbon, 0.003, (-0.26, 0, 0)
        )
for k in range(-10, 11):
    box(bodykit, "Snorkel matrix", (k * 0.027, 2.184, 0.409), (0.008, 0.023, 0.087), gasket, 0.002, (0, 0, 0))
shade(glass).inputs["Coat Roughness"].default_value = 0.076
shade(glass).inputs["Coat IOR"].default_value = 1.69
shade(glass).inputs["Base Color"].default_value = color("043e65")
