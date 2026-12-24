import argparse
import hashlib
import json
import re
from base64 import b64decode
from pathlib import Path

from reel import BASE


def fetch(html, attr, kind):
    data = html.split(f'{attr}="data:{kind};base64,', 1)[1].split('"', 1)[0]
    return b64decode(data, validate=True)


def check():
    parser = argparse.ArgumentParser()
    parser.add_argument("--page", type=Path, default=BASE / "Film/Watch.html")
    parser.add_argument("--movie", type=Path, default=BASE / "Film/Pursuit-466.mp4")
    parser.add_argument("--poster", type=Path, default=BASE / "Proof/Ignition-466.png")
    parser.add_argument("--report", type=Path, default=BASE / "Proof/player.json")
    args = parser.parse_args()
    body = args.page.read_text()
    assert "__POSTER__" not in body and "__FILM__" not in body
    assert not re.search(r'(src|href)="https?://', body)
    payload = fetch(body, "src", "video/mp4")
    poster = fetch(body, "poster", "image/png")
    assert payload == args.movie.read_bytes()
    assert poster == args.poster.read_bytes()
    assert poster[16:26] == bytes.fromhex("000001d2000001d20802")
    nav = dict(re.findall(r'data-f="([0-9]+)"[^>]*>(\w+)</button>', body))
    assert list(nav.values()) == ["Ignition", "Start", "Boost", "Roll", "Jump", "Landing", "Title"]
    result = dict(
        offline=True,
        chapters=nav,
        embeddedVideoSHA256=hashlib.sha256(payload).hexdigest(),
        bytes=len(payload),
        movieMatchesFile=True,
        posterMatchesFile=True,
    )
    args.report.write_text(json.dumps(result, indent=2) + "\n")
    print("Verified offline package", args.page.name, len(payload), nav)


if __name__ == "__main__":
    check()
