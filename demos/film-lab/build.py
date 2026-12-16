import argparse
import io
import math
import os
from pathlib import Path
import shutil
import struct
import subprocess
import sys
import tempfile
import zipfile

import numpy as np
from imagequant import quantize_raw_rgba_bytes
from PIL import GifImagePlugin, Image

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "starwake"))
from pursuit import palette_frame  # noqa: E402
from grain import BIAS, NOISE_SIDE, blue_noise, grained  # noqa: E402

SCREEN = 466
MASTER_FPS = 48
MASTER_FRAMES = 792
INTRO = 17
SLICES = 1980
SLICE_FPS = 120
TITLE_MS = 13560
TITLE_END_MS = 16250
TITLE_BOX = (36, 97, 396, 80)
TITLE_FEATHER = 8
SHORT_MS = 9600
ENDING = 24
CLIP_START_MS = 6500
CLIP_MS = 2000

RAW = 'automaticPalette="false" dithering="none"'
PAL = 'automaticPalette="true" dithering="none"'


def film(fps):
    return fps * MASTER_FRAMES // MASTER_FPS


FRAME_SETS = {
    "J466": dict(side=466, fps=12, pack="jpg"),
    "J233s": dict(side=233, fps=16, pack="jpg"),
    "R233": dict(side=233, fps=24, pack="default"),
    "Z233": dict(side=233, fps=24, pack="default", attrs=RAW + ' compress="true"'),
    "A233": dict(side=233, fps=24, pack="default", attrs='automaticPalette="true"'),
    "P233": dict(side=233, fps=24, pack="png"),
    "Y233": dict(side=233, fps=24, pack="yuv"),
    "R184": dict(side=184, fps=24, pack="default", blend=True),
    "R160": dict(side=160, fps=24, pack="default"),
    "B233": dict(side=233, fps=20, pack="default", blend=True),
    "F156": dict(side=156, fps=24, pack="default", fmv=True, attrs='automaticPalette="true" dithering="none"'),
    "C466": dict(side=466, tall=233, fps=24, pack="default", cinema=True),
    "C311": dict(side=311, tall=156, fps=24, pack="default", cinema=True),
    "C233": dict(side=233, tall=117, fps=24, pack="default", cinema=True),
    "BP": dict(side=233, tall=117, wide=True, first=0, count=film(24), fps=24, palette="none"),
    "BY": dict(side=233, tall=117, wide=True, first=0, count=film(24), fps=24, pack="yuv", smooth=True),
    "BP30": dict(side=233, tall=117, wide=True, first=0, count=film(30), fps=30, palette="none"),
    "PF20": dict(side=233, first=0, count=film(20), fps=20, palette="none"),
    "IN": dict(side=466, first=0, count=INTRO, fps=24, palette="none"),
    "END": dict(side=466, tall=233, wide=True, first=film(24) - ENDING, count=ENDING, fps=24, palette="none"),
}
for spec in FRAME_SETS.values():
    spec.setdefault("pack", "default")
    if "first" in spec:
        spec["blend"] = True
for rate in (20, 23, 24):
    first = TITLE_MS * rate // 1000
    FRAME_SETS[f"S{rate}"] = dict(side=233, first=0, count=film(rate), fps=rate, palette="none", shutter=True)
    FRAME_SETS[f"I{rate}"] = dict(side=466, first=0, count=INTRO, fps=rate, palette="none", shutter=True)
    FRAME_SETS[f"TITLE{rate}"] = dict(side=466, first=first, count=TITLE_END_MS * rate // 1000 - first, fps=rate, palette="none",
                                  shutter=True, title=True)
for look, letter in (("still", "G"), ("moving", "M")):
    for name in ("S23", "I23", "TITLE23"):
        FRAME_SETS[name + letter] = dict(FRAME_SETS[name], grain=look)
