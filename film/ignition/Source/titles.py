titles = group("06    Title    |    STARWAKE", S.collection)
word = material("Title    /    liquid silver", "b4c5dc", 0.75, 0.21, 0.77, 1.0)
t = word.node_tree
coord = node(t, "ShaderNodeTexCoord", -1570, 62)
xyz = node(t, "ShaderNodeSeparateXYZ", -1374, 82)
con(t, coord.outputs["Generated"], xyz.inputs[0])
chromeBand = gradient(
    t,
    -789,
    284,
    [
        (0.0, "a6d7fe"),
        (0.19, "f5fdff"),
        (0.41, "7699c2"),
        (0.48, "698ab0"),
        (0.5, "fdfdff"),
        (0.88, "ffffff"),
        (1.0, "e7f6ff"),
    ],
    "Foil",
)
con(t, xyz.outputs["Y"], chromeBand.inputs[0])
diagonal = mathnode(t, -1174, -18, "MULTIPLY", xyz.outputs["Y"], 0.1)
u = mathnode(t, -965, -29, "SUBTRACT", xyz.outputs["X"], diagonal)
glint = mathnode(t, -749, -88, "SUBTRACT", u, 0.0, "Light travel")
key(glint.node.inputs[1], "default_value", [(1, -1.52), (485, -0.37), (503, 0.47), (521, 1.36), (576, 1.6)])
glow = mathnode(t, -558, -77, "ABSOLUTE", glint)
width = node(t, "ShaderNodeMapRange", -314, -62, "Skim light")
width.inputs[1].default_value = 0.0
width.inputs[2].default_value = 0.139
width.inputs[3].default_value = 7.95
width.inputs[4].default_value = 1.525
con(t, glow, width.inputs[0])
con(t, chromeBand.outputs[0], shade(word).inputs["Base Color"])
con(t, chromeBand.outputs[0], shade(word).inputs["Emission Color"])
con(t, width.outputs[0], shade(word).inputs["Emission Strength"])
edgeColor = material("Title    /    smoked edge", "102744", 0.76, 0.182, 0.39, 0.3)
stripeColor = luminous("Title    /    vermilion", "ff4114", 2.38)
smallType = luminous("Title    /    platinum", "daeeff", 1.98)


def markView(camera):
    matte = null(titles, "Title    /    film plane", (0, 0, -6.7), camera, 0.05)
    key(
        matte,
        "scale",
        [(f, (s, s, s)) for f, s in [(1, 0.000001), (462, 0.000001), (463, 4.98), (486, 5.02), (576, 4.724)]],
    )
    locator = null(titles, "Lockup    /    motion", parent=matte, size=0.21)
    key(
        locator,
        "location",
        [
            (1, (-0.84, 0.161, 0)),
            (462, (-0.84, 0.161, 0)),
            (472, (-0.181, 0.161, 0)),
            (482, (0.009, 0.161, 0)),
            (490, (0, 0.161, 0)),
            (576, (0, 0.161, 0)),
        ],
    )
    key(
        locator,
        "scale",
        [(f, (v, v, v)) for f, v in [(1, 0.34), (462, 0.34), (472, 0.853), (482, 1.018), (492, 1), (576, 1)]],
    )
    for z, m, d, b in [
        (-0.008, edgeColor, 0.0048, 0.0032),
        (-0.002, stripeColor, 0.0027, 0.00112),
        (0.003, word, 0.00234, 0.00082),
    ]:
        wordmark(
            titles,
            "STARWAKE    /    " + m.name,
            "STARWAKE",
            (0, 0.018 + z * 0.276, z),
            0.63,
            m,
            (1, 0, 0),
            (0, 1, 0),
            b,
            d,
            locator,
        )
    small = null(titles, "Subtitle    /    Grand Prix", parent=locator, size=0.095)
    label(
        titles,
        "GRAND PRIX",
        "GRAND PRIX",
        (0, -0.047, 0),
        0.032,
        smallType,
        up=(0, 1, 0),
        parent=small,
        spacing=1.58,
        slant=0.23,
        depth=0.00012,
        extrude=0.00046,
    )
    for s in (-1, 1):
        outline = [[(s * x, y) for x, y in [(0.196, -0.049), (0.25, -0.049), (0.282, -0.044), (0.196, -0.044)]]]
        sign(
            titles,
            "Rule",
            (0.0, 0, 0),
            outline,
            stripeColor,
            up=(0, 1, 0),
            bevel=0.00019,
            depth=0.00046,
            parent=small,
        )
        flights(
            titles,
            "Works mark",
            (s * 0.169, -0.047, 0),
            0.029,
            stripeColor,
            up=(0, 1, 0),
            bevel=0.00012,
            depth=0.00034,
            parent=small,
        )
    key(small, "scale", [(f, (v, v, v)) for f, v in [(1, 0.000001), (480, 0.000001), (494, 1.0), (576, 1.0)]])
    key(small, "location", [(1, (0, 0.028, 0)), (480, (0, 0.018, 0)), (494, (0.0, 0, 0)), (576, (0, 0, 0))])
    for obj in titles.objects:
        if obj.type in ("FONT", "MESH", "CURVE"):
            obj.visible_shadow = False
            obj.visible_glossy = False
            obj.visible_diffuse = False
            obj.visible_transmission = False


markView(titlecam)
