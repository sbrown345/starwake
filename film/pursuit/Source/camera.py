STATIONS = [
    (-15, 3.873, 5.143, 0.895, 0.737, -1.706, 0.159, 38.51),
    (10, 3.873, 5.151, 0.9, 0.717, -1.699, 0.174, 38.47),
    (32, 3.579, 5.411, 0.949, 0.576, -1.387, 0.232, 38.275),
    (56, 2.68, 6.39, 1.07, 0.267, -0.682, 0.462, 36),
    (81, 1.15, 7.89, 1.37, 0.021, -0.114, 0.745, 33.1),
    (108, 0.39, 8.73, 1.47, 0.0, 0.03, 1.014, 31.16),
    (134, 0.14, 9.85, 1.92, 0.012, 0.52, 1.19, 29.16),
    (179, -0.47, 11.67, 3.52, 0.06, 0.942, 1.32, 28.4),
    (210, -0.47, 11.82, 3.49, 0.05, 0.904, 1.29, 28.3),
    (262, 0.13, 10.49, 2.74, 0, 0.772, 1.29, 27.56),
    (292, 0.12, 10.72, 2.93, 0, 0.6, 1.27, 27.17),
    (346, 0, 11.3, 3.5, 0, 0.594, 1.27, 26.72),
    (400, 0, 11.3, 3.5, 0, 0.59, 1.27, 26.72),
    (440, -0.15, 10.85, 2.75, 0.0, 0.495, 1.29, 27.42),
    (464, -0.55, 10.34, 2.42, 0.045, 0.31, 1.27, 28.05),
    (500, -1.83, 11.43, 3.98, 0.235, 0.37, 1.18, 28.16),
    (542, -3.12, 12.21, 5.04, 0.365, 0.32, 1.13, 28.5),
    (570, -2.32, 12.08, 4.4, 0.215, 0.38, 1.13, 28.8),
    (607, -0.64, 10.84, 2.61, 0.068, 0.47, 1.19, 29.13),
    (630, -0.12, 10.43, 2.28, 0, 0.45, 1.31, 29.3),
    (655, -0.075, 10.09, 2.1, 0, 0.41, 1.385, 29.9),
    (681, -0.067, 9.53, 1.895, 0, 0.35, 1.37, 30.88),
    (728, -0.067, 9.385, 1.826, 0, 0.34, 1.327, 31.16),
    (809, -0.067, 9.385, 1.821, 0, 0.34, 1.323, 31.16),
]


def window(f, sigma):
    steps = round(sigma * 4)
    w = [math.exp(-0.5 * (t / sigma) ** 2) for t in range(-steps, steps + 1)]
    total = sum(w)
    return [(f + i - steps, k / total) for i, k in enumerate(w)]


def controls(shot):
    rows = iter(STATIONS)
    a = next(rows)
    if shot <= a[0]:
        return a[1:]
    for b in rows:
        if shot <= b[0]:
            u = (shot - a[0]) / (b[0] - a[0])
            return tuple(x + u * (y - x) for x, y in zip(a[1:], b[1:]))
        a = b
    return a[1:]


@lru_cache(maxsize=2048)
def driver(f):
    return V(heroLine(f)) + V((0, pathFrame(f), 0))


def averaged(f, sigma):
    return sum((driver(j) * weight for j, weight in window(f, sigma)), V((0, 0, 0)))


def axes(a):
    return V((cos(a), 0, sin(a))), V((-sin(a), 0, cos(a)))


def filmPose(f):
    channels = [(controls(j), w) for j, w in window(f, 9)]
    dx, trail, h, px, lead, pz, lens = (sum(vals[i] * w for vals, w in channels) for i in range(7))
    loadUp = burnWindow(f, 139, 175, BURN, 217)
    release = burnWindow(f, BURN, 221, 222, 260)
    lens += 1.13 * loadUp - 3.13 * release
    trail += 1.18 * burnWindow(f, BURN, 203, 210, 254) - 0.43 * loadUp
    actor = driver(f)
    tunnel = smooth((f - 270) / 36) * smooth((456 - f) / 36)
    follow = averaged(f - 3, 4.4 + 2.63 * smooth((f - 431) / 52))
    focus = averaged(f, 3.83 + 2.55 * smooth((f - 431) / 52))
    end = smooth((f - 598) / 74)
    follow = follow.lerp(actor, end * 0.57)
    pivot = follow.lerp(averaged(f - 1.16, 1.63), tunnel)
    pivot.y = actor.y
    center = focus.lerp(averaged(f, 1.14), tunnel)
    center.y = actor.y
    side, normal = axes(axisRotation(f - 1.16))
    eye = pivot + side * dx + normal * h - V((0, trail, 0))
    right, top = axes(axisRotation(f))
    mark = center + right * px + top * pz + V((0, lead, 0))
    heading = (mark - eye).normalized()
    shoulder = axes(axisRotation(f - 3.84))[1]
    x = heading.cross(shoulder).normalized()
    y = x.cross(heading).normalized()
    rotation = Matrix((x, y, -heading)).transposed().to_quaternion()
    engine = actor + V((1.23, -2.44, -0.017))
    aim = engine.lerp(actor, smooth((f - 33) / 75))
    return eye, rotation, lens, (aim - eye).dot(heading)


dolly = null(cameras, "Dolly    /    stabilised chase", size=0.33)
dolly.rotation_mode = "QUATERNION"
saddle = null(cameras, "Trim    /    local framing", parent=dolly, size=0.25)
data = D.cameras.new("Chase    /    spherical")
camera = put(cameras, "01    Pursuit    /    continuous", data, parent=saddle)
data.sensor_fit = "HORIZONTAL"
data.sensor_width = 36
data.clip_start = 0.03
data.clip_end = 1920
data.display_size = 0.38
data.passepartout_alpha = 1
data.dof.use_dof = True
data.dof.aperture_blades = 9
data.dof.aperture_ratio = 1.18
key(
    data.dof,
    "aperture_fstop",
    [
        (1, 3.88),
        (36, 4.46),
        (118, 5.22),
        (320, 5.68),
        (512, 6.67),
        (618, 6.99),
        (669, 11),
        (705, 18),
        (END, 18),
    ],
)
places, rotations, focal, rack = [], [], [], []
for f in range(-1, END + 3):
    eye, rot, mm, focus = filmPose(f)
    if rotations and rot.dot(rotations[-1][1]) < 0:
        rot.negate()
    places.append((f, eye))
    rotations.append((f, rot))
    focal.append((f, mm))
    rack.append((f, focus))
key(dolly, "location", places, True)
key(dolly, "rotation_quaternion", rotations, True)
key(data, "lens", focal, True)
key(data.dof, "focus_distance", rack, True)
key(
    S.render,
    "motion_blur_shutter",
    [(f, 0.42 + 0.43 * burnWindow(f, BURN, 196, 224, 252)) for f in range(BURN, 253)],
    True,
)
S.camera = camera
CUES = [
    (1, "Ignition"),
    (70, "Strike"),
    (109, "Green"),
    (BURN, "Afterburn"),
    (245, "Approach"),
    (285, "Inversion"),
    (366, "Crown"),
    (447, "Dawn"),
    (464, "Flight"),
    (494, "Halo"),
    (537, "Apogee"),
    (619, "Catch"),
    (649, "Home"),
    (685, "Starwake"),
    (751, "Lights out"),
]
for frame, title in CUES:
    S.timeline_markers.new(title, frame=frame)
