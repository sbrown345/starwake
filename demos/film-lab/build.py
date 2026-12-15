import argparse
import io
import os
from pathlib import Path
import shutil
import struct
import subprocess
import sys
import tempfile
import zipfile

import numpy as np
from PIL import GifImagePlugin, Image

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "starwake"))
from pursuit import palette_frame  # noqa: E402

SCREEN = 466
MASTER_FPS = 48
CLIP_START_MS = 6500
CLIP_MS = 2000

FRAME_SETS = {
    "J466": dict(side=466, fps=12, pack="jpg"),
    "J233": dict(side=233, fps=24, pack="jpg"),
    "J233s": dict(side=233, fps=16, pack="jpg"),
    "R233": dict(side=233, fps=24, pack="default"),
    "P233": dict(side=233, fps=24, pack="png"),
    "Y233": dict(side=233, fps=24, pack="yuv"),
    "S233": dict(side=233, fps=24, pack="default", sheet=2),
    "B233": dict(side=233, fps=20, pack="default", blend=True),
    "F156": dict(side=156, fps=24, pack="default", fmv=True),
}

MOTIONS = {
    "M20": dict(fps=20, compact=True, flags=["-p", "7", "-c", "6"]),
    "M24": dict(fps=24, compact=True, flags=["-p", "7", "-c", "6"]),
    "M24q": dict(fps=24, compact=False, flags=["-p", "7", "-c", "6"]),
    "M48": dict(fps=48, compact=True, flags=["-p", "7", "-c", "6"]),
    "M24p1": dict(fps=24, compact=True, flags=["-p", "1", "-c", "6"]),
    "M24r": dict(fps=24, compact=True, flags=["-p", "7", "-c", "6", "-r", "233x233"], side=233),
}

VARIANTS = [
    ("MM 20", "Monkey Motion 466, 80 colours, 20 fps (shipping)", "M20", {}),
    ("MM 24", "Monkey Motion 466, 80 colours, 24 fps", "M24", {}),
    ("MM 24 HQ", "Monkey Motion 466, 160 colours dithered, 24 fps", "M24q", {}),
    ("MM 48", "Monkey Motion 466, 80 colours, 48 fps", "M48", {}),
    ("MM 24 P1", "Monkey Motion 466, compression 1, 24 fps", "M24p1", {}),
    ("MM 24 233", "Monkey Motion encoded at 233, 24 fps", "M24r", {}),
    ("JPEG 466", "JPEG 466, colour build, as fast as it decodes", "J466", {}),
    ("JPEG 233 16", "JPEG 233, bilinear x2, 16 fps", "J233s", dict(smooth=True)),
    ("JPEG 233 C", "JPEG 233, bilinear x2, 24 fps, 12-frame cache", "J233", dict(smooth=True, cache=12)),
    ("RAW 233 PT", "Default packing 233, point x2, 24 fps", "R233", {}),
    ("RAW 233", "Default packing 233, bilinear x2, 24 fps", "R233", dict(smooth=True)),
    ("PNG 233", "PNG packing 233, bilinear x2, 24 fps", "P233", dict(smooth=True)),
    ("YUV 233", "YUV packing 233, bilinear x2, 24 fps", "Y233", dict(smooth=True)),
    ("SHEET 2x2", "Four 233 frames per bitmap, bilinear x2, 24 fps", "S233", dict(smooth=True)),
    ("RAW 233 C", "Default 233, bilinear x2, 24 fps, 12-frame cache", "R233", dict(smooth=True, cache=12)),
    ("BLEND 20 C", "Default 233, 20 fps, frames blended, 12-frame cache", "B233", dict(smooth=True, cache=12)),
    ("FMV 156", "156 px, 3-3-2 colour, ordered dither, point x3, 24 fps", "F156", {}),
]

BAYER = np.array([[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]], dtype=np.float32) / 16 - 0.5


class Master:
    def __init__(self, archive):
        self.zip = zipfile.ZipFile(archive)
        self.first = 1 + CLIP_START_MS * MASTER_FPS // 1000
        self.cache = {}

    def frame(self, offset):
        index = self.first + offset
        if index not in self.cache:
            with Image.open(io.BytesIO(self.zip.read(f"Frames/{index:04d}.png"))) as image:
                self.cache[index] = image.convert("RGB")
        return self.cache[index]

    def count(self, fps):
        return CLIP_MS * fps // 1000

    def sample(self, fps, k):
        return self.frame(round(k * MASTER_FPS / fps))

    def blended(self, fps, k):
        start, end = k * MASTER_FPS / fps, (k + 1) * MASTER_FPS / fps
        total = np.zeros((SCREEN, SCREEN, 3), dtype=np.float32)
        j = int(start)
        while j < end:
            weight = min(end, j + 1) - max(start, j)
            linear = (np.asarray(self.frame(j), dtype=np.float32) / 255) ** 2.2
            total += weight * linear
            j += 1
        total /= end - start
        return Image.fromarray(np.clip(total ** (1 / 2.2) * 255 + 0.5, 0, 255).astype(np.uint8))


def shrink(image, side):
    return image if side == SCREEN else image.resize((side, side), Image.LANCZOS)


