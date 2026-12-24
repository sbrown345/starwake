env = group("01    Track    |    Eos")
bay = group("01   Launch gallery", env)
runway = group("02   Cloudway", env)
riser = group("03   Ramp & recovery", env)
lightset = group("02    Lighting    |    reflections")
sunlight = D.lights.new("Sun   /   first light", "SUN")
sunlight.energy = 3.6
sunlight.angle = rad(2.6)
sunlight.color = color("ffbd8e")[:3]
sun = put(lightset, "Dawn", sunlight, (18, 100, 12.2))
aim(sun, (0, 0, 0))
tarmac = material("Track    /    wet carbon", "20252c", 0.32, 0.26, 0.34)
micro(tarmac, 5, 0.2, 0.4, 0.19, 0.0033, (1, 0.43, 1))
exwhite = material("Track    /    ceramic", "a1adbd", 0.48, 0.36, 0.19)
exblack = material("Track    /    rubber", "090f1d", 0.23, 0.41)
exframe = material("Track    /    spar", "394252", 0.64, 0.31, 0.23)
exrail = material("Track    /    guardrail", "546273", 0.65, 0.23, 0.21)
exblue = material("Track    /    deep blue", "1e293b", 0.47, 0.315, 0.14)
exred = material("Track    /    safety orange", "eb3413", 0.38, 0.24, 0.31)
micro(exframe, 7, 0.26, 0.42, 0.08, 0.001)
micro(exrail, 9, 0.21, 0.32, 0.05, 0.001, ratio=(1, 0.24, 1))
whitepaint = material("Track    /    lane lines", "c4cbd1", 0.27, 0.3, 0.27)
stripe = material("Track    /    hazard", "ffa615", 0.23, 0.31, 0.19)
bright = luminous("Track    /    pearl strip", "cee9ff", 6.4)
redline = luminous("Track    /    tail strip", "ff3121", 7.3)
amberline = luminous("Track    /    sodium", "ff8b25", 6.8)
teal = luminous("Track    /    cyan", "03c8fa", 6.5)
dblue = luminous("Track    /    indigo", "313eff", 4.5)
letterlight = luminous("Track    /    type", "acd9ff", 2.4)
pinlight = luminous("Track    /    inset", "bbdfff", 1.1)


class Kit:
    def __init__(self, col):
        self.col = col
        self.store = {}

    def part(self, m):
        if m not in self.store:
            self.store[m] = Batch()
        return self.store[m]

    def box(self, m, *args):
        self.part(m).box(*args)

    def bake(self, title, edge=0):
        for m, b in self.store.items():
            b.bake(self.col, title + "    /    " + m.name.split("/")[-1].strip(), m, edge)


def paint(r, m, x, y, w, l, d=0.004, z0=0.002):
    if y - l * 0.5 >= 280:
        return
    l, miny = min(y + l * 0.5, 280) - (y - l * 0.5), y - l * 0.5
    r.box(m, (x, miny + l * 0.5, 0.00024 + z0 * 0.029), (w, l, 0.00046))


def floor():
    g = Kit(runway)
    box(bay, "Pit base", (0, -8, -0.51), (36, 96, 0.74), exframe)
    box(runway, "Carrier fascia", (0, 160, -0.36), (36, 240, 0.43), exblue)
    box(runway, "Carrier", (0, 160, -1.69), (34, 240, 2.24), exframe, 0.17)
    for side in (-1, 1):
        for j in range(39):
            y = -46 + j * 9
            if y >= 43 and y < 281:
                g.box(exblue, (side * 17.4, y, -1.22), (0.72, 8.95, 3.67))
                g.box(exrail, (side * 17.4, y, 0.67), (0.78, 8.88, 0.155))
                g.box(exwhite, (side * 17.03, y, 0.14), (0.14, 8.77, 0.49))
                g.box(redline, (side * 16.93, y, 0.38), (0.059, 8.59, 0.058))
                g.box(teal, (side * 17.39, y, -1.81), (0.94, 8.63, 0.108))
                for dy in (-3, 0, 3):
                    g.box(exframe, (side * 17.82, y + dy, -1), (0.42, 0.15, 3.92), (0, side * 0.075, 0))
    for i in range(-6, 17):
        y = i * 17
        if y < 0:
            continue
        for side in (-1, 1):
            for j in range(3):
                g.box(
                    bright if j == 0 else exwhite,
                    (side * 13.67, y + j * 0.6, 0.00076),
                    (1.46, 0.219, 0.0005),
                    (0, 0, -side * 0.48),
                )
    g.bake("Course")
    pads = Kit(bay)
    for i, (x, y) in enumerate([(0, 0), (-7, 5), (7, 7), (-13.17, 13), (13.17, 15), (0, 20)]):
        for side in (-1, 1):
            for m, z, w, v in [
                (orange, 0.009, 0.095, 3.05),
                (ink, 0.008, 0.44, 3.04),
                (exwhite, 0.007, 0.16, 2.87),
            ]:
                paint(pads, m, x + v * side, y, w, 7.1, z0=z)
            paint(pads, whitepaint, x + 2.68 * side, y + 3.45, 0.9, 0.165, z0=0.014)
            paint(pads, whitepaint, x + 2.68 * side, y - 3.45, 0.9, 0.165, z0=0.014)
            for j in range(21):
                pads.box(
                    stripe,
                    (x + 3.01 * side, y - 3.12 + j * 0.31, 0.00131),
                    (0.31, 0.074, 0.0005),
                    (0, 0, 0.6 * side),
                )
        paint(pads, whitepaint, x, y + 3.41, 4.36, 0.09)
        paint(pads, exblack, x, y - 3.53, 3.23, 0.094)
        label(
            bay,
            "Grid number",
            "%02d" % (7 if not i else i),
            (x, y - 4.75, 0.00097),
            2.24,
            whitepaint,
            up=(0, 1, 0),
            slant=0.25,
        )
    pads.bake("Grid")
    for k in range(54):
        for j in range(2):
            xx = (k - 26.5) * 0.62
            paintAt = (xx, 27 + 0.62 * j, 0.00051)
            box(bay, "Start stripe", paintAt, (0.62, 0.62, 0.0006), ink if (j + k) % 2 else whitepaint)
    for k in range(2):
        box(bay, "Grid seam", (0, 26.42 + k * 1.78, 0.0006), (33.51, 0.15, 0.00059), stripe)


