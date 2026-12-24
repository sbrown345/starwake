def soundtrack(scene):
    seq = scene.sequence_editor_create()
    for index, path in enumerate(sorted((ROOT / "Audio").glob("0*.wav")), 1):
        strip = seq.strips.new_sound(path.stem, path.as_posix(), index, 1)
        strip.show_waveform = True
        strip.color_tag = f"COLOR_0{(5, 4, 1, 2)[index - 1]}"
        strip.select = False
        strip.volume = 1.0
        strip.sound.use_memory_cache = True
        if not strip.sound.packed_file:
            strip.sound.pack()
        if strip.duration != END:
            raise ValueError("Duration of " + path.name)
    if len(seq.strips) != 4:
        raise ValueError("Run Source/score.py before building the set")
    scene.sync_mode = "AUDIO_SYNC"
    scene.use_audio = True
    scene.use_audio_scrub = False
    scene.render.use_sequencer = True
    scene.render.use_overwrite = True
    scene["Mix"] = "Four 48 kHz stereo stems at unity. One thousand samples per frame."
    scene["Flight"] = "Track and racers are shared between cuts. SW–07 can be edited in Garage."
    scene["Optics"] = "Shared dolly and focus. Round has separate lens curves and compositor."
    scene["Rate"] = "48 fps    /    frames 1 to 576"
    scene.frame_set(1)


def workshop():
    garage = D.scenes.new("03    GARAGE    /    SW–07")
    garage.collection.children.link(hero)
    garage.world = D.worlds.new("Garage    /    light box")
    garage.world.node_tree.nodes["Background"].inputs[0].default_value = color("142339")
    garage.render.engine = "CYCLES"
    garage.render.fps = FPS
    garage.frame_start = 1
    garage.frame_end = 384
    garage.cycles.samples = 64
    garage.cycles.use_denoising = True
    garage.cycles.device = "GPU"
    garage.render.resolution_x = 2160
    garage.render.resolution_y = 2160
    garage.render.resolution_percentage = 100
    garage.render.image_settings.file_format = "PNG"
    garage.render.image_settings.color_depth = "16"
    garage.render.filepath = "//Renders/Garage_"
    garage.render.use_persistent_data = True
    garage.view_settings.view_transform = "AgX"
    garage.view_settings.look = "AgX - Medium High Contrast"
    garage.view_settings.exposure = -0.4
    garage["Assembly"] = "This is the linked SW–07 source. Edits to the master geometry update both cuts."
    rig = group("12   Garage    /    inspection turntable", garage.collection)
    light(rig, "Hangar    /    key", (-3.7, 2.6, 5.71), (0, 0, 0), 910, 5.54, "ffefe4", 1.41)
    light(rig, "Hangar    /    long strip", (3.6, -1.7, 4.67), (0, 0, 0), 1230, 1.1, "c1e9ff", 6.9)
    light(rig, "Hangar    /    edge", (-4.7, -4.9, 1.0), (0, 0, 0.1), 563, 4.67, "ff6a34", 0.483)
    light(rig, "Hangar    /    eye", (1.29, 5.31, 1.46), (0, 0, 0.24), 248, 4.66, "8dcbff", 1.51)
    floor = material("Hangar    /    graphite", "152336", 0.52, 0.34, 0.12)
    micro(floor, 8, 0.31, 0.43, 0.22, 0.0017)
    box(rig, "Hangar    /    infinity", (0, 0, -1.03), (55, 55, 0.23), floor, 0.06)
    for k, (ra, shade0) in enumerate(
        [(3.41, "0c5b7f"), (3.45, "063657"), (3.74, "365671"), (4.04, "263951"), (4.52, "102334")]
    ):
        trim = luminous("Garage    /    inlay " + str(k), shade0, 1.8)
        curve(
            rig,
            "Inspection    /    sweep",
            [(ra * sin(i * tau / 320), ra * cos(i * tau / 320), -0.912) for i in range(320)],
            0.005 if k else 0.011,
            trim,
            cyclic=True,
        )
    turn = null(rig, "Orbit    /    eight seconds")
    eye = put(
        rig, "Inspection    /    60 mm", D.cameras.new("Garage    /    optics"), (-7.71, 9.39, 4.64), turn
    )
    aim(eye, (0, -0.18, -0.07))
    eye.data.lens = 60
    eye.data.passepartout_alpha = 1.0
    garage.camera = eye
    key(turn, "rotation_euler", [(1, (0, 0, 0)), (385, (0, 0, tau))], True)
    for i, n in enumerate(("Nose", "Port", "Turbines", "Starboard")):
        garage.timeline_markers.new(n, frame=1 + 96 * i)
    garage.frame_set(1)
    return garage


