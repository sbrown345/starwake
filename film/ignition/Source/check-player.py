import hashlib
import json
import struct
import subprocess
import zipfile
from pathlib import Path
from xml.etree import ElementTree as xml

import numpy as np
import soundfile as sf

base = Path(__file__).resolve().parent.parent
player = base / "Watch" / "Player"
draw = player / "resources" / "drawables"
mix = player / "resources" / "audio" / "Ignition.ogg"
score, hz = sf.read(mix)
assert hz == 48000 and score.shape == (576000,)
expect = np.frombuffer(
    subprocess.check_output(
        [
            "ffmpeg",
            "-v",
            "error",
            "-i",
            str(base / "Audio" / "Ignition.wav"),
            "-af",
            "pan=mono|c0=.5*c0+.5*c1,highpass=f=67,volume=-1.6dB",
            "-f",
            "f32le",
            "-",
        ]
    ),
    "<f4",
)
peak = round(float(20 * np.log10(abs(score).max())), 2)
cor = float(np.corrcoef(expect, score)[0, 1])
assert peak < -2 and cor > 0.99
with zipfile.ZipFile(base / "Watch" / "Ignition-466-RGB.zip") as z:
    nodes = list(xml.parse(player / "sheets" / "frames.xml").getroot())
    assert len(nodes) == 576
    assert z.read("Frames/0510.png") == (draw / "Poster.png").read_bytes()
    for i, n in enumerate(nodes, 1):
        assert n.attrib == dict(id="F%04d" % i, filename="%04d.png" % i, packingFormat="jpg")
        assert (player / "sheets" / n.attrib["filename"]).read_bytes() == z.read(
            "Frames/" + n.attrib["filename"]
        )
print(
    "Validated all 576 sources, poster, 48k mono channel with",
    peak,
    "dBFS sample peak, correlation",
    round(cor, 6),
)
report = dict(
    originalSourceFrames=len(nodes),
    posterFrame=510,
    mix=dict(
        archiveBytes=mix.stat().st_size,
        samples=len(score),
        sampleRate=hz,
        channels=1,
        format="Opus",
        peakDBFS=peak,
        correlation=round(cor, 6),
    ),
)
if (player / "baked").exists():
    raw = next((player / "baked").glob("*.mm")).read_bytes()
    props = struct.unpack_from("<IHH", raw, 4)
    assert props == (300, 466, 466)
    assert struct.unpack_from("<H", raw, 16) == (40,)
    report["animation"] = dict(
        frames=props[0], width=props[1], height=props[2], intervalMS=40, fileBytes=len(raw)
    )
    variants = {}
    for f in ["Watch/Ignition.prg", "Watch/Alternative/Ignition.prg"]:
        data = (base / f).read_bytes()
        assert mix.read_bytes() in data
        if "Alternative" in f:
            assert raw in data
        else:
            assert data.count(b"\xff\xd8\xff") >= 576
        variants[f] = dict(size=len(data), sha256=hashlib.sha256(data).hexdigest())
    report["builds"] = variants
    (base / "Proof" / "Garmin").mkdir(exist_ok=True)
    (base / "Proof" / "Garmin" / "player.json").write_text(json.dumps(report, indent=2) + "\n")
