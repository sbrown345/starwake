import os
import shutil
import struct
import sys
from pathlib import Path

here = Path(__file__).resolve().parent
movie = Path(sys.argv[1]).resolve()
watch = here.parent / "Watch" / "Player"
sheets = watch / "sheets"
sheets.mkdir(exist_ok=True)
names = []
step = int(sys.argv[2]) if len(sys.argv) > 2 else 1
if step <= 0 or 48 % step:
    raise ValueError("Frame step must divide 48")
for i in range(1, 577, step):
    image = movie / f"{i:04d}.png"
    with image.open("rb") as fp:
        header = fp.read(26)
    if struct.unpack(">IIBB", header[16:]) != (466, 466, 8, 2):
        raise ValueError("Expected 466×466 RGB8: " + image.name)
    names.append((f"F{i:04d}", image))
for name, p in names:
    out = sheets / p.name
    if os.path.exists(out) and p.samefile(out):
        continue
    if out.exists():
        out.unlink()
    try:
        os.link(p, out)
    except OSError:
        shutil.copyfile(p, out)
base = "<drawables>\n" + "".join(
    f'    <bitmap id="{name}" filename="{p.name}" packingFormat="jpg"/>\n' for name, p in names
)
(sheets / "frames.xml").write_text(base + "</drawables>\n")
banks = []
for j in range(0, len(names), 32):
    values = ["Rez.Drawables." + name for name, p in names[j : j + 32]]
    banks.append(
        "    [\n        "
        + ",\n        ".join(", ".join(values[i : i + 4]) for i in range(0, len(values), 4))
        + "\n    ]"
    )
(watch / "frames" / "FrameList.mc").write_text(
    f"const FILM_MS = 12000;\nconst FRAME_COUNT = {len(names)};\nconst FRAME_BANK = [\n"
    + ",\n".join(banks)
    + "\n];\n"
)
print(len(names), "native-size frames at", 48 // step, "fps")
