import argparse
import hashlib
import json
import re
import subprocess
from base64 import b64decode
from pathlib import Path
from tempfile import TemporaryDirectory

from reel import BASE, COUNT, RATE

film = BASE / "Film"


def run(*args):
    return subprocess.check_output(list(map(str, args)))


def audio_hash(path):
    pcm = run("ffmpeg", "-nostdin", "-v", "error", "-i", path, "-map", "0:a:0", "-f", "s24le", "-")
    assert len(pcm) == COUNT * 1000 * 2 * 3
    return hashlib.sha256(pcm).hexdigest()


def compare(path, offset, reference):
    readings = run(
        "ffmpeg",
        "-nostdin",
        "-loglevel",
        "error",
        "-filter_complex_threads",
        3,
        "-threads",
        3,
        "-i",
        path,
        "-threads",
        3,
        "-i",
        reference,
        "-filter_complex",
        f"[0:v]crop=466:466:{offset}:0[half];[half][1:v]ssim=stats_file=-[result]",
        "-map",
        "[result]",
        "-f",
        "null",
        "-",
    ).decode()
    scores = [float(v) for v in re.findall(r"All:([0-9.]+)", readings)]
    assert len(scores) == COUNT
    assert min(scores) > 0.93, (reference.name, min(scores), scores.index(min(scores)) + 1)
    return dict(
        matchedMovie=reference.name,
        count=len(scores),
        meanSSIM=round(sum(scores) / len(scores), 6),
        minSSIM=min(scores),
        minAtFrame=scores.index(min(scores)) + 1,
    )


def check():
    parser = argparse.ArgumentParser(description="Check both native panels in the offline player")
    parser.add_argument("--input", type=Path, default=film / "Watch.html")
    parser.add_argument("--left", type=Path, default=film / "Ignition-Full-circle.mp4")
    parser.add_argument("--right", type=Path, default=film / "Ignition-Chase.mp4")
    parser.add_argument("--output", type=Path, default=BASE / "Proof" / "screening.json")
    arg = parser.parse_args()
    text = arg.input.read_text()
    assert "const chase=true" in text
    assert "__POSTER__" not in text and "__FILM__" not in text
    with TemporaryDirectory(prefix="ignition-audit-") as d:
        movie = Path(d) / "pair.mp4"
        src = text.split('src="data:video/mp4;base64,', 1)[1].split('"', 1)[0]
        movie.write_bytes(b64decode(src, validate=True))
        probe = json.loads(run("ffprobe", "-v", "error", "-show_streams", "-of", "json", movie))
        screen, sound = probe["streams"]
        assert (screen["width"], screen["height"], screen["avg_frame_rate"]) == (932, 466, str(RATE) + "/1")
        assert (
            int(screen["nb_frames"]) == COUNT
            and int(sound["sample_rate"]) == 48000
            and sound["channels"] == 2
        )
        assert float(sound["duration"]) == float(screen["duration"]) == COUNT / RATE
        left = compare(movie, 0, arg.left)
        right = compare(movie, 466, arg.right)
        audio = audio_hash(movie)
        assert audio == audio_hash(arg.left) == audio_hash(arg.right)
        result = dict(
            file=arg.input.name,
            sha256=hashlib.sha256(arg.input.read_bytes()).hexdigest(),
            frames=COUNT,
            fps=RATE,
            viewSize=[466, 466],
            left=left,
            right=right,
            decodedStereo24bitSHA256=audio,
        )
        arg.output.parent.mkdir(exist_ok=True, parents=True)
        arg.output.write_text(json.dumps(result, indent=2) + "\n")
        print(left, right, "Sound verified")


if __name__ == "__main__":
    check()
