import argparse
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

from reel import AUDIO, BASE, COUNT, TARGETS, ffmpeg, frames

PLAYER = BASE / "Watch" / "Player"
AUDIO_ASSET = PLAYER / "resources/audio/Ignition.ogg"
DRAW = PLAYER / "resources/drawables"
LAYER_RATE = 25
DEVICE = "fenix9pro51mm"


def compile_layer(src, sdk):
    java = os.getenv("JAVA_TOOL_OPTIONS", "")
    opt = {**os.environ, "JAVA_TOOL_OPTIONS": java + " -Xmx6g -XX:ActiveProcessorCount=5"}
    with tempfile.TemporaryDirectory(prefix="ignition-") as tmp:
        temp = Path(tmp)
        yuv = temp / "Ignition.yuv"
        from palette import layer_video

        layer_video(src, yuv, LAYER_RATE)
        command = [
            "bash",
            str(sdk / "bin/monkeym"),
            "-v",
            "Ignition.yuv",
            "-d",
            DEVICE,
            "-e",
            "Film",
            "-o",
            "media",
            "-f",
            str(LAYER_RATE),
            "-p",
            "7",
            "-q",
            "3",
            "-c",
            "6",
            "-s",
            "3",
            "-w",
        ]
        subprocess.run(command, cwd=temp, env=opt, check=True)
        media = temp / "media"
        encoded = next(media.glob("*.mm"))
        with encoded.open("rb") as file:
            header = file.read(20)
        assert int.from_bytes(header[4:8], "little") == LAYER_RATE * 12
        assert int.from_bytes(header[8:10], "little") == 466 and int.from_bytes(header[10:12], "little") == 466
        assert int.from_bytes(header[16:18], "little") == 1000 // LAYER_RATE
        target = PLAYER / "baked"
        target.mkdir(exist_ok=True)
        for p in media.iterdir():
            if p.suffix in (".mm", ".xml", ".mmm"):
                shutil.copyfile(p, target / p.name)
        print("Native film", encoded.stat().st_size, "bytes")


def common(src):
    AUDIO_ASSET.parent.mkdir(exist_ok=True, parents=True)
    DRAW.mkdir(exist_ok=True, parents=True)
    ffmpeg(
        "-i",
        AUDIO,
        "-af",
        "pan=mono|c0=.5*c0+.5*c1,highpass=f=67,volume=-1.6dB",
        "-ar",
        48000,
        "-c:a",
        "libopus",
        "-b:a",
        "128k",
        "-application",
        "audio",
        "-vbr",
        "on",
        "-compression_level",
        10,
        AUDIO_ASSET,
    )
    shutil.copyfile(src / "0510.png", DRAW / "Poster.png")
    ffmpeg(
        "-i",
        src / "0001.png",
        "-vf",
        "scale=65:65:flags=lanczos+accurate_rnd,format=rgb24",
        "-frames:v",
        1,
        "-update",
        1,
        DRAW / "launcher_icon.png",
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("input", type=Path)
    parser.add_argument("--layer", action="store_true")
    parser.add_argument("--sdk", type=Path)
    options = parser.parse_args()
    source = options.input.resolve()
    list(frames(source, TARGETS["watch"], 1, COUNT))
    if (source / "0577.png").is_file():
        raise SystemExit("Remove extra frames after 576")
    common(source)
    if options.layer:
        sdk = options.sdk or Path((Path.home() / ".Garmin/ConnectIQ/current-sdk.cfg").read_text().strip())
        compile_layer(source, sdk)
    else:
        subprocess.run([sys.executable, str(BASE / "Source/sequence.py"), str(source)], check=True)
