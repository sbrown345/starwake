import argparse
import os
import shutil
import struct
import subprocess
import tempfile
from pathlib import Path

from palette import layer_video, sample_frames
from reel import AUDIO, BASE, COUNT, TARGETS, ffmpeg, frames

DEVICE = "fenix9pro51mm"
MEDIA = BASE / "Watch" / "ConnectIQ"
MIX = "pan=mono|c0=.5*c0+.5*c1,highpass=f=67,volume=-1.6dB"


def soundtrack(folder):
    ffmpeg(
        "-i",
        AUDIO,
        "-af",
        MIX,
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
        "-fflags",
        "+bitexact",
        "-flags:a",
        "+bitexact",
        folder / "Pursuit.ogg",
    )
    (folder / "score.xml").write_text(
        '<resources>\n    <audios>\n        <audio id="PursuitMix" filename="Pursuit.ogg"/>\n'
        "    </audios>\n</resources>\n"
    )


def motion(src, dest, rate, sdk):
    samples = sample_frames(rate)
    with tempfile.TemporaryDirectory(prefix="pursuit-") as tmp:
        folder = Path(tmp)
        video = folder / "Pursuit.yuv"
        layer_video(src, video, rate)
        env = dict(os.environ)
        env["JAVA_TOOL_OPTIONS"] = env.get("JAVA_TOOL_OPTIONS", "") + " -Xmx6g -XX:ActiveProcessorCount=5"
        command = [
            "bash",
            str(sdk / "bin/monkeym"),
            "-v",
            video.name,
            "-d",
            DEVICE,
            "-e",
            "PursuitIntro",
            "-o",
            "media",
            "-f",
            str(rate),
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
        subprocess.run(command, cwd=folder, env=env, check=True)
        media = folder / "media"
        (encoded,) = media.glob("*.mm")
        with encoded.open("rb") as file:
            header = file.read(20)
        if struct.unpack_from("<IHH", header, 4) != (len(samples), *TARGETS["watch"]):
            raise ValueError("Unexpected frame count or size")
        if struct.unpack_from("<H", header, 16)[0] != 1000 // rate:
            raise ValueError("Unexpected frame duration")
        manifest = media / "Pursuit.mmm"
        manifest.write_text(manifest.read_text().replace(str(video), video.name))
        dest.mkdir(parents=True, exist_ok=True)
        for path in [manifest, media / "Pursuit.xml", encoded]:
            shutil.copyfile(path, dest / path.name)
        print(len(samples), "frames", rate, "fps", encoded.stat().st_size, "bytes")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("frames", type=Path)
    parser.add_argument("--output", type=Path, default=MEDIA)
    parser.add_argument("--rate", type=int, choices=[10, 20, 30, 40], default=40)
    parser.add_argument("--sdk", type=Path)
    args = parser.parse_args()
    src = args.frames.resolve()
    list(frames(src, TARGETS["watch"], 1, COUNT))
    cfg = Path.home() / ".Garmin/ConnectIQ/current-sdk.cfg"
    motion(src, args.output, args.rate, args.sdk or Path(cfg.read_text().strip()))
    soundtrack(args.output)
