import csv
import json
import re
import sys
from bisect import bisect_left
from pathlib import Path

root = Path(sys.argv[1])
trace = json.loads((root / "camera.json").read_text())["traceEvents"]
log = (root / "camera.log").read_text()
positions = [float(m) for m in re.findall(r"watch view\.race\.distance = ([0-9.]+)", log)]
advance = 68 if "watch view.nose = true" in log else 0
frames = {}
for event in sorted(trace, key=lambda e: e.get("ts", 0)):
    if event["name"].startswith("Frame "):
        faces = []
        frames[event["name"]] = faces
    elif event["name"] == "Dc.drawBitmap2":
        draw = event["args"]
        source = draw["source"]
        if (source["width"], source["height"]) == (32, 128):
            sx, _, x, shear, _, y = draw["transform"]
            faces.append((x, y, sx, shear))

with (root / "Corners.csv").open() as stream:
    corners = list(csv.DictReader(stream))

if not positions or positions[0] + advance > 680 or positions[-1] < 1200:
    sys.exit("Replay the straight with city-camera.mj before comparing frames")

failed = False
for tower in [5, 6]:
    reference = [row for row in corners if int(row["tower"]) == tower]
    samples = [float(row["metres"]) for row in reference]
    sign = 1 if tower == 5 else -1
    errors = []
    missing = 0
    for metres, faces in zip(positions, list(frames.values())[-len(positions):], strict=True):
        if not 45 <= tower*192 - metres - advance <= 330:
            continue
        fronts = [(x, y) for x, y, sx, shear in faces if sx*sign > 0 and not shear]
        if not fronts:
            missing += 1
            continue
        x, y = max(fronts, key=lambda p: sign*p[0])
        walls = [(sx, shear) for u, v, sx, shear in faces if u == x and v == y and sx*sign < 0]
        if len(walls) != 1:
            missing += 1
            continue
        dx, dy = walls[0]
        actual = x, y, x+32*dx, y+32*dy
        j = max(1, min(len(samples)-1, bisect_left(samples, metres)))
        a, b = reference[j-1:j+1]
        t = (metres - samples[j-1]) / (samples[j] - samples[j-1])
        expected = [float(a[key])*(1-t) + float(b[key])*t for key in ("front_x", "front_y", "back_x", "back_y")]
        errors.append(max(abs(p-q) for p, q in zip(actual, expected)))
    peak = max(errors, default=float("inf"))
    ok = len(errors) >= 30 and not missing and peak < 1
    print(f"Tower {tower}: {len(errors)} frames, {missing} missing, max error {peak:.5f} px")
    failed |= not ok
sys.exit(int(failed))
