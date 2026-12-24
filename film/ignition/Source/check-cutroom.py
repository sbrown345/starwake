import json
import sys
import subprocess
from pathlib import Path

import bpy
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from reel import AUDIO, COUNT, CUTS, RATE


def rgb(file, index=0):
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
    editor.channels[6].mute = channel != 6
    editor.channels[7].mute = channel != 7
    scene.frame_set(frame)
    s = next(s for s in editor.strips if s.channel == channel and s.left_handle <= frame < s.right_handle)
    target = dest / f"{channel}-{frame:04d}.png"
    scene.render.filepath = str(target)
    bpy.ops.render.render(write_still=True)
    file = Path(bpy.path.abspath(s.filepath))
    source_frame = int(frame - s.content_start)
    pixels = rgb(target)
    original = rgb(file, source_frame)
    error = np.abs(pixels - original)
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
assert len(editor.strips) == 13
assert all(
    s.filepath.startswith("//") and Path(bpy.path.abspath(s.filepath)).is_file()
    for s in editor.strips
    if s.type == "MOVIE"
)
assert all(s.sound.packed_file and s.volume == 1.0 for s in editor.strips if s.type == "SOUND")
assert [editor.channels[i].mute for i in range(1, 8)] == [False] * 5 + [True] * 2
assert sorted((s.left_handle, s.right_handle) for s in editor.strips if s.channel == 5) == list(
    zip(CUTS, (*CUTS[1:], COUNT + 1))
)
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
assert mix.shape == (576000, 2) and np.array_equal(mix, samples(AUDIO))
result = dict(
    size=size, samplesPerChannel=len(mix), mixMatches=True, exportCodec=scene.render.ffmpeg.codec, pictures=[]
)
scene.render.image_settings.media_type = "IMAGE"
scene.render.image_settings.file_format = "PNG"
scene.render.image_settings.color_depth = "8"
scene.render.image_settings.compression = 5
scene.render.image_settings.color_mode = "RGB"
for channel, frames in [
    (5, [1, 72, 73, 124, 162, 163, 216, 217, 249, 288, 289, 378, 379, 432, 433, 510, 576]),
    (6, [201, 263, 295]),
    (7, [73, 124, 239, 324, 392, 432]),
]:
    for frame in frames:
        result["pictures"].append(still(frame, channel))
(dest / "edit.json").write_text(json.dumps(result, indent=2) + "\n")
print("VERIFIED", len(result["pictures"]), "frames and all", len(mix), "stereo samples")
