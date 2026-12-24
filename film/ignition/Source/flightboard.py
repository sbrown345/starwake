import argparse
import json
from pathlib import Path

from screening import BASE, inline

proof = BASE / "Proof"
parser = argparse.ArgumentParser()
parser.add_argument("dest", type=Path, nargs="?", default=proof / "Flight.html")
parser.add_argument(
    "--single", action="store_true", help="Use the full-circle movie without the chase camera"
)
args = parser.parse_args()

data = json.loads((proof / "flight.json").read_text())
names = [x.split()[0] for x in data["craft"]]
assert names == ["01", "07", "14", "21", "36", "87"]
track = [row[3] for row in data["motion"]]
assert len(track) == 432 and all(len(f) == 6 for f in track)
if args.single:
    movie = inline(BASE / "Film" / "Ignition-Full-circle.mp4", "video/mp4")
else:
    source = (BASE / "Film" / "Watch.html").read_text()
    if "const chase=true" not in source or 'src="data:video/mp4;base64,' not in source:
        raise ValueError("Build Watch.html with --chase or choose --single")
    movie = source.split('src="data:video/mp4;base64,', 1)[1].split('"', 1)[0]
    movie = "data:video/mp4;base64," + movie

html = (BASE / "Source" / "flightboard.html").read_text()
html = html.replace("__TELEMETRY__", json.dumps(track, separators=(",", ":")))
html = html.replace("__PAIRED__", json.dumps(not args.single))
args.dest.write_text(html.replace("__MOVIE__", movie))
