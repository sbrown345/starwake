S.name = "02    PURSUIT    /    Scope    •    4K"
R = S.copy()
R.name = "01    PURSUIT    /    Round    •    2160"
R.render.resolution_x = R.render.resolution_y = 2160
R.render.filepath = "//Renders/Pursuit_"
wide = camera.copy()
wide.data = camera.data.copy()
wide.data.sensor_width = 53.5
wide.name = "02    Pursuit    /    scope"
wide.data.name = wide.name
cameras.objects.link(wide)
S.camera = wide
R.camera = camera
R.compositor_effects[0].node_group = S.compositor_effects[0].node_group.copy()
for scene in (R, S):
    t = scene.compositor_effects[0].node_group
    t.name = "Finish    /    " + scene.name.split("/")[1].strip()
    for n in t.nodes:
        if n.type == "R_LAYERS":
            n.scene = scene
        if n.type == "GROUP_OUTPUT":
            out = n
    source = out.inputs[0].links[0].from_socket
    out.location = (1100, 0)
    fade = node(t, "ShaderNodeMix", 368, 0, "Dissolve    /    last light")
    fade.data_type = "RGBA"
    fade.inputs[6].default_value = (0, 0, 0, 1)
    key(
        fade.inputs[0],
        "default_value",
        [(1, 1), (739, 1), (753, 0.804), (766, 0.39), (778, 0.062), (786, 0.004), (792, 0.0)],
    )
    con(t, source, fade.inputs[7])
    source = fade.outputs[2]
    if scene == R:
        gate = node(t, "CompositorNodeEllipseMask", 156, 465, "Bezel    /    1:1")
        gate.inputs["Size"].default_value = (1, 1)
        aa = node(t, "CompositorNodeAntiAliasing", 427, 391, "Bezel    /    antialias")
        con(t, gate.outputs[0], aa.inputs[0])
        edge = node(t, "ShaderNodeMix", 791, 44, "Bezel    /    bypass for full square")
        edge.data_type = "RGBA"
        edge.inputs[6].default_value = (0, 0, 0, 1)
        con(t, aa.outputs[0], edge.inputs[0])
        con(t, source, edge.inputs[7])
        source = edge.outputs[2]
    con(t, source, out.inputs[0])
bpy.context.window.scene = R
