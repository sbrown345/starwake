import argparse
import csv
import json
import math
from pathlib import Path
from tempfile import TemporaryDirectory

from reel import BASE, COUNT, RATE, ffmpeg
from screening import inline


def curve(folder):
    summary = json.loads((folder / "measure.json").read_text())
    with (folder / "motion.csv").open() as fp:
        poses = list(csv.DictReader(fp))
    a, b = summary["sameRace"]["frames"]
    axis = [[float(row["aim" + name]) for name in "XYZ"] for row in poses[a - 1 : b]]
    degrees = []
    for u, v in zip(axis, axis[1:]):
        angle = math.degrees(2 * math.asin(math.dist(u, v) / 2))
        degrees.append(angle)
    total = summary["sameRace"]["panTiltDeg"]
    assert abs(sum(degrees) - total) < 0.01
    points = [[a - 1, 0]]
    for i, d in enumerate(degrees):
        points.append([a + i, round(points[-1][1] + d, 5)])
    assert points[-1][0] == b - 1
    return dict(frames=[a, b], total=round(total), points=points)


def main():
    args = argparse.ArgumentParser(description="Compare camera motion at the same elapsed time.")
    args.add_argument("original", type=Path)
    args.add_argument("film", type=Path)
    args.add_argument("dest", type=Path)
    opt = args.parse_args()
    before = curve(BASE / "Proof/Original")
    after = curve(BASE / "Proof")
    with TemporaryDirectory(prefix="pursuit-review-") as folder:
        movie = Path(folder) / "comparison.mp4"
        poster = movie.with_suffix(".png")
        ffmpeg(
            "-threads",
            4,
            "-i",
            opt.original,
            "-threads",
            4,
            "-i",
            opt.film,
            "-filter_complex_threads",
            4,
            "-filter_complex",
            "[0:v]tpad=stop_mode=add:stop_duration=4.5[old];[old][1:v]hstack=inputs=2[v]",
            "-map",
            "[v]",
            "-an",
            "-frames:v",
            COUNT,
            "-r",
            RATE,
            "-c:v",
            "libx264",
            "-profile:v",
            "high",
            "-preset",
            "medium",
            "-pix_fmt",
            "yuv420p",
            "-crf",
            "17",
            "-threads",
            "6",
            "-g",
            48,
            "-colorspace",
            "bt709",
            "-color_primaries",
            "bt709",
            "-color_trc",
            "iec61966-2-1",
            "-movflags",
            "+faststart",
            movie,
        )
        ffmpeg("-i", movie, "-frames:v", 1, poster)
        template = Path(__file__).with_suffix(".html").read_text()
        page = (
            template.replace("__CURVES__", json.dumps([before, after], separators=(",", ":")))
            .replace("__MOVIE__", inline(movie, "video/mp4"))
            .replace("__POSTER__", inline(poster, "image/png"))
        )
        opt.dest.write_text(page)
        print("Comparison", opt.dest, len(page), flush=True)


if __name__ == "__main__":
    main()
