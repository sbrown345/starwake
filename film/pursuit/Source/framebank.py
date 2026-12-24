import argparse
import shutil
from pathlib import Path

from reel import BASE, COUNT, RATE, TARGETS, frames
from watch import soundtrack


def render(folder, destination, rate):
    if RATE % rate or COUNT * rate % RATE:
        raise ValueError("Choose a frame rate that divides both the clip and its time base")
    step = RATE // rate
    selected = list(frames(folder, TARGETS["watch"], 1, COUNT))[::step]
    resources, code = destination / "sheets", destination / "frames"
    resources.mkdir(parents=True, exist_ok=True)
    code.mkdir(parents=True, exist_ok=True)
    names = []
    xml = ["<drawables>"]
    for src in selected:
        asset = "Pursuit" + src.stem
        target = resources / (asset + ".png")
        shutil.copyfile(src, target)
        names.append("Rez.Drawables." + asset)
        xml.append(f'    <bitmap id="{asset}" filename="{target.name}" packingFormat="jpg"/>')
    xml.append("</drawables>")
    (resources / "pursuit-frames.xml").write_text("\n".join(xml) + "\n")
    banks = []
    for i in range(0, len(names), 32):
        rows = [", ".join(names[j : j + 4]) for j in range(i, min(i + 32, len(names)), 4)]
        banks.append("        [\n            " + ",\n            ".join(rows) + "\n        ]")
    (code / "PursuitFrames.mc").write_text(
        "module PursuitFrames {\n"
        f"    const DURATION_MS = {1000 * COUNT // RATE};\n"
        f"    const COUNT = {len(names)};\n"
        "    const BANK = [\n" + ",\n".join(banks) + "\n    ];\n}\n"
    )
    soundtrack(resources)
    print(f"{len(names)} frames at {rate} fps")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("input", type=Path)
    parser.add_argument("--output", type=Path, default=BASE / "Watch" / "Colour")
    parser.add_argument("--rate", type=int, default=48, choices=[12, 16, 24, 48])
    args = parser.parse_args()
    render(args.input, args.output, args.rate)
