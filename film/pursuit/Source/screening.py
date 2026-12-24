import argparse
import base64
from pathlib import Path


def inline(file, kind):
    return f"data:{kind};base64," + base64.b64encode(file.read_bytes()).decode("ascii")


if __name__ == "__main__":
    args = argparse.ArgumentParser()
    args.add_argument("movie", type=Path)
    args.add_argument("poster", type=Path)
    args.add_argument("dest", type=Path)
    config = args.parse_args()
    template = Path(__file__).with_suffix(".html").read_text()
    config.dest.parent.mkdir(parents=True, exist_ok=True)
    page = template.replace("__FILM__", inline(config.movie, "video/mp4")).replace(
        "__POSTER__", inline(config.poster, "image/png")
    )
    config.dest.write_text(page)
