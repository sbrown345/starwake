import math

crew = group("03    Flight    |    Grand Prix")
racers = group("Grid   /   controls", crew)
cameras = group("04    Cameras    |    seven cuts")
palettes = [
    ("21   Amber", "f57904", "ffdc28", "063250", "ff7909", 0.97, 1.06, 0.62),
    ("14   Jade", "08d999", "efff28", "075475", "00ffbe", 0.89, 1.15, 1.18),
    ("36   Violet", "732fff", "ff238b", "42176b", "ff43af", 0.96, 1, 1.36),
    ("87   Cobalt", "0165fd", "2ee7fa", "0e1c3a", "25b5ff", 0.925, 1.12, 0.85),
    ("01   Eclipse", "242530", "e8f4ff", "694326", "ff6312", 1.0, 1.13, 1.05),
]


def challenger(palette):
    name, body, hue, gl, fire, width, sweep, height = palette
    racer = D.collections.new("SW    /    " + name)
    hull = material(name + "   /   chassis", body, 0.35, 0.19, 0.62, 0.06)
    paintTrim = material(name + "   /   accent", hue, 0.41, 0.24, 0.55, 0.03)
    canopy = material(name + "   /   glass", gl, 0.76, 0.124, 0.84)
    lamp = luminous(name + "   /   running lights", fire, 6.0)
    micro(hull, 168, 0.153, 0.235)
    replace = {
        pearl: hull,
        vermilion: paintTrim,
        findpaint("Merlot"): paintTrim,
        glass: canopy,
        cyan: lamp,
        tail: lamp,
    }
    for c in list(hero.children)[:6]:
        for o in c.objects:
            if o.type != "MESH":
                continue
            a = o.copy()
            racer.objects.link(a)
            a.hide_render = False
            a.hide_viewport = False
            if any(
                w in o.name
                for w in [
                    "Tail fin",
                    "Wing flash",
                    "Flash underline",
                    "Starwake roundel",
                    "Fin crown",
                    "Amber beacon",
                ]
            ):
                a.scale.z = height
            for slot in a.material_slots:
                if slot.material in replace:
                    new = replace[slot.material]
                    slot.link = "OBJECT"
                    slot.material = new
    for i in (-1, 1):
        ctr = (i * 1.312, -2.026, -0.032)
        for r, w, d, y, m in [
            (0.492, 0.021, 0.062, 0.0, chrome),
            (0.461, 0.064, 0.17, -0.017, steel),
            (0.449, 0.016, 0.03, -0.109, lamp),
            (0.39, 0.058, 0.15, -0.042, alu),
            (0.338, 0.006, 0.03, -0.117, black),
            (0.329, 0.33, 0.031, -0.043, lamp),
            (0.29, 0.289, 0.042, -0.065, inner),
            (0.164, 0.163, 0.14, -0.066, chrome),
            (0.112, 0.111, 0.115, -0.095, ice),
        ]:
            rim(
                racer,
                "Drive   /   " + name,
                (ctr[0], ctr[1] + y, ctr[2]),
                r,
                min(r - 0.0005, w),
                d,
                m,
                N=48,
                ratio=0.83,
                smooth=False,
                bevel=0.002,
            )
    for o in thrust.objects:
        a = o.copy()
        racer.objects.link(a)
        a.hide_render = False
        a.hide_viewport = False
        if a.type == "LIGHT":
            a.data = o.data.copy()
            a.data.animation_data_clear()
            a.data.energy = 27
            a.data.color = color(fire)[:3]
    return racer


rivalcraft = [challenger(pal) for pal in palettes]


def stepKeys(ob, prop, points):
    key(ob, prop, points, True)


def sampleFrames(start, end, step, include=()):
    return sorted(set(range(start, end + 1, step)).union([end, *include]))


wheel = null(racers, "01    Velocity    /    shared travel")
stepKeys(wheel, "location", [(f, (0, pathFrame(f), 0)) for f in sampleFrames(106, 453, 1, [1, 455])])
racingLine = [(140, 0), (180, -0.6), (212, 1.4), (240, 0.66), (277, -2.9), (299, 0), (361, 0.0)]


def heroLine(f):
    theta = axisRotation(f)
    y = pathFrame(f)
    heave = raceHeight(f)
    r = TUBE_R - heave
    side = section(racingLine, f) if f <= 361 else matchSpeed(0, -0.71, 3.925, f, 361, LIFTOFF)
    return (side + r * sin(theta), 0, TUBE_R - r * cos(theta) + vertical(y))


def heroTilt(f):
    theta = axisRotation(f)
    y = pathFrame(f)
    v = V(heroLine(f + 1)) - V(heroLine(f - 1))
    advanceY = max(1.0, pathFrame(f + 1) - pathFrame(f - 1))
    yaw = -atan2(v.x * cos(theta) + v.z * sin(theta), advanceY)
    tilt = section(
        [
            (1, 0),
            (98, 0),
            (110, 4.1),
            (121, -2.1),
            (159, 0),
            (282, 0.4),
            (330, 1.23),
            (370, 0.08),
            (392, 1.3),
            (411, -0.8),
            (431, -1.5),
        ],
        f,
    )
    lean = section(
        [
            (1, 0),
            (109, -0.6),
            (134, 1.2),
            (163, 2),
            (183, -2),
            (206, 3.9),
            (216, 2.1),
            (244, -3.5),
            (264, -5.9),
            (288, 4.5),
            (309, 1),
            (326, 2),
            (357, -3),
            (379, -2),
            (405, 6.2),
            (433, -0.8),
        ],
        f,
    )
    return (jumpPitch(y) + rad(tilt), -theta + rad(lean), yaw)