SHORT_30 = SHORT_MS * 30 // 1000
FRAME_SETS["S30"] = dict(side=233, first=0, count=SHORT_30, fps=30, palette="none", shutter=True)
FRAME_SETS["SB30"] = dict(side=233, tall=117, first=0, count=SHORT_30, fps=30, palette="none", shutter=True, band=True)
CINEMA_CROP = "crop=iw:iw/2"

GIF_FLAGS = ["-p", "7", "-c", "6", "-q", "3"]
TRUE_FLAGS = ["-p", "1", "-c", "6", "-q", "3"]
MOTIONS = {
    "M20": dict(fps=20, compact=True, flags=GIF_FLAGS),
    "M24": dict(fps=24, compact=True, flags=GIF_FLAGS),
    "M24q": dict(fps=24, compact=False, flags=GIF_FLAGS),
    "M48": dict(fps=48, compact=True, flags=GIF_FLAGS),
    "T24": dict(fps=24, y4m=True, flags=TRUE_FLAGS),
    "T24x2": dict(fps=24, y4m=True, double=True, flags=TRUE_FLAGS),
}

VARIANTS_V3 = [
    ("MM 20", "Monkey Motion 466, 80 colours, 20 fps (shipping)", "M20", {}),
    ("MM 24", "Monkey Motion 466, 80 colours, 24 fps", "M24", {}),
    ("MM 24 HQ", "Monkey Motion 466, 160 colours dithered, 24 fps", "M24q", {}),
    ("MM 48", "Monkey Motion 466, 80 colours, 48 fps", "M48", {}),
    ("MM TRUE", "Monkey Motion from true-colour Y4M, compression 1, 24 fps", "T24", {}),
    ("MM TRUE 2X", "True-colour Y4M from 233 doubled, compression 1, 24 fps", "T24x2", {}),
    ("JPEG 466", "JPEG 466, colour build, as fast as it decodes", "J466", {}),
    ("JPEG 233 16", "JPEG 233, bilinear x2, 16 fps", "J233s", dict(smooth=True)),
    ("RAW 233 PT", "Default packing 233, point x2, 24 fps", "R233", {}),
    ("RAW 233", "Default packing 233, bilinear x2, 24 fps", "R233", dict(smooth=True)),
    ("RAW 233 Z", "Default 233 compressed, bilinear x2, 24 fps", "Z233", dict(smooth=True)),
    ("PAL8 233", "256-colour palette 233, point x2, 24 fps", "A233", {}),
    ("PNG 233", "PNG packing 233, bilinear x2, 24 fps", "P233", dict(smooth=True)),
    ("YUV 233", "YUV packing 233, bilinear x2, 24 fps", "Y233", dict(smooth=True)),
    ("RAW 184", "Default 184, pairs blended, bilinear, 24 fps", "R184", dict(smooth=True)),
    ("RAW 233 C", "Default 233, bilinear x2, 24 fps, 20-frame cache refilled", "R233", dict(smooth=True, cache=20, refill=True)),
    ("BURST 233", "Default 233, first 20 frames preloaded, rest decoded live", "R233", dict(smooth=True, cache=20)),
    ("PRELOAD 160", "Default 160, all 48 frames preloaded, bilinear, 24 fps", "R160", dict(smooth=True, cache=48)),
    ("HOLD 233", "Default 233, all 48 frames decoded and held, bilinear x2, 24 fps", "R233", dict(smooth=True, hold=True)),
    ("BLEND 20 C", "Default 233, 20 fps, frames blended, 20-frame cache", "B233", dict(smooth=True, cache=20, refill=True)),
    ("FMV 156", "156 px, 3-3-2 colour, ordered dither, point x3, 24 fps", "F156", {}),
    ("CINE 466", "2:1 band from the 4K film, 466x233 at 1:1, 24 fps", "C466", {}),
    ("CINE 311", "2:1 band 311x156, bilinear x1.5, 24 fps", "C311", dict(smooth=True)),
    ("CINE 233", "2:1 band 233x117, bilinear x2, 24 fps", "C233", dict(smooth=True)),
    ("HOLD CINE 466", "2:1 band 466x233, all 48 frames held, 1:1, 24 fps", "C466", dict(hold=True)),
    ("HOLD CINE 311", "2:1 band 311x156, all 48 frames held, bilinear x1.5", "C311", dict(smooth=True, hold=True)),
    ("POOL", "Fills the graphics pool with 233 buffers and counts them", "POOL", {}),
]