floor()


def station():
    racks = Kit(bay)
    glow = Kit(bay)
    box(bay, "Vault", (0, -10, 13.2), (39, 99, 1), exblack, 0.065)
    box(bay, "Aft", (0, -57, 6.4), (39, 1, 12.8), exblue)
    for s in (-1, 1):
        box(bay, "Pit wall", (s * 18.6, -9.5, 6.4), (1.21, 98, 12.8), exblack)
        for i in range(12):
            y = -53 + i * 8
            for k in range(2):
                x = s * (4.55 + 8.91 * k)
                racks.box(exframe, (x, y, 12.57), (8.8, 7.8, 0.67))
                racks.box(exblue, (x, y, 12.14), (8.72, 7.58, 0.22))
                racks.box(exrail, (x, y, 12), (8.69, 0.36, 0.27))
                racks.box(exblack, (x, y - 1, 12), (8.21, 0.78, 0.46))
                glow.box(bright, (x, y - 1, 11.75), (7.8, 0.45, 0.073))
                glow.box(pinlight, (x, y + 0.24, 11.87), (7.8, 0.076, 0.066))
                for j in range(6):
                    racks.box(exblack, (x - 3 + j * 1.23, y + 2.47, 11.94), (0.75, 1.95, 0.035))
            racks.box(exblue, (17.8 * s, y, 5.94), (0.52, 7.79, 11.74))
            racks.box(exframe, (17.41 * s, y, 3.58), (0.73, 7.88, 6.92))
            racks.box(exblack, (17.07 * s, y, 3.67), (0.23, 7, 5.2))
            racks.box(exblue, (16.956 * s, y, 3.65), (0.12, 6.53, 4.78))
            racks.box(exblack, (17.02 * s, y, 8.38), (0.94, 7.1, 2.42))
            racks.box(glass, (16.57 * s, y, 8.34), (0.17, 6.93, 2.1))
            for j in (-1, 0, 1):
                racks.box(exframe, (16.41 * s, y + 1.9 * j, 8.34), (0.23, 0.089, 2.28))
            for k in range(7):
                racks.box(exframe, (16.85 * s, y, 1.57 + 0.38 * k), (0.115, 6.43, 0.09))
            for d in (-1, 1):
                racks.box(exblack, (16.86 * s, y + 3.53 * d, 4), (0.59, 0.6, 8))
                racks.box(exrail, (16.51 * s, y + 3.5 * d, 5), (0.26, 0.44, 9.09))
                glow.box(teal, (16.36 * s, y + 3.51 * d, 4.56), (0.108, 0.19, 7.54))
            racks.box(exrail, (16.12 * s, y, 10), (0.6, 7.75, 2.14), (0, -s * 0.77, 0))
            glow.box(amberline, (15.98 * s, y, 9.47), (0.27, 7.64, 0.075))
            for k in range(7):
                racks.box(stripe, (16.59 * s, y + 3.25, 1 + 0.44 * k), (0.104, 0.32, 0.14), (s * 0.58, 0, 0))
            racks.box(exblack, (16.6 * s, y, 0.63), (0.87, 7.7, 1.16))
            glow.box(amberline, (16.14 * s, y, 0.81), (0.063, 7.65, 0.075))
            glow.box(pinlight, (16.12 * s, y, 0.12), (0.062, 7.8, 0.046))
            if i % 2:
                wordmark(
                    bay,
                    "Pit logotype",
                    "STARWAKE",
                    (s * 16.8, y, 5.11),
                    4.88,
                    letterlight,
                    right=(0, -s, 0),
                    bevel=0.002,
                    depth=0.004,
                )
            else:
                label(
                    bay,
                    "Pit ID",
                    "%02d    /    PIT" % (i + 2),
                    (s * 16.8, y, 5),
                    1.35,
                    painted,
                    right=(0, -s, 0),
                    slant=0.24,
                )
        racks.box(exrail, (s * 3.9, -10, 11.53), (0.37, 98, 0.4))
        glow.box(amberline, (s * 3.9, -10, 11.27), (0.24, 98, 0.094))
        for x in (6, 6.55, 14.4):
            racks.box(exrail, (s * x, -10, 11.68), (0.33, 98, 0.3))
        for k in range(3):
            glow.box(teal if k == 1 else pinlight, (s * (9.2 + k * 0.41), -10, 11.62), (0.12, 98, 0.085))
    racks.bake("Vault", 0.025)
    glow.bake("Practical strips")
    for s in (-1, 1):
        light(
            lightset,
            "Bay   /   side softbox",
            (8 * s, 0.1, 3),
            (0, 0, 1),
            1040,
            8,
            "50bfff" if s < 0 else "ff7045",
            1.6,
        )
        light(lightset, "Bay    /   truss", (15 * s, 13, 6), (0, 12, 2), 1720, 23, "69c9ff", 4.6)
        light(lightset, "Bay    /   kicker", (12 * s, -10, 3), (0, 3, 2), 900, 8, "fee1b6", 1.2)
    for i in range(6):
        y = -12 + i * 8
        light(lightset, "Overhead strip", (0, y, 11.5), (0, y, 0), 1380, 14, "a9cdfd", 1.32)
    light(lightset, "Bay    /    broad key", (-2.5, -2, 6), (0, 0, 0), 850, 7, "c2deff", 1.7)
    light(lightset, "Bay    /    foil", (3.8, -6, 2), (0, 0, 1), 410, 3, "fff0df", 0.45)
    light(lightset, "Bay    /    rotor", (-3, -5, 2.3), (1.31, -2, 1), 120, 1.6, "92dfff", 0.18)