def fmv(image):
    pixels = np.asarray(image, dtype=np.float32) / 255
    h, w, _ = pixels.shape
    noise = np.tile(BAYER, (h // 4 + 1, w // 4 + 1))[:h, :w, None]
    levels = np.array([7, 7, 3], dtype=np.float32)
    out = np.floor(pixels * levels + 0.5 + noise) / levels
    return Image.fromarray(np.clip(out * 255 + 0.5, 0, 255).astype(np.uint8))


def bitmap_xml(rid, filename, pack):
    if pack == "default":
        return f'<bitmap id="{rid}" filename="{filename}" automaticPalette="false" dithering="none"/>'
    return f'<bitmap id="{rid}" filename="{filename}" packingFormat="{pack}"/>'


def frame_set(master, name, spec, out):
    count = master.count(spec["fps"])
    images = []
    for k in range(count):
        image = master.blended(spec["fps"], k) if spec.get("blend") else master.sample(spec["fps"], k)
        image = shrink(image, spec["side"])
        images.append(fmv(image) if spec.get("fmv") else image)
    sheet = spec.get("sheet", 1)
    per = sheet * sheet
    xml, ids = [], []
    for b in range(0, count, per):
        side = spec["side"] * sheet
        canvas = Image.new("RGB", (side, side))
        for q, image in enumerate(images[b:b + per]):
            canvas.paste(image, ((q % sheet) * spec["side"], (q // sheet) * spec["side"]))
        rid = f"{name}_{b // per:03d}"
        canvas.save(out / f"{rid}.png")
        xml.append(bitmap_xml(rid, f"{rid}.png", spec["pack"]))
        ids.append(f"Rez.Drawables.{rid}")
    return count, xml, ids


def motion(master, name, spec, out, encoder):
    count = master.count(spec["fps"])
    with tempfile.TemporaryDirectory(prefix="film-lab-") as tmp:
        folder = Path(tmp)
        with (folder / f"{name}.gif").open("wb") as file:
            for k in range(count):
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
        subprocess.run([
            "bash", encoder, "-v", f"{name}.gif", "-d", "fenix9pro51mm", "-e", name, "-o", "media",
            "-f", str(spec["fps"]), "-q", "3", "-s", "3", "-w", *spec["flags"],
        ], cwd=folder, check=True)
        media = folder / "media"
        (clip,) = media.glob("*.mm")
        with clip.open("rb") as file:
            frames, w, h, interval, size = struct.unpack("<4xIHH4xH6xI", file.read(28))
        side = spec.get("side", SCREEN)
        if (frames, w, h, interval) != (count, side, side, 1000 // spec["fps"]):
            raise ValueError(f"{name}: unexpected animation {frames} x {w}x{h} at {interval} ms")
        if size != clip.stat().st_size:
            raise ValueError(f"{name}: header says {size} bytes, file has {clip.stat().st_size}")
        manifest = media / f"{name}.mmm"
        manifest.write_text(manifest.read_text().replace(str(folder) + os.sep, ""))
        for path in [manifest, clip]:
            shutil.copyfile(path, out / path.name)
        return count, f'<animation filename="{name}.mmm" id="{name}"/>', size


def monkey_c(variants, sets, motions):
    lines = [
        "import Toybox.Lang;", "", "module Lab {",
        f"    const CLIP_START_MS = {CLIP_START_MS};",
        f"    const CLIP_MS = {CLIP_MS};",
        f"    const COUNT = {len(variants)};", "",
        "    function variant(i as Number) as Dictionary {",
    ]
    for i, (label, detail, source, opts) in enumerate(variants):
        if source in motions:
            spec, (count, _, _) = MOTIONS[source], motions[source]
            body = (f':kind => 0, :anim => Rez.Drawables.{source}, :fps => {spec["fps"]}, '
                    f':count => {count}, :side => {spec.get("side", SCREEN)}')
        else:
            spec = FRAME_SETS[source]
            body = (f':kind => 1, :set => {list(sets).index(source)}, :fps => {spec["fps"]}, '
                    f':count => {sets[source][0]}, :side => {spec["side"]}, :sheet => {spec.get("sheet", 1)}, '
                    f':smooth => {"true" if opts.get("smooth") else "false"}, :cache => {opts.get("cache", 0)}')
        keyword = "if" if i == 0 else "} else if"
        lines.append(f"        {keyword} (i == {i}) {{")
        lines.append(f'            return {{:name => "{label}", :detail => "{detail}", {body}}};')
    lines += ["        }", "        return {};", "    }", "",
              "    function frames(set as Number) as Array<ResourceId> {"]
    for i, (name, (_, _, ids)) in enumerate(sets.items()):
        keyword = "if" if i == 0 else "} else if"
        lines.append(f"        {keyword} (set == {i}) {{")
        lines.append(f"            return [{', '.join(ids)}];")
    lines += ["        }", "        return [];", "    }", "}", ""]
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
    master = Master(args.pursuit / "Watch/Pursuit-466-RGB.zip")
    used = {source for _, _, source, _ in VARIANTS}
    sets, motions = {}, {}
    for name, spec in FRAME_SETS.items():
        if name in used:
            print(f"frames {name}", flush=True)
            sets[name] = frame_set(master, name, spec, resources)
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


if __name__ == "__main__":
    main()
