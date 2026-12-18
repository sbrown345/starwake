import argparse
import io
import os
from pathlib import Path
import shutil
import struct
import subprocess
import tempfile
import zipfile

from imagequant import quantize_raw_rgba_bytes
from PIL import GifImagePlugin, Image


HERE = Path(__file__).resolve().parent
SIDE = 466
DURATION_MS = 16500
MASTER_FPS = 48
COMPACT_MAX_BYTES = 26_900_000


def palette_frame(image, compact=False):
    pixels, rgba = quantize_raw_rgba_bytes(
        image.convert("RGBA").tobytes(), SIDE, SIDE,
        dithering_level=0 if compact else 0.68, max_colors=80 if compact else 160,
    )
    frame = Image.frombytes("P", (SIDE, SIDE), pixels)
    bias = (2, 1, 2)
    palette = bytes(min(255, value + bias[i % 4]) for i, value in enumerate(rgba) if i % 4 < 3)
    frame.putpalette(palette)
    return frame


def frames(archive, folder, fps):
    step = 1000 // fps
    with zipfile.ZipFile(archive) as source, (folder / "Pursuit.gif").open("wb") as file:
        for ms in range(0, DURATION_MS, step):
            index = 1 + round(ms * MASTER_FPS / 1000)
            with Image.open(io.BytesIO(source.read(f"Frames/{index:04d}.png"))) as image:
                if image.size != (SIDE, SIDE):
                    raise ValueError(f"Unexpected frame size at {index}: {image.size}")
                frame = palette_frame(image, compact=fps == 20)
            if ms == 0:
                header, _ = GifImagePlugin.getheader(frame, info={"loop": 0})
                file.writelines(header)
            duration = (round((ms + step) / 10) - round(ms / 10)) * 10
            file.writelines(GifImagePlugin.getdata(
                frame, duration=duration, include_color_table=ms > 0, disposal=1,
            ))
        file.write(b";")


def motion(root, target, fps, encoder):
    with tempfile.TemporaryDirectory(prefix="starwake-film-") as tmp:
        folder = Path(tmp)
        frames(root / "Watch/Pursuit-466-RGB.zip", folder, fps)
        subprocess.run([
            "bash", encoder, "-v", "Pursuit.gif", "-d", "fenix9pro51mm", "-e", "PursuitIntro", "-o", "media",
            "-f", str(fps), "-p", "7", "-q", "3", "-c", "6", "-s", "3", "-w",
        ], cwd=folder, check=True)
        media = folder / "media"
        (clip,) = media.glob("*.mm")
        with clip.open("rb") as file:
            count, w, h, interval, size = struct.unpack("<4xIHH4xH6xI", file.read(28))
        if (w, h, interval) != (SIDE, SIDE, 1000 // fps) or interval * count != DURATION_MS:
            raise ValueError(f"Unexpected animation size or timing: {w}x{h} {count} x {interval} ms")
        if size != clip.stat().st_size:
            raise ValueError(f"Animation size mismatch: header says {size} bytes, got {clip.stat().st_size}")
        if fps == 20 and size > COMPACT_MAX_BYTES:
            raise ValueError(f"Compact animation exceeds {COMPACT_MAX_BYTES} bytes: {size}")
        manifest = media / "Pursuit.mmm"
        manifest.write_text(manifest.read_text().replace(str(folder) + os.sep, ""))
        for path in [manifest, media / "Pursuit.xml", clip]:
            shutil.copyfile(path, target / path.name)


def stem(root, target, name, first, second):
    subprocess.run([
        "ffmpeg", "-nostdin", "-loglevel", "error", "-y", "-i", root / "Audio" / first,
        "-i", root / "Audio" / second, "-filter_complex",
        "[0:a][1:a]amix=inputs=2:normalize=0,pan=mono|c0=.5*c0+.5*c1,highpass=f=67,volume=-1.6dB",
        "-ar", "48000", "-c:a", "libopus", "-b:a", "128k", "-application", "audio", "-vbr", "on",
        "-compression_level", "10", "-fflags", "+bitexact", "-flags:a", "+bitexact", target / f"Pursuit{name}.ogg",
    ], check=True)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("pursuit", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument(
        "--fps", type=int, choices=(20, 30, 40), default=20,
        help="20 for compact native motion, 30 or 40 for the dithered original",
    )
    parser.add_argument("--encoder", default="monkeym")
    parser.add_argument("--motion-only", action="store_true", help="Keep existing score and audio resources")
    args = parser.parse_args()
    args.output.mkdir(exist_ok=True, parents=True)
    if not args.motion_only:
        score = HERE / "resources/pursuit/score.xml"
        if args.output.resolve() != score.parent:
            shutil.copyfile(score, args.output / score.name)
        stem(args.pursuit, args.output, "Music", "01  Score.wav", "02  Drums.wav")
        stem(args.pursuit, args.output, "Fx", "03  Turbines.wav", "04  Air and metal.wav")
    motion(args.pursuit, args.output, args.fps, args.encoder)


if __name__ == "__main__":
    main()
