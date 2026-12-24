import argparse
import hashlib
import json
import re
import subprocess
import zipfile
from fractions import Fraction
from pathlib import Path

import numpy as np
import soundfile as sf
from reel import AUDIO, BASE, COUNT, CUES, NAMES, RATE, TARGETS, timecode
from scipy.signal import correlate

HZ = 48000
SAMPLES = COUNT * HZ // RATE
WIDTH = 160
HEIGHT = 120


def get(*args):
    return subprocess.check_output(list(map(str, args)))


def section(file, stream):
    return json.loads(
        get("ffprobe", "-v", "error", "-select_streams", stream, "-show_streams", "-of", "json", file)
    )["streams"][0]


def digest(file):
    with file.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def inspect_sound():
    original, hz = sf.read(AUDIO, dtype="float64")
    assert hz == HZ and original.shape == (SAMPLES, 2)
    stems = sorted(AUDIO.parent.glob("0*.wav"))
    assert len(stems) == 4
    summed = np.zeros_like(original)
    for stem in stems:
        signal, hz = sf.read(stem, dtype="float64")
        assert hz == HZ and signal.shape == original.shape and np.abs(signal).max() < 1.0
        summed += signal
    assert np.array_equal(original, summed)
    result = subprocess.run(
        [
            "ffmpeg",
            "-hide_banner",
            "-nostats",
            "-i",
            str(AUDIO),
            "-af",
            "ebur128=peak=true",
            "-f",
            "null",
            "-",
        ],
        check=True,
        text=True,
        stderr=subprocess.PIPE,
    ).stderr.rsplit("Summary:", 1)[-1]
    lufs = float(re.search(r"I:\s+([-\d.]+) LUFS", result)[1])
    peak = float(re.search(r"Peak:\s+([-\d.]+) dBFS", result)[1])
    assert peak <= -1
    return original, dict(
        loudnessLUFS=lufs,
        truePeakDBTP=peak,
        pcmBits=24,
        channels=2,
        samples=SAMPLES,
        rate=HZ,
        identicalSum=[s.name for s in stems],
        sha256=digest(AUDIO),
    )


