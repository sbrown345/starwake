import argparse
import hashlib
import json
import re
import struct
import subprocess
import zipfile
from io import BytesIO
from pathlib import Path
from xml.etree import ElementTree as xml

import numpy as np
import soundfile as sf
from PIL import Image

from palette import sample_frames
from reel import AUDIO, BASE, COUNT, RATE, TARGETS
from watch import MEDIA, MIX


def verify_audio(path):
    expected = subprocess.check_output(
        ["ffmpeg", "-v", "error", "-i", str(AUDIO), "-af", MIX, "-f", "f32le", "-"]
    )
    mono = np.frombuffer(expected, dtype="<f4")
    decoded, hz = sf.read(path)
    assert hz == 48000 and decoded.shape == mono.shape == (48000 * COUNT // RATE,)
    peak = float(20 * np.log10(abs(decoded).max()))
    score = float(np.corrcoef(mono, decoded)[0, 1])
    assert peak < -2 and score > 0.99
    return dict(
        codec="Opus",
        channels=1,
        hz=hz,
        samples=len(mono),
        peakDBFS=round(peak, 2),
        correlation=round(score, 6),
        bytes=path.stat().st_size,
    )


def full_colour(folder, frames):
    resources = folder / "sheets"
    nodes = list(xml.parse(resources / "pursuit-frames.xml").getroot())
    assert len(nodes) == COUNT
    code = (folder / "frames/PursuitFrames.mc").read_text()
    assert f"const COUNT = {COUNT};" in code
    assert f"const DURATION_MS = {1000 * COUNT // RATE};" in code
    with zipfile.ZipFile(frames) as rgb:
        for i, node in enumerate(nodes, 1):
            name = f"Pursuit{i:04d}"
            assert node.attrib == dict(id=name, filename=name + ".png", packingFormat="jpg")
            assert code.count("Rez.Drawables." + name) == 1
            assert (resources / (name + ".png")).read_bytes() == rgb.read(f"Frames/{i:04d}.png")
    return dict(frames=len(nodes), resourceBytes=sum(p.stat().st_size for p in resources.glob("*.png")))


def compressed_stills(raw, bank):
    width, height = TARGETS["watch"]
    y, x = np.ogrid[:height, :width]
    visible = (x + 0.5 - width / 2) ** 2 + (y + 0.5 - height / 2) ** 2 < (width / 2 - 1) ** 2
    errors = []
    for marker in re.finditer(bytes.fromhex("1c00001c"), raw):
        pos = marker.start()
        header, w, h, encoding = struct.unpack_from("<HHHH", raw, pos + 4)
        if (header, w, h, encoding) != (12, width, height, 3):
            continue
        start = pos + header + 6
        (length,) = struct.unpack_from("<I", raw, start - 4)
        picture = raw[start : start + length]
        assert picture.startswith(b"\xff\xd8") and picture.endswith(b"\xff\xd9")
        with (
            Image.open(BytesIO(picture)) as actual,
            Image.open(bank / "sheets" / f"Pursuit{len(errors) + 1:04d}.png") as source,
        ):
            assert actual.size == source.size == (width, height)
            delta = np.asarray(actual, dtype=np.int16) - np.asarray(source, dtype=np.int16)
            errors.append(float(np.mean(np.abs(delta)[visible])))
    assert len(errors) == COUNT, len(errors)
    assert max(errors) < 12, (errors.index(max(errors)) + 1, max(errors))
    return dict(
        decoded=len(errors),
        width=width,
        height=height,
        meanAbsoluteChannelError=round(float(np.mean(errors)), 3),
        maximumFrameMean=round(max(errors), 3),
    )


def inspect(movie, bank, archive):
    score = (movie / "Pursuit.ogg").read_bytes()
    for place in [movie, bank / "sheets"]:
        node = xml.parse(place / "score.xml").find("audios/audio")
        assert node.attrib == dict(id="PursuitMix", filename="Pursuit.ogg")
        assert score == (place / "Pursuit.ogg").read_bytes()
    animation = xml.parse(movie / "Pursuit.xml").find("animation")
    assert animation.attrib == dict(id="PursuitIntro", filename="Pursuit.mmm")
    (path,) = movie.glob("*.mm")
    assert path.name in (movie / "Pursuit.mmm").read_text()
    data = path.read_bytes()
    count, w, h = struct.unpack_from("<IHH", data, 4)
    (interval,) = struct.unpack_from("<H", data, 16)
    assert (w, h) == TARGETS["watch"]
    assert count * interval == 1000 * COUNT // RATE
    indices = sample_frames(1000 // interval)
    offsets = [(n - 1) * 1000 / RATE - i * interval for i, n in enumerate(indices)]
    assert len(indices) == count and sorted(set(indices)) == indices
    assert max(map(abs, offsets)) <= 500 / RATE + 1e-6
    return dict(
        animation=dict(
            frames=count,
            intervalMS=interval,
            width=w,
            height=h,
            bytes=len(data),
            maxCadenceErrorMS=round(max(map(abs, offsets)), 3),
        ),
        frameBank=full_colour(bank, archive),
        mix=verify_audio(movie / "Pursuit.ogg"),
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--animation", type=Path, default=MEDIA)
    parser.add_argument("--bank", type=Path, default=BASE / "Watch" / "Colour")
    parser.add_argument("--archive", type=Path, default=BASE / "Watch" / "Pursuit-466-RGB.zip")
    parser.add_argument("--native-prg", type=Path)
    parser.add_argument("--colour-prg", type=Path)
    parser.add_argument("--output", type=Path, default=BASE / "Proof" / "Garmin" / "Media.json")
    args = parser.parse_args()
    report = inspect(args.animation, args.bank, args.archive)
    for variant, program in [("animation", args.native_prg), ("frameBank", args.colour_prg)]:
        if not program:
            continue
        raw = program.read_bytes()
        assert (args.animation / "Pursuit.ogg").read_bytes() in raw
        if variant == "animation":
            assert next(args.animation.glob("*.mm")).read_bytes() in raw
        else:
            report[variant]["jpeg"] = compressed_stills(raw, args.bank)
        report[variant]["testProgram"] = dict(bytes=len(raw), sha256=hashlib.sha256(raw).hexdigest())
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, indent=2) + "\n")
    print(report)
