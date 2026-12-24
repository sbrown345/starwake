import argparse
import json
import subprocess
from fractions import Fraction
from pathlib import Path

from reel import (
    audio_codec,
    ffmpeg,
    RATE,
    TITLE,
    timecode,
    AUDIO,
    BASE,
    COUNT,
    DISPLAY,
    LINEAR,
    NAMES,
    OPEN_GATE,
    TARGETS,
    encode,
    frames,
    native,
    master,
    collect,
)


def circle(source, target):
    n = source[1]
    w, h = target
    assert source[0] >= n and w == h
    edge = "clip(H/2+0.5-hypot(X+0.5-W/2,Y+0.5-H/2),0,1)"
    aperture = ":".join(f"{ch}='{edge}'" for ch in "rgb")
    form = "format=gbrp16le" if w >= 2000 else "format=gbrp,format=rgb24"
    return (
        f"crop={n}:{n},setsar=1,{LINEAR}[plate];"
        f"nullsrc=s={n}x{n}:r=48:d=0.012,format=gbrpf32le,geq={aperture}[iris];"
        f"[plate][iris]blend=all_mode=multiply,zscale=w={w}:h={h}:filter=spline36,{DISPLAY},{form},setsar=1"
    )


MASTER_TYPES = ("master", "open")


def profile_of(aspect):
    return "round" if aspect == "master" else aspect


def filename(aspect):
    return "Pursuit-" + NAMES[profile_of(aspect)] + (".mov" if aspect in MASTER_TYPES else ".mp4")


def probe(path, aspect, count):
    stream = json.loads(
        subprocess.check_output(
            ["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_streams", "-of", "json", str(path)]
        )
    )["streams"][0]
    size = TARGETS[profile_of(aspect)]
    assert (stream["width"], stream["height"]) == size
    assert stream["start_pts"] == 0
    assert int(stream["nb_frames"]) == count
    assert Fraction(stream["time_base"]) * stream["duration_ts"] == Fraction(count, RATE)
    return stream


def make_part(source, dest, first, last, aspect):
    list(frames(source, OPEN_GATE, first, last))
    dest.mkdir(parents=True, exist_ok=True)
    if aspect == "watch":
        size = TARGETS[aspect]
        native(source, dest, first, last, OPEN_GATE, circle(OPEN_GATE, size))
        return
    profile = profile_of(aspect)
    size = TARGETS[profile]
    transform = circle(OPEN_GATE, size) if profile == "round" else f"crop={size[0]}:{size[1]},setsar=1"
    path = dest / filename(aspect)
    encode(source, path, profile, size, first, last, AUDIO, transform + ",")
    probe(path, aspect, last - first + 1)


def join_parts(parts, dest, aspect, last=COUNT):
    dest.mkdir(parents=True, exist_ok=True)
    entries = ["ffconcat version 1.0"]
    start = 1
    for section in sorted(parts.glob("????-????")):
        first, end = map(int, section.name.split("-"))
        if first != start or end < first or end > last:
            raise ValueError(f"Expected an uninterrupted sequence starting at {start}")
        file = section / filename(aspect)
        probe(file, aspect, end - first + 1)
        entries.extend([f"file {section.name}/{file.name}", f"duration {(end - first + 1) / RATE:.9f}"])
        start = end + 1
    if start != last + 1:
        raise ValueError(f"Missing frames {start} to {last}")
    order = parts / f"{aspect}.ffconcat"
    order.write_text("\n".join(entries) + "\n")
    path = dest / filename(aspect)
    tmp = path.with_stem("." + path.stem)
    pro = aspect in MASTER_TYPES
    ffmpeg(
        "-copyts",
        "-f",
        "concat",
        "-safe",
        1,
        "-i",
        order,
        "-i",
        AUDIO,
        "-map",
        "0:v",
        "-map",
        "1:a",
        "-c:v",
        "copy",
        "-af",
        f"atrim=end_sample={last * 1000},asetpts=PTS-STARTPTS",
        *audio_codec(pro),
        "-video_track_timescale",
        12288,
        "-ar",
        48000,
        *(["-timecode", timecode(1), "-movflags", "+write_colr"] if pro else ["-movflags", "+faststart"]),
        "-metadata",
        "title=" + TITLE + " / " + NAMES[profile_of(aspect)],
        "-metadata",
        "artist=Starwake",
        tmp,
    )
    probe(tmp, aspect, last)
    tmp.replace(path)
    print(path, path.stat().st_size)


def press():
    parser = argparse.ArgumentParser(description="Print the two framings from the open-gate render.")
    parser.add_argument("source", type=Path)
    parser.add_argument("scratch", type=Path)
    parser.add_argument("formats", nargs="+", choices=["watch", "scope", "round", *MASTER_TYPES])
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--frames", nargs=2, metavar=("FIRST", "LAST"), type=int)
    mode.add_argument("--assemble", action="store_true")
    args = parser.parse_args()
    first, last = args.frames or (1, COUNT)
    if not 1 <= first <= last <= COUNT:
        parser.error("Frame range is out of bounds")
    for aspect in args.formats:
        output = BASE / ("Masters" if aspect in MASTER_TYPES else "Film")
        pieces = args.scratch / "parts"
        pixels = args.scratch / "pixels"
        if not args.assemble:
            dest = (
                pixels
                if aspect == "watch"
                else (pieces / f"{first:04d}-{last:04d}" if args.frames else output)
            )
            make_part(args.source, dest, first, last, aspect)
        if args.frames:
            continue
        if aspect == "watch":
            master(pixels, "watch")
            collect(pixels)
        elif args.assemble:
            join_parts(pieces, output, aspect)


if __name__ == "__main__":
    press()