def desk():
    D.workspaces["Animation"].sequencer_scene = R
    for part in D.objects:
        if part.name.startswith("Exhaust   /   "):
            part.display_type = "WIRE"
    note = D.texts.new("01    Start here    /    IGNITION")
    note.write("""S T A R W A K E    /    I G N I T I O N

12 seconds   •   48 fps   •   48 kHz stereo

Choose a scene at the top right.
01  Round      Full circle with an animated shutter during the pass.
02  Scope      Separate 16:9 camera lenses, 3840 × 2160.
03  Garage     Select and edit the original SW–07 components here.
               A separate eight-second inspection orbit is keyed.

Shift + Left Arrow goes to frame 1. Space plays with sound.
F12 renders a still with reflections, blur and the finish.
The solid viewport leaves out the lens finish and aperture.
Use Animation for audio. The lower editor opens on Round.
Its scene menu switches to Scope. Adjust a strip in the side
bar with N, or select and press H to mute. Home fits the mix.
The Dope Sheet in Layout shows the full span of the action.

CUT LIST     (inclusive, one-based)
001 – 072    Ignition         Turbine lights at the end of the windup
073 – 162    Release          Green at 109
163 – 216    The cloudway     Six vehicles above Eos
217 – 288    Slipstream       Low pass inside the closing aperture
289 – 378    Inversion        Camera boom and racer follow the helix
379 – 432    Daybreak         Ramp separates from the craft at 391.5
433 – 576    Podium           Lockup resolves over the turntable

EDIT POINTS
Flight > Grid > Velocity controls travel on the +Y axis in metres.
07 / Vermilion carries the bank and line relative to that parent.
Track > Inversion > Orbit is the single racing surface. The bands
and graphics live in two packed maps under the clearcoat.
Every cut has a travel empty and a focus target under Cameras.
Round lens shifts are under Reframes. The elliptical compositor
matte is called Bezel, with the overtake crop keyed under Shutter.
The two edits share scenery, vehicle meshes, actions and lights.
Use Save As before changing any of them. All textures and stems
are packed. The rendering engine is Cycles. No scripts are needed.
""")
    note.cursor_set(0)
    for screen in D.screens:
        for area in screen.areas:
            if screen.name == "Animation" and area.type == "DOPESHEET_EDITOR":
                with bpy.context.temp_override(window=bpy.context.window, screen=screen, area=area):
                    area.type = "SEQUENCE_EDITOR"
                area.spaces.active.view_type = "SEQUENCER"
                area.spaces.active.show_region_ui = False
            if area.type == "TEXT_EDITOR":
                area.spaces.active.text = note
                area.spaces.active.show_line_numbers = False
                area.spaces.active.show_word_wrap = True
            if screen.name == "Layout" and area.type == "DOPESHEET_EDITOR":
                window = next((region for region in area.regions if region.type == "WINDOW"), None)
                if window:
                    with bpy.context.temp_override(
                        window=bpy.context.window, screen=screen, area=area, region=window
                    ):
                        if bpy.ops.action.view_all.poll():
                            bpy.ops.action.view_all()
            if area.type != "VIEW_3D":
                continue
            space = area.spaces.active
            space.clip_start = 0.025
            space.clip_end = 4050
            space.region_3d.view_distance = 10
            if screen.name in ("Layout", "Animation", "Scripting", "Shading") and (
                screen.name != "Animation" or area.width < 700
            ):
                space.use_local_camera = False
                space.region_3d.view_perspective = "CAMERA"
                space.region_3d.view_camera_zoom = 16 if screen.name == "Layout" else 11.2
                space.overlay.show_overlays = False
                space.show_gizmo = False
            if screen.name in ("Layout", "Animation", "Modeling"):
                space.shading.type = "SOLID"
                space.shading.color_type = "MATERIAL"
                space.shading.light = "STUDIO"
                space.shading.show_cavity = True
                space.shading.cavity_type = "SCREEN"
                space.shading.show_specular_highlight = True
                space.shading.background_type = "WORLD"
    bpy.context.preferences.filepaths.save_version = 0


S.render.filepath = "//Renders/Scope_"
soundtrack(S)
soundtrack(R)
garage = workshop()
bpy.context.window.scene = R
R.frame_set(124)
desk()
for f in tuple(D.sounds) + tuple(im for im in D.images if im.source == "FILE"):
    if f.filepath and f.packed_file:
        f.filepath = "//" + ("Audio/" if isinstance(f, bpy.types.Sound) else "Source/") + Path(f.filepath).name
print(
    "PACK",
    len(D.sounds),
    "sounds",
    len(D.images),
    "images",
    len(D.objects),
    "objects",
    len(D.actions),
    "actions",
)
bpy.ops.wm.save_as_mainfile(filepath=str(OUT), compress=True, relative_remap=False)
