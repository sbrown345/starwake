import json
import sys
import subprocess
from pathlib import Path

import bpy
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from reel import AUDIO, COUNT, CUES, RATE


def rgb(file, index=0, reframe=False):
    t = max(0, (index - 0.1) / RATE)
    pixels = subprocess.check_output(
        [
            "ffmpeg",
            "-nostdin",
            "-loglevel",
            "error",
            "-filter_threads",
            "2",
            "-threads",
            "3",
            "-ss",
            f"{t:.8f}",
            "-i",
            str(file),
            "-map",
            "0:v:0",
            "-frames:v",
            "1",
            *(["-vf", f"crop=2584:2584,scale={size}:{size}:flags=bicubic"] if reframe else []),
            "-pix_fmt",
            "rgb24",
            "-f",
            "rawvideo",
            "-",
        ]
    )
    return np.frombuffer(pixels, dtype=np.uint8).astype(np.int16).reshape(size, size, 3)


def samples(file):
    pcm = subprocess.check_output(
        ["ffmpeg", "-nostdin", "-loglevel", "error", "-i", str(file), "-map", "0:a:0", "-f", "f32le", "-"]
    )
    return np.frombuffer(pcm, dtype="<f4").reshape(-1, 2)[: COUNT * 1000]


def still(frame, channel):
    scene.frame_set(frame)
    s = next(s for s in editor.strips if s.channel == channel and s.left_handle <= frame < s.right_handle)
    target = dest / f"{channel}-{frame:04d}.png"
    scene.render.filepath = str(target)
    bpy.ops.render.render(write_still=True)
    file = Path(bpy.path.abspath(s.filepath))
    source_frame = int(frame - s.content_start)
    pixels = rgb(target)
    original = rgb(file, source_frame, online)
    error = np.abs(pixels - original)
    if online:
        assert pixels[outside].max() <= 2
        error = error[inside]
    average = float(error.mean())
    print("SHOT", channel, frame, file.name, source_frame + 1, round(average, 4), flush=True)
    assert average < 5 and pixels.max() > 32
    return dict(
        channel=channel,
        frame=frame,
        source=file.name,
        sourceFrame=source_frame + 1,
        meanCodeError=round(average, 4),
    )


scene = bpy.context.scene
dest = Path(sys.argv[sys.argv.index("--") + 1])
dest.mkdir(exist_ok=True, parents=True)
editor = scene.sequence_editor
size = scene.render.resolution_x
assert size in (466, 2160) and size == scene.render.resolution_y
assert scene.frame_start == 1 and scene.frame_end == COUNT and scene.render.fps == RATE
online = size == 2160
assert len(editor.strips) == (6 if online else 5)
if online:
    m = next(o for o in editor.strips if o.type == "IMAGE")
    assert (Path(bpy.path.abspath(m.directory)) / m.elements[0].filename).is_file()
    assert editor.channels[6].lock and not editor.channels[6].mute and m.duration == COUNT
    pos = np.arange(size, dtype=np.float32) + 0.5 - size / 2
    radius = np.hypot(pos[:, None], pos)
    inside = radius < size / 2 - 2
    outside = radius > size / 2 + 2
assert all(
    s.filepath.startswith("//") and Path(bpy.path.abspath(s.filepath)).is_file()
    for s in editor.strips
    if s.type == "MOVIE"
)
assert all(s.sound.packed_file and s.volume == 1.0 for s in editor.strips if s.type == "SOUND")
assert [editor.channels[i].mute for i in range(1, 6)] == [False] * 5
assert [(s.left_handle, s.right_handle) for s in editor.strips if s.channel == 5] == [(1, COUNT + 1)]
assert sorted(marker.frame for marker in scene.timeline_markers) == list(CUES)
scene.frame_set(1)
sound = dest / "timeline.wav"
assert bpy.ops.sound.mixdown(
    filepath=str(sound.resolve()),
    check_existing=False,
    container="WAV",
    codec="PCM",
    format="F32",
    mixrate=48000,
    accuracy=1024,
    channels="STEREO",
) == {"FINISHED"}
mix = samples(sound)
assert mix.shape == (COUNT * 1000, 2) and np.array_equal(mix, samples(AUDIO))
result = dict(
    size=size, samplesPerChannel=len(mix), mixMatches=True, exportCodec=scene.render.ffmpeg.codec, pictures=[]
)
scene.render.image_settings.media_type = "IMAGE"
scene.render.image_settings.file_format = "PNG"
scene.render.image_settings.color_depth = "8"
scene.render.image_settings.compression = 5
scene.render.image_settings.color_mode = "RGB"
for frame in CUES:
    result["pictures"].append(still(frame, 5))
(dest / "edit.json").write_text(json.dumps(result, indent=2) + "\n")
print("VERIFIED", len(result["pictures"]), "frames and all", len(mix), "stereo samples")
