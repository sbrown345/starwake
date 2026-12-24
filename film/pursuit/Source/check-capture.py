import argparse
import json
import subprocess
from pathlib import Path

import numpy as np

from reel import COUNT, CUES, RATE


def pull(*a):
    return subprocess.check_output(list(map(str, a)))


def read(*inputs):
    out = pull(
        "ffmpeg",
        "-v",
        "error",
        "-threads",
        6,
        "-filter_threads",
        3,
        *inputs,
        "-vf",
        "scale=56:56:flags=area",
        "-pix_fmt",
        "rgb24",
        "-fps_mode",
        "passthrough",
        "-f",
        "rawvideo",
        "-",
    )
    grid = np.frombuffer(out, dtype="uint8").reshape(-1, 56, 56, 3)
    y, x = np.ogrid[:56, :56]
    return (
        grid[:, (x - 27.5) ** 2 + (y - 27.5) ** 2 < 26.5**2, :].astype("float32").reshape(len(grid), -1)
    )


def closest(sample, reference):
    diff = (sample**2).sum(1)[:, None] + (reference**2).sum(1)[None, :] - 2 * sample @ reference.T
    idx = diff.argmin(1)
    return idx, np.sqrt(diff[np.arange(len(idx)), idx].clip(0.0) / sample.shape[1])


def evaluate(movie, pixels):
    pts = pull(
        "ffprobe",
        "-v",
        "error",
        "-select_streams",
        "v:0",
        "-show_entries",
        "packet=pts_time",
        "-of",
        "csv=p=0",
        movie,
    )
    times = np.array(list(map(float, pts.splitlines())))
    screen = read("-i", movie)
    assert len(times) == len(screen)
    original = read("-framerate", RATE, "-start_number", 1, "-i", pixels / "%04d.png")
    assert len(original) == COUNT
    ref = np.concatenate([original, screen[:1], screen[-1:]])
    idx, err = closest(screen, ref)
    change = np.r_[True, np.any(np.diff(screen, axis=0), axis=1)]
    playing = (idx < COUNT) & change
    shown = idx[playing]
    moments = times[playing]
    assert len(moments)
    elapsed = moments - moments[0]
    recovered = np.flatnonzero((idx >= COUNT) & (times > moments[-1]))
    assert len(recovered) and times[-1] - times[recovered[0]] > 0.15
    end = float(times[recovered[0]])
    black = np.count_nonzero((screen.max(1) < 20) & (times >= moments[0]) & (times < moments[0] + 15.3))
    cuts = CUES
    timing = []
    for frame in cuts:
        i = np.flatnonzero(shown >= frame - 1)
        if not len(i):
            continue
        timing.append(
            dict(cut=frame, firstMatch=int(shown[i[0]]) + 1, time=round(float(elapsed[i[0]]), 4))
        )

    def stats(data):
        return dict(
            zip(("p10", "p50", "p90"), map(float, np.round(np.percentile(data, [10, 50, 90]), 3)))
        )

    result = dict(
        device="Garmin desktop simulator",
        recordingRate=120,
        framesSampled=len(screen),
        firstPresentationSec=round(float(moments[0]), 4),
        elapsedToPosterSec=round(end - float(moments[0]), 4),
        uniqueClosestSourceFrames=len(set(shown)),
        presentations=len(shown),
        blackSamplesBeforeFade=int(black),
        matchedRange=[int(shown.min()) + 1, int(shown.max()) + 1],
        distanceToClosestRGB=stats(err[playing]),
        intervalMS=stats(np.diff(moments) * 1000),
        differenceFromSourceTimeMS=stats((elapsed - shown / RATE) * 1000),
        movingShotFramesMatched=len(set(shown[shown < 649])),
        shotTimes=timing,
    )
    if (
        black
        or len(timing) != len(cuts)
        or shown.min() > 8
        or shown.max() < COUNT - 24
        or abs(end - moments[0] - COUNT / RATE) > 0.25
    ):
        raise ValueError("Incomplete recording " + str(result))
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="Match an isolated 466 square lossless desktop playback recording to the RGB archive."
    )
    parser.add_argument("movie", type=Path)
    parser.add_argument("pixels", type=Path)
    parser.add_argument("output", type=Path)
    cfg = parser.parse_args()
    result = evaluate(cfg.movie, cfg.pixels)
    cfg.output.parent.mkdir(exist_ok=True, parents=True)
    cfg.output.write_text(json.dumps(result, indent=2) + "\n")
    print(result)
