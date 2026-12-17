import argparse
import math
from pathlib import Path
import shutil
import subprocess

import numpy as np
from PIL import Image, ImageFilter

from grain import NOISE_SIDE, blue_noise, grained

HERE = Path(__file__).resolve().parent
SCREEN = 466
SLICES = 1980
SLICE_FPS = 120
FPS = 23
COUNT = SLICES * FPS // SLICE_FPS
SHARP = 17
TITLE_MS = 13560
TITLE_END_MS = 16250
TITLE_BOX = (36, 97, 396, 80)
TITLE_FEATHER = 8
TITLE_ART_AT = (40, 98)
IDS_PER_FUNCTION = 200


class Shutter:
    def __init__(self, folder, cache):
        shape = (SLICES, SCREEN, SCREEN, 3)
        if not cache.exists():
            missing = [m for m in range(SLICES) if not (folder / f"{m:04d}.png").exists()]
            if missing:
                raise RuntimeError(f"{len(missing)} slices missing from {folder}; run shutter.py")
            part = cache.with_suffix(".part")
            linear = np.memmap(part, np.float16, "w+", shape=shape)
            side = SCREEN * 2
            reader = subprocess.Popen([
                "ffmpeg", "-nostdin", "-loglevel", "error", "-i", str(folder / "%04d.png"),
                "-f", "rawvideo", "-pix_fmt", "rgb48le", "-"], stdout=subprocess.PIPE)
            for m in range(SLICES):
                raw = np.frombuffer(reader.stdout.read(side * side * 6), "<u2").reshape(SCREEN, 2, SCREEN, 2, 3)
                linear[m] = ((raw.astype(np.float32) / 65535) ** 2.2).mean((1, 3))
            if reader.wait() != 0:
                raise RuntimeError("ffmpeg could not read the slices")
            linear.flush()
            part.rename(cache)
        self.linear = np.memmap(cache, np.float16, "r", shape=shape)

    def frame(self, fps, k):
        start, end = k * SLICE_FPS / fps, (k + 1) * SLICE_FPS / fps
        slices = range(int(start), min(math.ceil(end), SLICES))
        light = sum(self.linear[m].astype(np.float32) * (min(end, m + 1) - max(start, m)) for m in slices)
        light /= min(end, SLICES) - start
        return Image.fromarray(np.clip(light ** (1 / 2.2) * 255 + 0.5, 0, 255).astype(np.uint8))


def title_strip(image, reduce):
    x, y, w, h = TITLE_BOX
    soft = reduce(image.resize((SCREEN // 2, SCREEN // 2), Image.LANCZOS)).convert("RGB").resize((SCREEN, SCREEN), Image.NEAREST)
    edge = np.minimum.outer(np.minimum(np.arange(h), np.arange(h)[::-1]), np.full(w, SCREEN))
    edge = np.minimum(edge, np.minimum(np.arange(w), np.arange(w)[::-1])[None])
    mask = Image.fromarray((np.clip(edge / TITLE_FEATHER, 0, 1) * 255).astype(np.uint8))
    box = (x, y, x + w, y + h)
    return Image.composite(image.crop(box), soft.crop(box), mask)


def loading_screen(render, reduce):
    cover = Image.open(render).convert("RGB").resize((SCREEN, SCREEN), Image.LANCZOS)
    title = Image.new("RGBA", cover.size)
    title.paste(Image.open(HERE / "resources/drawables/Wordmark.png").convert("RGBA"), TITLE_ART_AT)
    shade = title.getchannel("A").filter(ImageFilter.MaxFilter(9)).filter(ImageFilter.GaussianBlur(9)).point(lambda a: a * 0.7)
    cover.paste((4, 8, 18), mask=shade)
    cover.paste(title, mask=title)
    reduce(cover).save(HERE / "resources/pursuit/Cover.png", optimize=True)


def id_list(name, ids):
    parts = [ids[i:i + IDS_PER_FUNCTION] for i in range(0, len(ids), IDS_PER_FUNCTION)]
    lines = []
    for n, part in enumerate(parts):
        lines += [f"    function {name}{n}() as Array<ResourceId> {{",
                  f"        return [{', '.join('Rez.Drawables.' + rid for rid in part)}];", "    }", ""]
    joined = f"{name}0()" + "".join(f".addAll({name}{n}())" for n in range(1, len(parts)))
    return lines + [f"    function {name}() as Array<ResourceId> {{", f"        return {joined};", "    }"]


def main():
    parser = argparse.ArgumentParser(description="Build the opening film's pictures from shutter.py's slices.")
    parser.add_argument("slices", type=Path, nargs="?")
    parser.add_argument("--cover", type=Path, help="cover.py's render; builds the loading screen")
    args = parser.parse_args()
    noise = blue_noise()
    reduce = lambda image: grained(image, noise)
    if args.cover:
        loading_screen(args.cover, reduce)
    if not args.slices:
        return
    source = Shutter(args.slices, args.slices / "linear.f16")
    out = HERE / "resources/pursuit/film"
    shutil.rmtree(out, ignore_errors=True)
    out.mkdir(parents=True)
    title_first, title_end = TITLE_MS * FPS // 1000, TITLE_END_MS * FPS // 1000
    pictures, titles = [], []
    for k in range(COUNT):
        image = source.frame(FPS, k)
        pictures.append(f"Film{k:03d}")
        picture = image if k < SHARP else image.resize((SCREEN // 2, SCREEN // 2), Image.LANCZOS)
        reduce(picture).save(out / f"{pictures[-1]}.png", optimize=True)
        if title_first <= k < title_end:
            titles.append(f"Title{k:03d}")
            reduce(title_strip(image, reduce)).save(out / f"{titles[-1]}.png", optimize=True)
    (out / "film.xml").write_text("<resources>\n" + "".join(
        f'    <bitmap id="{rid}" filename="{rid}.png" automaticPalette="true" dithering="none"/>\n'
        for rid in pictures + titles) + "</resources>\n")
    (HERE / "intro/pictures/PursuitPictures.mc").write_text("\n".join([
        "import Toybox.Lang;", "", "// Written by film.py.", "module PursuitPictures {",
        f"    const FPS = {FPS};", f"    const SHARP = {SHARP};", f"    const TITLE_FIRST = {title_first};",
        f"    const TITLE_X = {TITLE_BOX[0]};", f"    const TITLE_Y = {TITLE_BOX[1]};", "",
        *id_list("pictures", pictures), "", *id_list("titles", titles), "}", ""]))
    print(f"{len(pictures)} pictures at {FPS} fps, {len(titles)} title strips, "
          f"{sum(p.stat().st_size for p in out.iterdir()) / 1e6:.1f} MB")


if __name__ == "__main__":
    main()