station()


def gantry():
    gate = group("Pulse gantry", bay)
    y = 24.9
    box(gate, "Start bridge", (0, y, 6.28), (34, 1.26, 1.94), exblue, 0.15)
    box(gate, "Visor", (0, y - 0.39, 7.18), (33.96, 1.54, 0.27), exrail, 0.06)
    box(gate, "Lip", (0, y - 0.24, 5.36), (33.97, 1, 0.106), exrail, 0.027)
    box(gate, "Lights", (0, y - 0.7, 5.31), (33.88, 0.11, 0.073), teal, 0.021)
    for s in (-1, 1):
        for x in (4.21, 12.43):
            box(gate, "Hanger", (s * x, y, 9.52), (0.42, 0.73, 5.36), exrail, 0.06)
            box(gate, "Hanger lamp", (s * x, y - 0.4, 9.52), (0.164, 0.07, 5.34), teal, 0.013)
        wordmark(
            gate,
            "Header",
            "STARWAKE",
            (s * 8.85, y - 0.674, 6.26),
            7.84,
            letterlight,
            depth=0.012,
            bevel=0.003,
        )
        for i in range(3):
            for z in (-1, 1):
                box(
                    gate,
                    "Grid arrows",
                    (s * (13.95 + 0.69 * i), y - 0.679, 6.29 + 0.307 * z),
                    (0.263, 0.138, 0.807),
                    amberline,
                    0.018,
                    (0, -s * z * 0.631, 0),
                )
    for i in range(5):
        x = (i - 2) * 1.5
        box(gate, "Beacon   /   hood", (x, y - 0.782, 6.308), (1.36, 0.62, 1.48), exblack, 0.107)
        l = luminous("Grid    /    signal %02d" % (i + 1), "ff2307", 0.15)
        f = 49 + i * 12
        level(l, [(f - 1, 0.08), (f, 11), (105, 11), (108, 0.13), (109, 15), (143, 9), (160, 1)])
        key(
            shade(l).inputs["Emission Color"],
            "default_value",
            [(106, color("ff2307")), (108, color("17ff95"))],
        )
        rim(gate, "Beacon   /   socket", (x, y - 1.13, 6.3), 0.617, 0.091, 0.23, exrail, N=48, bevel=0.017)
        rim(gate, "Beacon   /   lens", (x, y - 1.185, 6.3), 0.525, 0.524, 0.07, l, N=48, smooth=False)
        cells = Batch()
        for k in range(-6, 7):
            cells.box((x + 0.077 * k, y - 1.225, 6.3), (0.01, 0.008, 2 * sqrt(0.52**2 - (0.077 * k) ** 2)))
        cells.bake(gate, "Beacon   /   matrix", ink)
    wash = light(gate, "Release", (0, y - 1.7, 5.783), (0, y - 6, 0), 500, 9, "ff2407", 1.32)
    key(wash.data, "energy", [(1, 0), (79, 150), (104, 613), (106, 92), (110, 1690), (136, 680), (162, 48)])
    key(wash.data, "color", [(106, color("ff2407")[:3]), (108, color("44ffab")[:3])])


gantry()