sw = dupe(racers, hero, "07    /    Vermilion", (0, 0, 0.97), scale=(0.96, 1.12, 1), parent=wheel)
sw.rotation_mode = "ZXY"
times = sampleFrames(1, 449, 1, [110, 150, 290, 373, 391, LIFTOFF, 433])
stepKeys(sw, "location", [(f, heroLine(f)) for f in times])
stepKeys(sw, "rotation_euler", [(f, heroTilt(f)) for f in times])
opponents = [
    [
        (-7, 5),
        (-6.82, 4),
        (-6.4, -10),
        (-6.9, -11),
        (-7.8, -13),
        (-9.2, -16),
        (-8, -29),
        (-6.41, -38),
        (-7.9, -43),
    ],
    [(7, 7), (5.76, 11), (7, 7.7), (6.86, 4), (6.43, 0.24), (5.1, -9), (6.86, -17), (7.55, -25), (8.74, -32)],
    [
        (-13.17, 13),
        (-12.8, 17),
        (-11.6, 5),
        (-12.8, 4),
        (-12.7, -3),
        (-12.2, -6.4),
        (-12.4, -13),
        (-12.1, -16.8),
        (-12, -24),
    ],
    [
        (13.17, 15),
        (12.7, 19),
        (13.25, 13),
        (13, 14),
        (12.6, 10),
        (11.8, 17.82),
        (11, 17.73),
        (11.6, -4.6),
        (11.7, -9.8),
    ],
    [
        (0, 20),
        (-0.64, 22),
        (0.53, 20),
        (-0.36, 18.5),
        (0.55, 15.8),
        (0.78, 18.7),
        (1.12, 18.39),
        (4.68, -13.3),
        (3.08, -24.5),
    ],
]
beats = [132, 175, 210, 230, 252, 285, 307, 360, 429]
pilots = []
for i, craft in enumerate(rivalcraft):
    course = opponents[i]
    name, _, _, _, _, width, length, height = palettes[i]
    pilot = dupe(racers, craft, name, (0, 0, 1), scale=(width, length, 0.9 if i == 0 else 1), parent=wheel)
    pilots.append(pilot)
    pilot.rotation_mode = "ZXY"
    xp = list(zip(beats, [p[0] for p in course]))
    yp = list(zip(beats, [p[1] for p in course]))

    def forward(f):
        return stage(f) + section(yp, f)

    launchFrame = crossingFrame(forward)
    launchX = section(xp, launchFrame)
    vx = (section(xp, launchFrame + 0.01) - section(xp, launchFrame - 0.01)) * RATE / 0.02
    vy = (forward(launchFrame + 0.01) - forward(launchFrame - 0.01)) * RATE / 0.02

    def lanePose(f):
        if f >= launchFrame:
            sec = (f - launchFrame) / RATE
            pos = (
                launchX + vx * sec,
                END_RAMP + vy * sec - pathFrame(f),
                glide(ramp(END_RAMP) + 1.0, RAMP_GRADE * vy, sec),
            )
            return V(pos), 0
        lane = section(xp, f)
        y = forward(f)
        distance = y - pathFrame(f)
        q = lane / TUBE_R
        w = curveAmount(y)
        roll = math.atan2(w * sin(q), (1 - w) + w * cos(q))
        h = (
            1.0
            + 0.32 * ease((y - 270) / 25) * (1 - smooth((y - 489) / 31))
            + 0.035 * sin(f * 0.119 + i * 2) * (1 - smooth((y - 478) / 40))
        )
        pos = (
            lane * (1 - w) + (TUBE_R - h) * sin(q) * w,
            distance,
            vertical(y) + h + (TUBE_R - h) * (1 - cos(q)) * w,
        )
        return V(pos), roll

    def drive(f):
        pos, roll = lanePose(f)
        v = lanePose(f + 1)[0] - lanePose(f - 1)[0]
        yaw = -math.atan2(
            v.x * cos(roll) + v.z * sin(roll), max(1.0, pathFrame(f + 1) - pathFrame(f - 1) + v.y)
        )
        pitch = math.atan2(
            v.z * cos(roll) - v.x * sin(roll), max(1.0, pathFrame(f + 1) - pathFrame(f - 1) + v.y)
        )
        tilt = (pitch + 0.009 * sin(i + f * 0.08), -roll + 0.035 * sin(f * 0.095 + i * 5), yaw)
        return pos, tilt

    steps = sampleFrames(1, 452, 2, [*beats, *range(376, 437), launchFrame])
    stepKeys(pilot, "location", [(f, drive(f)[0]) for f in steps])
    stepKeys(pilot, "rotation_euler", [(f, drive(f)[1]) for f in steps])