def story(middle):
    end = film(24) - ENDING
    return [(0, INTRO, "IN", 1), (INTRO, end, middle, 0), (end, film(24), "END", 1)]


VARIANTS_V5 = [
    ("STORY OLD", "Sharp intro and ending, PAL band, v4 timing, 24 fps", "FILM", dict(segs=story("BP"), fps=24, paced=False)),
    ("STORY PAL", "The same pictures, loaded ahead and shown on time", "FILM", dict(segs=story("BP"), fps=24, ahead=12)),
    ("STORY YUV", "YUV band with smooth scaling, shown on time", "FILM", dict(segs=story("BY"), fps=24, ahead=12)),
    ("BAND 30", "PAL band all through, 30 fps, 150 preloaded", "FILM", dict(segs=[(0, film(30), "BP30", 0)], fps=30, ahead=150)),
    ("FULL 20", "Full screen PAL x2, steady 20 fps, 60 preloaded", "FILM", dict(segs=[(0, film(20), "PF20", 0)], fps=20, ahead=60)),
]



def sharp_start(fps, pre, ahead, look=""):
    return dict(segs=[(0, INTRO, f"I{fps}{look}", 1), (INTRO, film(fps), f"S{fps}{look}", 0)], fps=fps,
                pre=pre, ahead=ahead, title=f"TITLE{fps}{look}")


VARIANTS_V6 = [
    ("FULL 20", "Full screen, real motion blur, sharp start and title, 20 fps", "FILM", sharp_start(20, 30, 60)),
    ("FULL 24", "The same at 24 fps", "FILM", sharp_start(24, 30, 60)),
    ("FULL 30", "Full screen at 30 fps, first 9.6 s", "FILM",
     dict(segs=[(0, SHORT_30, "S30", 0)], fps=30, pre=66, ahead=66)),
    ("BAND 30", "Letterbox at 30 fps, first 9.6 s", "FILM",
     dict(segs=[(0, SHORT_30, "SB30", 0)], fps=30, pre=60, ahead=150)),
    ("FULL 24 SOFT", "FULL 24 with no sharp start or title", "FILM",
     dict(segs=[(0, film(24), "S24", 0)], fps=24, pre=60, ahead=60)),
]

VARIANTS_V7 = [
    ("FULL 24", "Full screen, sharp start and title, 24 fps", "FILM", sharp_start(24, 30, 60)),
    ("FULL 23", "The same at 23 fps", "FILM", sharp_start(23, 30, 60)),
    ("FULL 24 B", "FULL 24 again", "FILM", sharp_start(24, 30, 60)),
    ("FULL 23 B", "FULL 23 again", "FILM", sharp_start(23, 30, 60)),
]

VARIANTS = [
    ("GRAIN STILL", "23 fps, fine fixed grain against banding", "FILM", sharp_start(23, 30, 60, "G")),
    ("GRAIN MOVING", "23 fps, the grain changes every picture", "FILM", sharp_start(23, 30, 60, "M")),
]

BAYER = np.array([[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]], dtype=np.float32) / 16 - 0.5


