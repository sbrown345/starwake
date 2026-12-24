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
from reel import AUDIO, BASE, COUNT, CUTS, INSERTS, NAMES, RATE, TARGETS, timecode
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
    keycuts = [i + 1 for i, p in enumerate(packets) if "K" in p["flags"] and i + 1 in CUTS]
    if count == COUNT:
        assert keycuts == list(CUTS)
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
    assert np.min(frames.max(axis=(1, 2))) > 25
    if kind != "scope":
        edges = np.stack([frames[:, y : y + 6, x : x + 8] for x in (0, WIDTH - 8) for y in (0, HEIGHT - 6)])
        assert np.max(edges) < 8
    diffs = np.mean(np.abs(np.diff(frames.astype(np.int16), axis=0)), axis=(1, 2))
    assert not np.any(diffs == 0.0), np.flatnonzero(diffs == 0.0) + 2
    jumps = [(i + 2, float(d)) for i, d in enumerate(diffs) if i + 2 not in CUTS]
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
        keyframesOnCuts=keycuts,
        blackFrames=0,
        repeatedFrames=0,
        largestLumaChangesOutsideCuts={str(i): round(v, 3) for i, v in largest},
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


def archive_status(folder, alternate=None, chase=None):
    rgb = BASE / "Watch" / "Ignition-466-RGB.zip"
    with zipfile.ZipFile(rgb) as z:
        assert z.testzip() is None
        meta = json.loads(z.read("Clip.json"))
        assert meta["fps"] == RATE and tuple(meta["cuts"]) == CUTS
        assert z.read("Ignition.wav") == AUDIO.read_bytes()
        count = 2
        for bank, key, first, last in [
            (folder, None, 1, COUNT),
            (alternate, "optionalReplacement", 201, 295),
            (chase, "optionalChase", 73, 432),
        ]:
            if key and key not in meta:
                assert bank is None, f"Missing insert {key}"
                continue
            entry = meta[key] if key else meta
            assert entry["firstFrame"] == first and entry["lastFrame"] == last
            for i in range(first, last + 1):
                data = z.read(entry["framePattern"] % i)
                assert data[16:26] == bytes.fromhex("000001d2000001d20802")
                if bank:
                    assert data == (bank / f"{i:04d}.png").read_bytes(), (key, i)
            count += last - first + 1
        assert len(z.namelist()) == count
    return dict(file=rgb.name, sizeBytes=rgb.stat().st_size, sha256=digest(rgb), count=COUNT, metadata=meta)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--frames", type=Path)
    parser.add_argument("--full-circle", type=Path)
    parser.add_argument("--chase", type=Path)
    parser.add_argument("--round-views", action="store_true", help="Verify both 2160-pixel alternate edits")
    parser.add_argument("--inserts", nargs="+", choices=list(INSERTS), default=[])
    parser.add_argument("--cuts", nargs="+", choices=list(TARGETS), default=list(TARGETS))
    parser.add_argument("--output", type=Path, default=BASE / "Proof" / "film.json")
    args = parser.parse_args()
    audio, score = inspect_sound()
    proof = {"sound": score, "films": []}
    for cut in args.cuts:
        for ext, place in [("mp4", "Film"), ("mov", "Masters")]:
            if cut == "watch" and ext == "mov":
                continue
            path = BASE / place / f"Ignition-{NAMES[cut]}.{ext}"
            result = inspect_video(path, cut, audio)
            print(path.name, result["decodedFrames"], result["channelChecks"], flush=True)
            proof["films"].append(result)
    if "watch" in args.cuts:
        proof["watchArchive"] = archive_status(args.frames, args.full_circle, args.chase)
        for bank, name in [(args.full_circle, "Full-circle"), (args.chase, "Chase")]:
            if bank:
                result = inspect_video(BASE / "Film" / f"Ignition-{name}.mp4", "watch", audio)
                proof["films"].append(result)
                print(result["file"], result["decodedFrames"], result["channelChecks"], flush=True)
    if args.round_views:
        for name in ("Full-circle", "Chase"):
            movie = BASE / "Film" / f"Ignition-{name}-2160.mp4"
            result = inspect_video(movie, "round", audio)
            result["native"] = compare_native(movie, BASE / "Film" / f"Ignition-{name}.mp4")
            proof["films"].append(result)
            print(movie.name, result["native"], flush=True)
    for view in args.inserts:
        name, first, last, _, _ = INSERTS[view]
        result = inspect_video(
            BASE / "Masters" / f"Ignition-{name}.mov", "round", audio, last - first + 1, first
        )
        proof["films"].append(result)
        print(result["file"], result["decodedFrames"], result["masterTimecode"], flush=True)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(proof, indent=2, ensure_ascii=False) + "\n")
    print("Verified", args.output)
