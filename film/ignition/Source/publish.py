import argparse
import os
import shutil
import subprocess
import tempfile
from pathlib import Path

from reel import BASE, COUNT, TARGETS, encode, frames, native


def publish():
    parser = argparse.ArgumentParser(
        description="Render a copy of Ignition with your current Blender edit and audio strip levels."
    )
    parser.add_argument("project", type=Path)
    parser.add_argument("movie", type=Path, help="A new .mp4 or .mov file")
    parser.add_argument("--format", choices=tuple(TARGETS), default="watch")
    parser.add_argument("--draft", action="store_true", help="Use 8 samples at 466 square or 960 × 540")
    parser.add_argument("--frames", type=int, nargs=2, default=[1, COUNT], metavar=("FIRST", "LAST"))
    parser.add_argument(
        "--timeline", action="store_true", help="Print the saved Blender video edit at native resolution"
    )
    parser.add_argument("--open", action="store_true", help="Keep the entire circle through the pass")
    parser.add_argument("--scratch", type=Path, help="Temporary render location on a drive with free space")
    opt = parser.parse_args()
    first, last = opt.frames
    if not 1 <= first <= last <= COUNT:
        parser.error("Use a range from 1 to 576 inclusive")
    if not opt.project.is_file():
        parser.error("Choose a saved Blender file")
    if opt.movie.suffix.lower() not in (".mp4", ".mov"):
        parser.error("Use .mp4 or .mov")
    if opt.movie.exists() or opt.movie.with_stem("." + opt.movie.stem).exists():
        parser.error("Pick an unused filename")
    if opt.format == "scope" and opt.open:
        parser.error("The moving matte is only in the round scene")
    blender = os.getenv("BLENDER", "blender")
    for exe in (blender, "ffmpeg"):
        if not shutil.which(exe):
            parser.error("Could not find " + exe)
    aspect = opt.format
    if opt.timeline:
        if opt.draft or opt.open:
            parser.error("The timeline already sets the picture size and framing")
        size = TARGETS[aspect]
    elif opt.draft:
        size = (960, 540) if aspect == "scope" else TARGETS["watch"]
    else:
        size = TARGETS["scope" if aspect == "scope" else "round"]
    samples = 8 if opt.draft else 80
    movie = opt.movie.resolve()
    movie.parent.mkdir(parents=True, exist_ok=True)
    if opt.scratch:
        opt.scratch.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="ignition-render-", dir=opt.scratch) as temp:
        root = Path(temp).resolve()
        src = root / "images"
        sound = root / "mix.wav"
        required = size[0] * size[1] * (3 if opt.draft else 6) * (last - first + 1) + 100_000_000
        if shutil.disk_usage(root).free < required:
            parser.error(f"Pick a --scratch folder with at least {required / 1e9:.2f} GB free for images")
        env = dict(os.environ)
        for name in ("OPEN_GATE", "FULL_FRAME", "RESUME", "IGNITION_TIMELINE"):
            env.pop(name, None)
        env["IGNITION_WAV"] = str(sound)
        if opt.timeline:
            env["IGNITION_TIMELINE"] = "1"
        if opt.open:
            env["OPEN_GATE"] = "1"
        command = [
            blender,
            "-b",
            str(opt.project.resolve()),
            "--python-exit-code",
            "1",
            "-P",
            str(BASE / "Source" / "render.py"),
            "--",
            str(src),
            "%dx%d" % size,
            str(samples),
            f"{first}:{last}",
        ]
        subprocess.run(command, env=env, check=True)
        list(frames(src, size, first, last))
        if aspect == "watch" and not opt.draft and not opt.timeline:
            native(src, root / "pixels", first, last)
            src = root / "pixels"
            size = TARGETS["watch"]
        encode(src, movie, aspect, size, first, last, sound)


if __name__ == "__main__":
    publish()
