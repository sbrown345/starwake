import argparse
import json
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np

from motion import BURN, MOUTH, PUNCH, TUBE_R
from reel import AUDIO, BASE, COUNT, RATE, ffmpeg
from screening import inline

START = 121
STOP = 288
STUDY = slice(START - 1, STOP)


def path(folder):
    return np.loadtxt(folder / "motion.csv", delimiter=",", skiprows=1)


def speed(motion):
    velocity = np.gradient(motion[:, 1:4], 1 / RATE, axis=0)
    return 3.6 * np.linalg.norm(velocity, axis=1)


def diameter(motion):
    eye = motion[:, 1:4] + motion[:, 4:7]
    forward = motion[:, 7:10]
    right = np.cross(forward, [0, 0, 1])
    right /= np.linalg.norm(right, axis=1)[:, None]

    def coordinate(sign):
        delta = np.array([sign * TUBE_R, MOUTH, TUBE_R]) - eye
        return 466 * motion[:, 11] * (delta * right).sum(1) / (delta * forward).sum(1)

    return coordinate(1) - coordinate(-1)


def measure():
    old = path(BASE / "Proof/Coast")
    new = path(BASE / "Proof")
    race = json.loads((BASE / "Proof/flight.json").read_text())
    np.testing.assert_array_equal(new[:, 0], np.arange(1, COUNT + 1))
    np.testing.assert_array_equal(old[:, 0], new[:, 0])
    np.testing.assert_array_equal(new[:132], old[:132])
    np.testing.assert_array_equal(new[264:], old[264:])
    burn = slice(PUNCH[0] - 1, PUNCH[1])
    kph = speed(new)
    meter = kph[burn]
    growth = diameter(new[burn])
    assert np.all(np.diff(meter) > 0) and meter[-1] / meter[0] > 2
    assert np.all(np.diff(growth) > 0)
    flights = np.array([row[3] for row in race["motion"]])
    racer = next(i for i, name in enumerate(race["craft"]) if name.startswith("07"))
    np.testing.assert_allclose(flights[:, racer], new[:, 1:4], rtol=0, atol=1e-4)
    passed = {}
    for index, name in enumerate(race["craft"]):
        distance = flights[:, index, 1] - flights[:, racer, 1]
        events = np.flatnonzero(np.diff((distance[STUDY] > 0).astype(int))) + START + 1
        if events.size:
            assert events.size == 1 and distance[events[0] - 1] <= 0
            passed[name] = int(events[0])
    assert len(passed) == 3
    summary = dict(
        source="Evaluated Blender transforms at 48 fps",
        engineCueFrame=BURN,
        engineCueSec=(BURN - 1) / RATE,
        accelerationFrames=list(PUNCH),
        elapsedSec=(PUNCH[1] - PUNCH[0]) / RATE,
        startKMH=round(float(meter[0]), 2),
        endKMH=round(float(meter[-1]), 2),
        peakKMH=round(float(kph[STUDY].max()), 2),
        minDiameterGrowthPerFramePX=round(float(np.diff(growth).min()), 4),
        projectedTubeWidthPX=growth[[0, -1]].round(3).tolist(),
        passes=dict(sorted(passed.items(), key=lambda entry: entry[1])),
        overtakenAgain=0,
    )
    print(json.dumps(summary))
    return summary, np.column_stack([speed(old), kph])[STUDY].round(2).tolist()


def export(before, after, output, curves):
    with TemporaryDirectory(prefix="afterburn-") as tmp:
        paired = Path(tmp) / "Pass.mp4"
        poster = paired.with_suffix(".png")
        seek = (START - 1) / RATE
        span = (STOP - START + 1) / RATE
        pair = "[0:v][1:v]hstack=inputs=2:shortest=1[pair]"
        mix = f"atrim=start_sample={(START - 1) * 1000}:end_sample={STOP * 1000},asetpts=PTS-STARTPTS"
        mix += f",afade=t=in:d=0.023,afade=t=out:st={span - 0.109}:d=0.109"
        ffmpeg(
            "-threads",
            4,
            "-ss",
            seek,
            "-i",
            before,
            "-threads",
            4,
            "-ss",
            seek,
            "-i",
            after,
            "-i",
            AUDIO,
            "-filter_complex_threads",
            4,
            "-filter_complex",
            pair,
            "-map",
            "[pair]",
            "-map",
            "2:a",
            "-af",
            mix,
            "-t",
            span,
            "-r",
            RATE,
            "-c:v",
            "libx264",
            "-threads",
            6,
            "-crf",
            15,
            "-g",
            24,
            "-pix_fmt",
            "yuv420p",
            "-colorspace",
            "bt709",
            "-color_primaries",
            "bt709",
            "-color_trc",
            "iec61966-2-1",
            "-c:a",
            "aac",
            "-b:a",
            "384k",
            "-movflags",
            "+faststart",
            paired,
        )
        ffmpeg("-i", paired, "-frames:v", 1, poster)
        page = Path(__file__).with_suffix(".html").read_text()
        page = page.replace("__MOVIE__", inline(paired, "video/mp4"))
        page = page.replace("__POSTER__", inline(poster, "image/png"))
        page = page.replace("__CURVES__", json.dumps(curves, separators=(",", ":")))
        output.write_text(page)
        print(output.name, len(page))


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--before", type=Path, default=BASE / "Work/Pursuit-48.mp4")
    parser.add_argument("--film", type=Path)
    parser.add_argument("--page", type=Path, default=BASE / "Proof/Pass.html")
    args = parser.parse_args()
    report, samples = measure()
    (BASE / "Proof/Afterburn.json").write_text(json.dumps(report, indent=2) + "\n")
    if args.film:
        export(args.before, args.film, args.page, samples)
