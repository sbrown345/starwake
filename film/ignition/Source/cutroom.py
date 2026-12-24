import argparse
import sys
from pathlib import Path

import bpy

sys.path.insert(0, str(Path(__file__).resolve().parent))
from reel import BASE, COUNT, CUTS, INSERTS, RATE, TARGETS

parser = argparse.ArgumentParser(
    description="Assemble a picture edit and the four stems in Blender's Video Editing template."
)
parser.add_argument("output", type=Path)
parser.add_argument("--masters", action="store_true")
cfg = parser.parse_args(sys.argv[sys.argv.index("--") + 1 :])
dest = cfg.output.resolve()
if dest.suffix.lower() != ".blend" or dest.exists():
    parser.error("Choose a new .blend filename")
if bpy.context.workspace.name != "Video Editing":
    parser.error("Start Blender with --app-template Video_Editing")
scene = bpy.context.scene
editor = scene.sequence_editor_create()
if len(editor.strips):
    parser.error("Use an empty edit")
disk = BASE / ("Masters" if cfg.masters else "Film")
kind = "round" if cfg.masters else "watch"
scene.name = "IGNITION    /    " + ("Online    •    2160" if cfg.masters else "Watch    •    466")
scene.frame_start = 1
scene.frame_end = COUNT
scene.sync_mode = "AUDIO_SYNC"
scene.view_settings.view_transform = "Standard"
scene.view_settings.look = "None"
scene.sequencer_colorspace_settings.name = "sRGB"
scene.render.fps = RATE
scene.render.fps_base = 1
scene.render.pixel_aspect_x = scene.render.pixel_aspect_y = 1
scene.render.resolution_x, scene.render.resolution_y = TARGETS[kind]
scene.render.resolution_percentage = 100
scene.render.use_sequencer = True
scene.render.use_compositing = False
scene.render.dither_intensity = 0
scene.render.filepath = "//Renders/" + ("Ignition-Master" if cfg.masters else "Ignition-Watch")
scene.render.image_settings.media_type = "VIDEO"
scene.render.image_settings.file_format = "FFMPEG"
codec = scene.render.ffmpeg
codec.audio_mixrate = 48000
codec.audio_channels = "STEREO"
if cfg.masters:
    codec.format = "QUICKTIME"
    codec.codec = "PRORES"
    codec.ffmpeg_prores_profile = "4444"
    codec.audio_codec = "PCM"
    scene.render.image_settings.color_depth = "10"
else:
    codec.format = "MPEG4"
    codec.codec = "H264"
    codec.constant_rate_factor = "PERC_LOSSLESS"
    codec.ffmpeg_preset = "BEST"
    codec.audio_codec = "AAC"
    codec.audio_bitrate = 384


def relative(path):
    return bpy.path.relpath(str(path), start=str(dest.parent))


def add(name, clip, lane, color, left, right, begin=1):
    file = disk / clip
    if not file.is_file():
        raise FileNotFoundError(file)
    strip = editor.strips.new_movie(name, str(file), lane, begin)
    assert strip.fps == RATE and strip.content_end >= right
    strip.left_handle = left
    strip.right_handle = right
    strip.blend_type = "REPLACE"
    strip.color_tag = "COLOR_0" + str(color)
    strip.select = False
    strip.filepath = relative(file)
    assert strip.channel == lane and strip.left_handle == left and strip.right_handle == right
    return strip


shots = ["Ignition", "Release", "Cloudway", "Slipstream", "Inversion", "Daybreak", "Starwake"]
base = "Ignition-Round.mov" if cfg.masters else "Ignition-466.mp4"
for i, (first, end, name) in enumerate(zip(CUTS, (*CUTS[1:], COUNT + 1), shots), 1):
    scene.timeline_markers.new(name, frame=first)
    add(f"{i:02d}    {name}", base, 5, 5 if i % 2 else 6, first, end)
for view, (name, start, last, _, _) in INSERTS.items():
    full = view == "full-circle"
    title = "Open pass" if full else "Follow SW–07    /    one take"
    lane = 6 if full else 7
    movie = f"Ignition-{name}.mov" if cfg.masters else f"Ignition-{view.capitalize()}.mp4"
    add(title, movie, lane, 3 if full else 7, start, last + 1, start if cfg.masters else 1)
    editor.channels[lane].mute = True
for index, file in enumerate(sorted((BASE / "Audio").glob("0*.wav")), 1):
    sound = editor.strips.new_sound(file.stem, str(file), index, 1)
    sound.show_waveform = True
    sound.color_tag = f"COLOR_0{(4, 3, 1, 2)[index - 1]}"
    sound.volume = 1
    sound.select = False
    sound.sound.use_memory_cache = True
    sound.sound.pack()
    sound.sound.filepath = relative(file)
    assert sound.duration == COUNT and sound.channel == index
for index, title in enumerate(
    ["Score", "Drums", "Turbines", "Air + metal", "Main cut", "Full circle", "Chase"], 1
):
    editor.channels[index].name = title
assert len(editor.strips) == 13
scene.frame_set(124)
bpy.context.workspace.sequencer_scene = scene

guide = bpy.data.texts.new("IGNITION    /    Cut sheet")
guide.write("""S T A R W A K E
GRAND PRIX    /    IGNITION

12 seconds    •    48 fps

Shift + Left   Rewind
Space          Play
Left / Right   Step
Home           Fit timeline

CAMERA
Tick a channel on the left.
The highest picture wins.

7    Continuous chase
6    Full circle pass
5    Main cut

MIX
Select a strip and press N
to change its level.

Ctrl + F12     Export
Keep the media beside
this project.
""")
guide.cursor_set(0)
for area in bpy.context.screen.areas:
    if area.type == "FILE_BROWSER":
        area.type = "TEXT_EDITOR"
        panel = area.spaces.active
        panel.text = guide
        panel.show_syntax_highlight = False
        panel.show_word_wrap = True
        panel.show_line_numbers = False
        panel.show_line_highlight = False
        panel.font_size = 13
        panel.show_region_ui = False
    elif area.type == "SEQUENCE_EDITOR":
        panel = area.spaces.active
        panel.show_region_ui = False
        panel.show_gizmo = False
        if panel.view_type == "PREVIEW":
            panel.show_region_toolbar = False
        if panel.view_type == "SEQUENCER":
            panel.show_region_channels = True
            panel.show_region_toolbar = False
            panel.show_markers = True
            panel.show_seconds = False
            panel.timeline_overlay.show_thumbnails = False
            panel.timeline_overlay.show_strip_name = True
            panel.timeline_overlay.show_strip_duration = False
            panel.timeline_overlay.show_strip_source = False
            region = next(r for r in area.regions if r.type == "WINDOW")
            with bpy.context.temp_override(window=bpy.context.window, area=area, region=region):
                if bpy.ops.sequencer.view_all.poll():
                    bpy.ops.sequencer.view_all()
    elif area.type == "PROPERTIES":
        area.spaces.active.context = "OUTPUT"
dest.parent.mkdir(parents=True, exist_ok=True)
bpy.ops.wm.save_as_mainfile(filepath=str(dest), compress=True, relative_remap=False)
