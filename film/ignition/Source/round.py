S.name = "02    IGNITION    /    Scope    •    4K"
R = S.copy()
R.name = "01    IGNITION    /    Round    •    2160"
R.render.resolution_x = 2160
R.render.resolution_y = 2160
R.render.filepath = "//Renders/Round_"
R.compositor_effects[0].node_group = S.compositor_effects[0].node_group.copy()
t = R.compositor_effects[0].node_group
t.name = "Finish    /    round gate"
for n in t.nodes:
    if n.type == "R_LAYERS":
        n.scene = R
    if n.type == "GROUP_OUTPUT":
        out = n
source = out.inputs[0].links[0].from_socket
out.location = (1192, 0)
gate = node(t, "CompositorNodeEllipseMask", 44, 558, "Bezel    /    1:1")
gate.inputs["Size"].default_value = (1.0, 1.0)
matte = node(t, "CompositorNodeBoxMask", 44, 317, "Shutter    /    overtake")
key(
    matte.inputs["Size"],
    "default_value",
    [
        (f, (1.0, h))
        for f, h in [
            (1, 1.0),
            (201, 1.0),
            (218, 0.642),
            (239, 0.602),
            (267, 0.602),
            (279, 0.675),
            (295, 1.0),
            (576, 1.0),
        ]
    ],
)
prod = node(t, "ShaderNodeMath", 343, 411, "Aperture")
prod.operation = "MULTIPLY"
con(t, gate.outputs[0], prod.inputs[0])
con(t, matte.outputs[0], prod.inputs[1])
aa = node(t, "CompositorNodeAntiAliasing", 552, 379, "Aperture    /    soften")
con(t, prod.outputs[0], aa.inputs[0])
border = node(t, "ShaderNodeMix", 877, 48, "Bezel    /    bypass for full square")
border.data_type = "RGBA"
border.inputs[6].default_value = (0.0, 0.0, 0.0, 1.0)
con(t, aa.outputs[0], border.inputs[0])
con(t, source, border.inputs[7])
con(t, border.outputs[2], out.inputs[0])
roundCam = group("08    Reframes    |    circular", R.collection)
cropping = {
    1: [(1, 1.12, -0.022, -0.03), (39, 1.06, 0.045, -0.025), (72, 1.31, 0.055, -0.012)],
    73: [
        (72, 0.928, 0.04, -0.029),
        (92, 1.042, 0.029, -0.024),
        (112, 1.19, 0.0, 0.006),
        (143, 1.14, 0.0, -0.012),
        (163, 1.15, -0.014, 0.0),
    ],
    163: [(162, 0.94, -0.022, -0.061), (191, 1.08, -0.024, -0.049), (216, 1.24, 0.018, -0.048)],
    217: [
        (217, 0.91, 0.034, -0.01),
        (245, 0.964, 0.036, -0.012),
        (259, 1.023, 0.034, -0.015),
        (281, 1.22, 0.024, -0.006),
        (289, 1.28, 0.0, 0.0),
    ],
    289: [
        (289, 1.275, 0.017, -0.01),
        (310, 1.296, 0.0, -0.015),
        (331, 1.335, -0.022, -0.011),
        (359, 1.33, 0.0, -0.023),
        (378, 1.29, 0.029, -0.037),
    ],
    379: [(379, 1.13, 0.0, 0.0), (402, 1.148, 0.0, -0.006), (433, 1.384, 0.01, -0.008)],
    433: [
        (433, 1.03, 0.0, 0.0),
        (449, 1.019, 0.0, -0.002),
        (473, 1.169, 0.0, 0.014),
        (490, 1.264, 0.0, 0.024),
        (576, 1.264, 0.0, 0.027),
    ],
}
roundCameras = {}
for marker in list(R.timeline_markers):
    if not marker.camera:
        continue
    base = marker.camera
    cam = base.copy()
    cam.data = base.data.copy()
    cam.name = base.name + "   /   ROUND"
    cam.data.name = cam.name
    roundCam.objects.link(cam)
    if cam.data.animation_data and cam.data.animation_data.action:
        cam.data.animation_data.action = cam.data.animation_data.action.copy()
    for f, zoom, sx, sy in cropping[marker.frame]:
        cam.data.sensor_width = 36.0 / zoom
        cam.data.shift_x = sx
        cam.data.shift_y = sy
        for p in ("sensor_width", "shift_x", "shift_y"):
            cam.data.keyframe_insert(data_path=p, frame=f)
    marker.camera = cam
    roundCameras[marker.frame] = cam
R.camera = roundCameras[1]
R.frame_set(1)
bpy.context.window.scene = R

key(inroll.data, "sensor_width", [(289, 36.0), (306, 38.9), (335, 40.6), (358, 38.72), (378, 36.0)])
key(inroll.data, "shift_y", [(289, 0.0), (305, -0.008), (328, -0.019), (347, -0.013), (371, 0.0)])