class Master:
    def __init__(self, read):
        self.read = read
        self.cache = {}

    def frame(self, index):
        index = min(index, MASTER_FRAMES - 1)
        if index not in self.cache:
            self.cache[index] = self.read(index)
        return self.cache[index]

    def count(self, fps):
        return CLIP_MS * fps // 1000

    def sample(self, fps, k, first=None):
        first = CLIP_START_MS * fps // 1000 if first is None else first
        return self.frame(round((first + k) * MASTER_FPS / fps))

    def blended(self, fps, k, first=None):
        first = CLIP_START_MS * fps // 1000 if first is None else first
        start, end = (first + k) * MASTER_FPS / fps, (first + k + 1) * MASTER_FPS / fps
        total = None
        j = int(start)
        while j < end:
            weight = min(end, j + 1) - max(start, j)
            linear = (np.asarray(self.frame(j), dtype=np.float32) / 255) ** 2.2
            total = weight * linear if total is None else total + weight * linear
            j += 1
        total /= end - start
        return Image.fromarray(np.clip(total ** (1 / 2.2) * 255 + 0.5, 0, 255).astype(np.uint8))


def round_master(archive):
    source = zipfile.ZipFile(archive)

    def read(index):
        with Image.open(io.BytesIO(source.read(f"Frames/{index + 1:04d}.png"))) as image:
            return image.convert("RGB")
    return Master(read)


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


NOISE = blue_noise()


def reducer(spec, frame):
    if not spec.get("grain"):
        return lambda image: quantise(image, spec["palette"] == "dither")
    # The R2 sequence: neighbouring pictures get patterns far apart.
    shift = (0, 0) if spec["grain"] == "still" else tuple(int(frame * step % 1 * NOISE_SIDE) for step in (0.7549, 0.5698))
    return lambda image: grained(image, NOISE, shift)