def inspect_video(path, kind, original, count=COUNT, first=1):
    video = section(path, "v:0")
    sound = section(path, "a:0")
    assert [int(video[k]) for k in ["width", "height"]] == list(TARGETS[kind])
    assert Fraction(video["avg_frame_rate"]) == Fraction(video["r_frame_rate"]) == RATE
    assert video["color_transfer"] == "iec61966-2-1" and video["color_space"] == "bt709"
    assert int(video["nb_frames"]) == count
    assert int(sound["sample_rate"]) == HZ and sound["channels"] == 2
    for stream in (video, sound):
        assert stream["start_pts"] == 0
        assert Fraction(stream["time_base"]) * stream["duration_ts"] == Fraction(count, RATE)
    packets = json.loads(
        get(
            "ffprobe",
            "-v",
            "error",
            "-select_streams",
            "v:0",
            "-show_packets",
            "-show_entries",
            "packet=pts,duration,flags",
            "-of",
            "json",
            path,
        )
    )["packets"]
    packets.sort(key=lambda x: int(x["pts"]))
    unit = Fraction(video["time_base"]) * RATE
    assert len(packets) == count
    assert all(p["pts"] * unit == i and p["duration"] * unit == 1 for i, p in enumerate(packets))
    keys = [i + 1 for i, p in enumerate(packets) if "K" in p["flags"] and i + 1 in CUES]
    if count == COUNT:
        assert keys == list(CUES)
    decode = [
        "ffmpeg",
        "-nostdin",
        "-v",
        "error",
        "-xerror",
        "-filter_threads",
        "4",
        "-threads",
        "8",
        "-i",
        path,
    ]
    video_bytes = get(
        *decode,
        "-map",
        "0:v:0",
        "-vf",
        f"scale={WIDTH}:{HEIGHT}:flags=area",
        "-pix_fmt",
        "gray",
        "-fps_mode",
        "passthrough",
        "-f",
        "rawvideo",
        "-",
    )
    frames = np.frombuffer(video_bytes, "uint8").reshape((count, HEIGHT, WIDTH))
    bright = frames.max(axis=(1, 2))
    light = frames.mean(axis=(1, 2))
    assert np.min(bright[:760]) > 31 and np.max(bright[-2:]) < 8
    assert light[739:761].mean() > light[761:779].mean() > light[780:].mean()
    assert light[-1] < 0.2
    if kind in ("round", "watch"):
        edges = np.stack([frames[:, y : y + 6, x : x + 8] for x in (0, WIDTH - 8) for y in (0, HEIGHT - 6)])
        assert np.max(edges) < 8
    diffs = np.mean(np.abs(np.diff(frames.astype(np.int16), axis=0)), axis=(1, 2))
    repeats = (np.flatnonzero(diffs == 0) + 2).tolist()
    blacks = (np.flatnonzero(bright < 8) + 1).tolist()
    assert not repeats or min(repeats) > 775, repeats
    assert min(blacks) > 775
    assert max(diffs) < 45
    jumps = [(i + 2, float(d)) for i, d in enumerate(diffs)]
    largest = sorted(jumps, key=lambda s: -s[1])[:8]
    reference = original[(first - 1) * HZ // RATE : (first - 1 + count) * HZ // RATE]
    decoded = np.frombuffer(get(*decode, "-map", "0:a:0", "-f", "f32le", "-"), "<f4").reshape(-1, 2)[
        : len(reference)
    ]
    assert decoded.shape == reference.shape and np.max(abs(decoded)) < 1
    stats = []
    for a, b in zip(reference.T, decoded.T):
        offset = int(np.argmax(correlate(b, a, method="fft"))) - (len(a) - 1)
        similarity = float(np.corrcoef(a, b)[0, 1])
        assert offset == 0 and similarity > 0.9999, (offset, similarity)
        stats.append(dict(lagSamples=offset, correlation=round(similarity, 8)))
    if path.suffix == ".mov":
        assert video["tags"]["timecode"] == timecode(first)
        assert sound["codec_name"] == "pcm_s24le" and np.array_equal(decoded, reference)
        assert (
            video["codec_name"] == "prores"
            and video["profile"] == "4444"
            and video["pix_fmt"].startswith("yuv444")
        )
    else:
        assert video["codec_name"] == "h264" and sound["codec_name"] == "aac"
    return dict(
        file=path.name,
        sizeBytes=path.stat().st_size,
        sha256=digest(path),
        width=video["width"],
        height=video["height"],
        video=video["codec_name"],
        format=video["pix_fmt"],
        transfer=video["color_transfer"],
        frameRate=RATE,
        decodedFrames=len(frames),
        durationSec=len(frames) / RATE,
        sourceFrame=first,
        masterTimecode=video.get("tags", {}).get("timecode"),
        uniformTimestamps=True,
        keyframesOnCues=keys,
        blackFrames=blacks,
        repeatedFrames=repeats,
        fadeEndMean=round(float(light[-1]), 4),
        largestLumaChanges={str(i): round(v, 3) for i, v in largest},
        audio=sound["codec_name"],
        decodedSamples=len(decoded),
        channelChecks=stats,
    )


def compare_native(path, reference):
    stats = get(
        "ffmpeg",
        "-nostdin",
        "-v",
        "error",
        "-filter_complex_threads",
        4,
        "-threads",
        6,
        "-i",
        path,
        "-threads",
        4,
        "-i",
        reference,
        "-filter_complex",
        "[0:v]scale=466:466:flags=area[small];[small][1:v]ssim=stats_file=-[out]",
        "-map",
        "[out]",
        "-f",
        "null",
        "-",
    )
    scores = [float(x) for x in re.findall(rb"All:([0-9.]+)", stats)]
    assert len(scores) == COUNT and min(scores) > 0.93, (len(scores), min(scores, default=0))
    return dict(
        reference=reference.name,
        frames=len(scores),
        meanSSIM=round(sum(scores) / len(scores), 6),
        minSSIM=min(scores),
        minAtFrame=scores.index(min(scores)) + 1,
    )


def archive_status(folder):
    rgb = BASE / "Watch" / "Pursuit-466-RGB.zip"
    with zipfile.ZipFile(rgb) as z:
        assert z.testzip() is None
        meta = json.loads(z.read("Clip.json"))
        assert meta["fps"] == RATE and tuple(meta["cues"]) == CUES
        assert z.read("Pursuit.wav") == AUDIO.read_bytes()
        assert meta["samplesPerFrame"] == 1000 and meta["lastFrame"] == COUNT
        for i in range(1, COUNT + 1):
            data = z.read(f"Frames/{i:04d}.png")
            assert data[16:26] == bytes.fromhex("000001d2000001d20802")
            if folder:
                assert data == (folder / f"{i:04d}.png").read_bytes(), i
        assert len(z.namelist()) == COUNT + 2
    return dict(
        file=rgb.name,
        sizeBytes=rgb.stat().st_size,
        sha256=digest(rgb),
        matchedFiles=COUNT if folder else None,
        frames=COUNT,
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--quick", type=Path)
    parser.add_argument("--raw", type=Path)
    parser.add_argument("--report", type=Path, default=BASE / "Proof" / "delivery.json")
    parser.add_argument("--blender-mix", type=Path)
    args = parser.parse_args()
    audio, sound = inspect_sound()
    if args.blender_mix:
        mix, hz = sf.read(args.blender_mix)
        assert hz == HZ and np.array_equal(mix[:SAMPLES], audio)
        assert len(mix) - SAMPLES < 1024 and np.max(np.abs(mix[SAMPLES:]), initial=0) < 1e-6
        sound["blenderTailTrimmedSamples"] = len(mix) - SAMPLES
        sound["blenderMatch"] = True
    report = dict(audio=sound)
    if args.quick:
        report["daily"] = inspect_video(args.quick, "watch", audio)
    else:
        for kind in ("round", "scope", "watch"):
            report[kind] = inspect_video(BASE / "Film" / f"Pursuit-{NAMES[kind]}.mp4", kind, audio)
        mov = BASE / "Masters" / "Pursuit-Round.mov"
        native = BASE / "Film" / "Pursuit-466.mp4"
        report["master"] = inspect_video(mov, "round", audio)
        report["open"] = inspect_video(BASE / "Masters" / "Pursuit-Open.mov", "open", audio)
        report["nativeSSIM"] = compare_native(mov, native)
        report["archive"] = archive_status(args.raw)
    args.report.write_text(json.dumps(report, indent=2) + "\n")
    print("PASS", args.report)
