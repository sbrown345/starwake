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

RAW = 'automaticPalette="false" dithering="none"'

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
}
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

VARIANTS = [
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


def bitmap_xml(rid, filename, spec):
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
    count = master.count(spec["fps"])
    xml, ids = [], []
    for k in range(count):
        image = master.blended(spec["fps"], k) if spec.get("blend") else master.sample(spec["fps"], k)
        image = shrink(image, spec["side"])
        if spec.get("fmv"):
            image = fmv(image)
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
    used = {source for _, _, source, _ in VARIANTS} - {"POOL"}
    sets, motions = {}, {}
    for name, spec in FRAME_SETS.items():
        if name in used:
            print(f"frames {name}", flush=True)
            sets[name] = (cinema_set(args.pursuit / "Film/Pursuit-4K.mp4", name, spec, resources)
                          if spec.get("cinema") else frame_set(master, name, spec, resources))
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