def title_strip(image, reduce):
    x, y, w, h = TITLE_BOX
    soft = reduce(shrink(image, SCREEN // 2)).convert("RGB").resize((SCREEN, SCREEN), Image.NEAREST)
    edge = np.minimum.outer(np.minimum(np.arange(h), np.arange(h)[::-1]), np.full(w, SCREEN))
    edge = np.minimum(edge, np.minimum(np.arange(w), np.arange(w)[::-1])[None])
    mask = Image.fromarray((np.clip(edge / TITLE_FEATHER, 0, 1) * 255).astype(np.uint8))
    box = (x, y, x + w, y + h)
    return Image.composite(image.crop(box), soft.crop(box), mask)


def wide_master(film, folder):
    if not (folder / f"{MASTER_FRAMES - 1:04d}.png").exists():
        folder.mkdir(parents=True, exist_ok=True)
        subprocess.run([
            "ffmpeg", "-nostdin", "-loglevel", "error", "-y", "-i", str(film),
            "-vf", f"{CINEMA_CROP},scale={SCREEN}:{SCREEN // 2}:flags=lanczos",
            "-start_number", "0", str(folder / "%04d.png"),
        ], check=True)

    def read(index):
        with Image.open(folder / f"{index:04d}.png") as image:
            return image.convert("RGB")
    return Master(read)


def quantise(image, dither):
    w, h = image.size
    pixels, rgba = quantize_raw_rgba_bytes(
        image.convert("RGBA").tobytes(), w, h, dithering_level=1.0 if dither else 0, max_colors=256)
    frame = Image.frombytes("P", (w, h), pixels)
    frame.putpalette(bytes(min(255, value + BIAS[i % 4]) for i, value in enumerate(rgba) if i % 4 < 3))
    return frame


def shrink(image, side, tall=None):
    size = (side, tall or side)
    return image if image.size == size else image.resize(size, Image.LANCZOS)


def fmv(image):
    pixels = np.asarray(image, dtype=np.float32) / 255
    h, w, _ = pixels.shape
    noise = np.tile(BAYER, (h // 4 + 1, w // 4 + 1))[:h, :w, None]
    levels = np.array([7, 7, 3], dtype=np.float32)
    out = np.floor(pixels * levels + 0.5 + noise) / levels
    return Image.fromarray(np.clip(out * 255 + 0.5, 0, 255).astype(np.uint8))


def bitmap_xml(rid, filename, spec):
    if spec.get("palette"):
        return f'<bitmap id="{rid}" filename="{filename}" {PAL}/>'
    if spec["pack"] == "default":
        return f'<bitmap id="{rid}" filename="{filename}" {spec.get("attrs", RAW)}/>'
    return f'<bitmap id="{rid}" filename="{filename}" packingFormat="{spec["pack"]}"/>'


def cinema_set(film, name, spec, out):
    count = CLIP_MS * spec["fps"] // 1000
    subprocess.run([
        "ffmpeg", "-nostdin", "-loglevel", "error", "-y", "-ss", str(CLIP_START_MS / 1000), "-i", str(film),
        "-vf", f'fps={spec["fps"]},{CINEMA_CROP},scale={spec["side"]}:{spec["tall"]}:flags=lanczos',
        "-frames:v", str(count), "-start_number", "0", str(out / f"{name}_%03d.png"),
    ], check=True)
    rids = [f"{name}_{k:03d}" for k in range(count)]
    missing = [rid for rid in rids if not (out / f"{rid}.png").exists()]
    if missing:
        raise RuntimeError(f"{name}: ffmpeg wrote no {missing[0]}.png")
    return count, [bitmap_xml(rid, f"{rid}.png", spec) for rid in rids], [f"Rez.Drawables.{rid}" for rid in rids]


def frame_set(master, name, spec, out):
    count = spec.get("count") or master.count(spec["fps"])
    first = spec.get("first")
    xml, ids = [], []
    for k in range(count):
        if spec.get("shutter"):
            image = master.frame(spec["fps"], first + k)
        else:
            image = master.blended(spec["fps"], k, first) if spec.get("blend") else master.sample(spec["fps"], k, first)
        if spec.get("band"):
            image = image.crop((0, SCREEN // 4, SCREEN, SCREEN // 4 + SCREEN // 2))
        reduce = reducer(spec, (first or 0) + k) if spec.get("palette") else None
        image = title_strip(image, reduce) if spec.get("title") else shrink(image, spec["side"], spec.get("tall"))
        if spec.get("fmv"):
            image = fmv(image)
        if reduce:
            image = reduce(image)
        rid = f"{name}_{k:03d}"
        image.save(out / f"{rid}.png")
        xml.append(bitmap_xml(rid, f"{rid}.png", spec))
        ids.append(f"Rez.Drawables.{rid}")
    return count, xml, ids


def write_gif(master, spec, path):
    with path.open("wb") as file:
        for k in range(master.count(spec["fps"])):
            frame = palette_frame(master.sample(spec["fps"], k), compact=spec["compact"])
            if k == 0:
                header, _ = GifImagePlugin.getheader(frame, info={"loop": 0})
                file.writelines(header)
            start, end = round(k * 1000 / spec["fps"]), round((k + 1) * 1000 / spec["fps"])
            file.writelines(GifImagePlugin.getdata(
                frame, duration=max(10, (round(end / 10) - round(start / 10)) * 10),
                include_color_table=k > 0, disposal=1,
            ))
        file.write(b";")


def write_y4m(master, spec, path):
    ffmpeg = subprocess.Popen([
        "ffmpeg", "-nostdin", "-loglevel", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24",
        "-s", f"{SCREEN}x{SCREEN}", "-r", str(spec["fps"]), "-i", "-", "-pix_fmt", "yuv420p", str(path),
    ], stdin=subprocess.PIPE)
    for k in range(master.count(spec["fps"])):
        image = master.sample(spec["fps"], k)
        if spec.get("double"):
            image = shrink(image, SCREEN // 2).resize((SCREEN, SCREEN), Image.NEAREST)
        ffmpeg.stdin.write(image.tobytes())
    ffmpeg.stdin.close()
    if ffmpeg.wait() != 0:
        raise RuntimeError(f"ffmpeg failed writing {path}")


def motion(master, name, spec, out, encoder):
    count = master.count(spec["fps"])
    with tempfile.TemporaryDirectory(prefix="film-lab-") as tmp:
        folder = Path(tmp)
        video = folder / f"{name}.{'y4m' if spec.get('y4m') else 'gif'}"
        (write_y4m if spec.get("y4m") else write_gif)(master, spec, video)
        subprocess.run([
            "bash", encoder, "-v", video.name, "-d", "fenix9pro51mm", "-e", name, "-o", "media",
            "-f", str(spec["fps"]), "-s", "3", "-w", *spec["flags"],
        ], cwd=folder, check=True)
        media = folder / "media"
        (clip,) = media.glob("*.mm")
        with clip.open("rb") as file:
            frames, w, h, interval, size = struct.unpack("<4xIHH4xH6xI", file.read(28))
        if (frames, w, h, interval) != (count, SCREEN, SCREEN, 1000 // spec["fps"]):
            raise ValueError(f"{name}: unexpected animation {frames} x {w}x{h} at {interval} ms")
        if size != clip.stat().st_size:
            raise ValueError(f"{name}: header says {size} bytes, file has {clip.stat().st_size}")
        manifest = media / f"{name}.mmm"
        manifest.write_text(manifest.read_text().replace(str(folder) + os.sep, ""))
        for path in [manifest, clip]:
            shutil.copyfile(path, out / path.name)
        return count, f'<animation filename="{name}.mmm" id="{name}"/>', size


def title_fields(opts, sets):
    if "title" not in opts:
        return ""
    return (f':titleSet => {list(sets).index(opts["title"])}, :titleFirst => {FRAME_SETS[opts["title"]]["first"]}, '
            f':titleX => {TITLE_BOX[0]}, :titleY => {TITLE_BOX[1]}, ')


def monkey_c(variants, sets, motions):
    lines = [
        "import Toybox.Lang;", "", "module Lab {",
        f"    const CLIP_START_MS = {CLIP_START_MS};",
        f"    const CLIP_MS = {CLIP_MS};",
        f"    const COUNT = {len(variants)};", "",
        "    function variant(i as Number) as Dictionary {",
    ]
    for i, (label, detail, source, opts) in enumerate(variants):
        if source == "POOL":
            body = ":kind => 2, :fps => 24, :count => 0, :side => 233"
        elif source == "FILM":
            segs = ", ".join(f"[{a}, {b}, {list(sets).index(name)}, {mode}]" for a, b, name, mode in opts["segs"])
            body = (f':kind => 4, :fps => {opts["fps"]}, :paced => {"true" if opts.get("paced", True) else "false"}, '
                    f':count => {opts["segs"][-1][1]}, :ahead => {opts.get("ahead", 0)}, '
                    f':pre => {opts.get("pre", opts.get("ahead", 0))}, :start => 0, '
                    + title_fields(opts, sets) +
                    f':segs => [{segs}]')
        elif source == "CAP":
            count = sets[opts["set"]][0]
            body = f':kind => 3, :fps => 0, :count => {min(count, opts.get("count", count))}, :set => {list(sets).index(opts["set"])}'

        elif source in motions:
            spec, (count, _, _) = MOTIONS[source], motions[source]
            body = (f':kind => 0, :anim => Rez.Drawables.{source}, :fps => {spec["fps"]}, '
                    f':count => {count}, :side => {SCREEN}')
        else:
            spec = FRAME_SETS[source]
            body = (f':kind => 1, :set => {list(sets).index(source)}, :fps => {spec["fps"]}, '
                    f':count => {sets[source][0]}, :side => {spec["side"]}, :tall => {spec.get("tall", spec["side"])}, '
                    f':smooth => {"true" if opts.get("smooth") else "false"}, :cache => {opts.get("cache", 0)}, '
                    f':refill => {"true" if opts.get("refill") else "false"}, '
                    f':hold => {"true" if opts.get("hold") else "false"}')
        keyword = "if" if i == 0 else "} else if"
        lines.append(f"        {keyword} (i == {i}) {{")
        lines.append(f'            return {{:name => "{label}", :detail => "{detail}", {body}}};')
    lines += ["        }", "        return {};", "    }", "",
              "    function frames(set as Number) as Array<ResourceId> {"]
    for i, (name, (_, _, ids)) in enumerate(sets.items()):
        keyword = "if" if i == 0 else "} else if"
        lines.append(f"        {keyword} (set == {i}) {{")
        lines.append(f"            return frames{name}();")
    lines += ["        }", "        return [];", "    }", ""]
    # One function a set: monkeyc fails with "Invalid jump offset" on an if that jumps past them all.
    for name, (_, _, ids) in sets.items():
        lines += [f"    function frames{name}() as Array<ResourceId> {{", f"        return [{', '.join(ids)}];", "    }", ""]
    lines += [
              "    function setInfo(set as Number) as Array<Number> {"]
    for i, (name, _) in enumerate(sets.items()):
        spec = FRAME_SETS[name]
        keyword = "if" if i == 0 else "} else if"
        lines.append(f"        {keyword} (set == {i}) {{")
        lines.append(f'            return [{spec["side"]}, {spec.get("tall", spec["side"])}, '
                     f'{1 if spec.get("smooth") else 0}, {spec.get("first", 0)}];')
    lines += ["        }", "        return [0, 0, 0, 0];", "    }", "}", ""]
    return "\n".join(lines)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("pursuit", type=Path, help="Pursuit production folder with Watch/Pursuit-466-RGB.zip")
    parser.add_argument("--encoder", default="monkeym")
    args = parser.parse_args()
    gen = HERE / "bin/gen"
    resources = gen / "resources"
    resources.mkdir(parents=True, exist_ok=True)
    (gen / "source").mkdir(exist_ok=True)
    master = round_master(args.pursuit / "Watch/Pursuit-466-RGB.zip")
    used = {source for _, _, source, _ in VARIANTS} - {"POOL", "FILM", "CAP"}
    for _, _, source, opts in VARIANTS:
        used |= {seg[2] for seg in opts.get("segs", [])} | ({opts["set"]} if source == "CAP" else set())
        used |= {opts["title"]} if "title" in opts else set()
    specs = [FRAME_SETS[name] for name in used if name in FRAME_SETS]
    wide = (wide_master(args.pursuit / "Film/Pursuit-4K.mp4", HERE / "bin/wide")
            if any(spec.get("wide") for spec in specs) else None)
    shutter = Shutter(HERE / "bin/slices", HERE / "bin/slices/linear.f16") if any(spec.get("shutter") for spec in specs) else None
    sets, motions = {}, {}
    for name, spec in FRAME_SETS.items():
        if name in used:
            print(f"frames {name}", flush=True)
            sets[name] = (cinema_set(args.pursuit / "Film/Pursuit-4K.mp4", name, spec, resources)
                          if spec.get("cinema") else frame_set(shutter if spec.get("shutter") else wide if spec.get("wide") else master, name, spec, resources))
    for name, spec in MOTIONS.items():
        if name in used:
            print(f"motion {name}", flush=True)
            motions[name] = motion(master, name, spec, resources, args.encoder)
    xml = [line for _, x, _ in sets.values() for line in x] + [x for _, x, _ in motions.values()]
    (resources / "film.xml").write_text("<resources>\n    " + "\n    ".join(xml) + "\n</resources>\n")
    shutil.copyfile(HERE.parent / "starwake/resources/pursuit/PursuitMusic.ogg", resources / "PursuitMusic.ogg")
    (resources / "audio.xml").write_text(
        '<resources>\n    <audios>\n        <audio id="PursuitMusic" filename="PursuitMusic.ogg"/>\n'
        "    </audios>\n</resources>\n")
    (gen / "source/Lab.mc").write_text(monkey_c(VARIANTS, sets, motions))
    for name, (count, _, size) in motions.items():
        print(f"{name}: {count} frames, {size / 1e6:.2f} MB")
    for name, (count, _, ids) in sets.items():
        print(f"{name}: {count} frames, {len(ids)} resources")


if __name__ == "__main__":
    main()
