import argparse
import json
from base64 import b64encode
from pathlib import Path
from tempfile import TemporaryDirectory

from reel import AUDIO, BASE, COUNT, CUTS, RATE, TARGETS, ffmpeg, frames, picture_filter


def inline(file, kind):
    return "data:" + kind + ";base64," + b64encode(file.read_bytes()).decode("ascii")


def pair(first, second, movie):
    if first.is_dir() != second.is_dir():
        raise ValueError("Use two 466-pixel MP4 files or two RGB frame folders")
    stack = "[0:v][1:v]hstack=inputs=2:shortest=1"
    inputs = []
    if first.is_dir():
        for bank in [first, second]:
            list(frames(bank, TARGETS["watch"], 1, COUNT))
            inputs.extend(["-threads", 3, "-framerate", RATE, "-start_number", 1, "-i", bank / "%04d.png"])
        inputs.extend(["-i", AUDIO])
        stack += "," + picture_filter(TARGETS["watch"]) + ",format=yuv420p"
        sound = [
            "-map",
            "2:a:0",
            "-c:a",
            "aac",
            "-b:a",
            "512k",
            "-aac_coder",
            "fast",
            "-aac_pns",
            0,
            "-aac_is",
            0,
        ]
    else:
        inputs = ["-i", first, "-i", second]
        sound = ["-map", "0:a:0", "-c:a", "copy"]
    ffmpeg(
        *inputs,
        "-filter_complex_threads",
        4,
        "-filter_complex",
        stack + "[views]",
        "-map",
        "[views]",
        *sound,
        "-t",
        "12",
        "-c:v",
        "libx264",
        "-threads",
        6,
        "-profile:v",
        "high",
        "-preset",
        "slow",
        "-tune",
        "film",
        "-crf",
        15,
        "-g",
        48,
        "-keyint_min",
        1,
        "-force_key_frames",
        ",".join(f"{(f - 1) / RATE:.8f}" for f in CUTS),
        "-color_primaries",
        "bt709",
        "-color_trc",
        "iec61966-2-1",
        "-colorspace",
        "bt709",
        "-color_range",
        "tv",
        "-movflags",
        "+faststart",
        movie,
    )


def screen():
    parser = argparse.ArgumentParser(description="Package an offline screening of the full-circle film.")
    parser.add_argument("film", type=Path)
    parser.add_argument("poster", type=Path)
    parser.add_argument("dest", type=Path)
    parser.add_argument("--chase", type=Path, help="Add the continuous camera on the same timeline")
    opt = parser.parse_args()
    shutter = json.loads((BASE / "Source/shutter.json").read_text())
    assert len(shutter["inset"]) == 95 and shutter["first"] == 201
    template = (BASE / "Source/screening.html").read_text().replace("__IRIS__", json.dumps(shutter))
    with TemporaryDirectory(prefix="ignition-pair-") as folder:
        file = opt.film
        if opt.chase:
            file = Path(folder) / "both.mp4"
            pair(opt.film, opt.chase, file)
        body = (
            template.replace("__POSTER__", inline(opt.poster, "image/png"))
            .replace("__HAS_CHASE__", json.dumps(bool(opt.chase)))
            .replace("__FILM__", inline(file, "video/mp4"))
        )
        opt.dest.parent.mkdir(parents=True, exist_ok=True)
        opt.dest.write_text(body)


if __name__ == "__main__":
    screen()
