def plate_axes(right, up):
    r, u = V(right).normalized(), V(up).normalized()
    n = r.cross(u).normalized()
    return Matrix((r, n.cross(r), n)).transposed()


def label(
    col,
    title,
    text,
    pos,
    size,
    m,
    right=(1, 0, 0),
    up=(0, 0, 1),
    parent=None,
    spacing=1.0,
    slant=0.0,
    depth=0,
    extrude=0,
):
    data = D.curves.new(title, "FONT")
    data.body = text
    data.align_x = "CENTER"
    data.align_y = "CENTER"
    data.shear = slant
    data.space_character = spacing
    data.size = size
    data.resolution_u = 5
    data.bevel_depth = depth
    data.bevel_resolution = 2
    data.extrude = extrude
    data.materials.append(m)
    a = put(col, title, data, pos, parent)
    a.rotation_euler = plate_axes(right, up).to_euler()
    return a


def sign(
    col, name, pos, outlines, m, right=(1, 0, 0), up=(0, 0, 1), bevel=0.0, depth=0.001, parent=None, scale=1.0
):
    data = D.curves.new(name, "CURVE")
    data.dimensions = "2D"
    data.fill_mode = "BOTH"
    data.resolution_u = 2
    data.bevel_resolution = 3
    data.bevel_depth = bevel
    data.extrude = depth
    for path in outlines:
        sp = data.splines.new("POLY")
        sp.points.add(len(path) - 1)
        for pt, (x, y) in zip(sp.points, path):
            pt.co = (scale * x, scale * y, 0, 1)
        sp.use_cyclic_u = True
    data.materials.append(m)
    a = put(col, name, data, pos, parent)
    a.rotation_euler = plate_axes(right, up).to_euler()
    return a


glyphs = {
    "S": (
        1.04,
        [
            [
                (0, 0.16),
                (0.084, 0.24),
                (0.74, 0.24),
                (0.78, 0.29),
                (0.78, 0.408),
                (0.175, 0.408),
                (0.028, 0.554),
                (0.028, 0.83),
                (0.2, 1),
                (1.04, 1),
                (1.04, 0.881),
                (0.934, 0.775),
                (0.326, 0.775),
                (0.288, 0.734),
                (0.288, 0.645),
                (0.874, 0.645),
                (1.04, 0.493),
                (1.04, 0.183),
                (0.853, 0),
                (0, 0),
            ]
        ],
    ),
    "T": (
        1.05,
        [
            [
                (0, 0.75),
                (0, 1),
                (1.05, 1),
                (1.05, 0.84),
                (0.96, 0.75),
                (0.664, 0.75),
                (0.664, 0),
                (0.389, 0),
                (0.389, 0.75),
            ]
        ],
    ),
    "A": (
        1.19,
        [
            [(0, 0), (0.416, 1), (0.78, 1), (1.19, 0), (0.888, 0), (0.815, 0.191), (0.358, 0.191), (0.28, 0)],
            [(0.449, 0.42), (0.733, 0.42), (0.592, 0.791)],
        ],
    ),
    "R": (
        1.09,
        [
            [
                (0, 0),
                (0, 1),
                (0.896, 1),
                (1.054, 0.84),
                (1.054, 0.53),
                (0.9, 0.38),
                (0.79, 0.38),
                (1.09, 0),
                (0.747, 0),
                (0.475, 0.368),
                (0.275, 0.368),
                (0.275, 0),
            ],
            [(0.275, 0.593), (0.744, 0.593), (0.78, 0.63), (0.78, 0.741), (0.742, 0.779), (0.275, 0.779)],
        ],
    ),
    "W": (
        1.5,
        [
            [
                (0, 1),
                (0.29, 1),
                (0.45, 0.329),
                (0.627, 1),
                (0.882, 1),
                (1.071, 0.342),
                (1.221, 1),
                (1.5, 1),
                (1.209, 0),
                (0.922, 0),
                (0.747, 0.592),
                (0.572, 0),
                (0.294, 0),
            ]
        ],
    ),
    "K": (
        1.097,
        [
            [
                (0, 0),
                (0, 1),
                (0.275, 1),
                (0.275, 0.616),
                (0.439, 0.616),
                (0.776, 1),
                (1.1, 1),
                (0.673, 0.521),
                (1.097, 0),
                (0.746, 0),
                (0.441, 0.385),
                (0.275, 0.385),
                (0.275, 0),
            ]
        ],
    ),
    "E": (
        1,
        [
            [
                (0, 0),
                (0, 1),
                (1, 1),
                (1, 0.861),
                (0.912, 0.776),
                (0.28, 0.776),
                (0.28, 0.618),
                (0.847, 0.618),
                (0.847, 0.394),
                (0.28, 0.394),
                (0.28, 0.228),
                (1, 0.228),
                (1, 0.086),
                (0.913, 0),
            ]
        ],
    ),
    "0": (
        0.82,
        [
            [(0, 0.16), (0, 0.84), (0.16, 1), (0.66, 1), (0.82, 0.84), (0.82, 0.16), (0.66, 0), (0.16, 0)],
            [
                (0.246, 0.253),
                (0.288, 0.208),
                (0.538, 0.208),
                (0.58, 0.25),
                (0.58, 0.737),
                (0.537, 0.792),
                (0.29, 0.792),
                (0.246, 0.747),
            ],
        ],
    ),
    "7": (0.79, [[(0, 1), (0.79, 1), (0.79, 0.79), (0.359, 0), (0.083, 0), (0.528, 0.77), (0, 0.77)]]),
}


def lettering(text, slant=0.233, spacing=0.075):
    x = 0
    paths = []
    prev = ""
    for ch in text:
        if prev + ch in ("TA", "WA", "AW", "RA"):
            x -= 0.105
        w, loops = glyphs[ch]
        for loop in loops:
            paths.append([(x + i + j * slant, j - 0.5) for i, j in loop])
        x += spacing + w
        prev = ch
    span = x - spacing + slant
    return [[(i - span / 2, j) for i, j in loop] for loop in paths], span


def wordmark(
    col,
    title,
    text,
    pos,
    w,
    m,
    right=(1, 0, 0),
    up=(0, 0, 1),
    bevel=0.0002,
    depth=0.0005,
    parent=None,
    slant=0.233,
    spacing=0.075,
):
    paths, span = lettering(text, slant, spacing)
    return sign(col, title, pos, paths, m, right, up, bevel, depth, parent, w / span)


def flights(col, title, pos, w, m, right=(1, 0, 0), up=(0, 0, 1), bevel=0.0002, depth=0.0005, parent=None):
    paths = [
        [(x - 0.5, y - 0.31) for x, y in [(v, 0), (v + 0.216, 0), (v + 0.393, 0.62), (v + 0.177, 0.62)]]
        for v in (0, 0.303, 0.606)
    ]
    return sign(col, title, pos, paths, m, right, up, bevel, depth, parent, w)
