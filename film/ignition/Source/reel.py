import argparse
import json
import struct
import subprocess
import zipfile
from pathlib import Path

BASE = Path(__file__).resolve().parent.parent
RATE = 48
COUNT = 576
AUDIO = BASE / "Audio" / "Ignition.wav"
CUTS = (1, 73, 163, 217, 289, 379, 433)
TARGETS = {"round": (2160, 2160), "scope": (3840, 2160), "watch": (466, 466)}
NAMES = {"round": "Round", "scope": "4K", "watch": "466"}
INSERTS = {
    "full-circle": ("Pass", 201, 295, "optionalReplacement", "the continuous full circle"),
    "chase": ("Run", 73, 432, "optionalChase", "the single tracking shot from the lights to the aerial gate"),
}
TITLE = "Starwake Grand Prix • Ignition"
DOWNSAMPLE = "format=gbrp16le,zscale=transferin=iec61966-2-1:transfer=linear:rangein=full:range=full:matrixin=gbr:matrix=gbr:primariesin=bt709:primaries=bt709,format=gbrpf32le,zscale=w=466:h=466:filter=spline36,format=gbrpf32le,zscale=transferin=linear:transfer=iec61966-2-1:matrixin=gbr:matrix=gbr:primariesin=bt709:primaries=bt709:rangein=full:range=full:dither=error_diffusion,format=gbrp,format=rgb24"


def ffmpeg(*args):
    cmd = ["ffmpeg", "-nostdin", "-hide_banner", "-loglevel", "error", "-y", "-filter_threads", "4"]
    subprocess.run(cmd + list(map(str, args)), check=True)


def complete(image, size):
    if not image.is_file():
        return False
    with image.open("rb") as file:
        header = file.read(26)
        if len(header) < 26 or header[:8] != b"\x89PNG\r\n\x1a\n":
            return False
        file.seek(-12, 2)
        end = file.read(12)
    return end == bytes.fromhex("0000000049454e44ae426082") and struct.unpack(">IIBB", header[16:]) == (
        *size,
        8 if size[0] < 2000 else 16,
        2,
    )


def frames(folder, size, first, last):
    for n in range(first, last + 1):
        image = folder / f"{n:04d}.png"
        if not complete(image, size):
            raise ValueError(f"Expected a complete RGB image at {size} for {image}")
        yield image


def native(src, dest, first, last):
    if not 1 <= first <= last <= COUNT:
        raise ValueError("Invalid frame range")
    list(frames(src, TARGETS["round"], first, last))
    dest.mkdir(exist_ok=True, parents=True)
    ffmpeg(
        "-threads",
        4,
        "-framerate",
        RATE,
        "-start_number",
        first,
        "-i",
        src / "%04d.png",
        "-frames:v",
        last - first + 1,
        "-vf",
        DOWNSAMPLE,
        "-threads",
        4,
        "-compression_level",
        6,
        "-start_number",
        first,
        "-atomic_writing",
        1,
        dest / "%04d.png",
    )
    list(frames(dest, TARGETS["watch"], first, last))


def picture_filter(size):
    rgb = "gbrp16le" if size[0] >= 2000 else "gbrp"
    return (
        "format="
        + rgb
        + ",zscale=matrixin=gbr:matrix=709:rangein=full:range=limited:filter=spline36:dither=error_diffusion"
    )


def master(src, profile, quicktime=False, view=None):
    if view and profile != "watch":
        raise ValueError("Alternate cuts require the native watch profile")
    if profile == "watch" and quicktime:
        raise ValueError("Use the RGB frame archive for lossless watch output")
    list(frames(src, TARGETS[profile], 1, COUNT))
    if (src / "0577.png").is_file():
        raise ValueError("Remove frames after 576")
    folder = BASE / ("Masters" if quicktime else "Film")
    folder.mkdir(exist_ok=True)
    name = view.capitalize() if view else NAMES[profile]
    file = folder / ("Ignition-" + name + (".mov" if quicktime else ".mp4"))
    encode(src, file, profile, TARGETS[profile], 1, COUNT, AUDIO)


def insert(src, view):
    name, first, last, _, _ = INSERTS[view]
    size = TARGETS["round"]
    list(frames(src, size, first, last))
    if (src / f"{last + 1:04d}.png").exists():
        raise ValueError("Keep the insert sequence in a separate folder")
    directory = BASE / "Masters"
    directory.mkdir(exist_ok=True)
    encode(src, directory / ("Ignition-" + name + ".mov"), "round", size, first, last, AUDIO)


def timecode(first):
    seconds, sub = divmod(first - 1, RATE)
    return f"01:00:{seconds:02d}:{sub:02d}"


def encode(src, file, profile, size, first, last, sound):
    tmp = file.with_stem("." + file.stem)
    quicktime = file.suffix.lower() == ".mov"
    cuts = [(n - first) / RATE for n in CUTS if first < n <= last]
    window = f"atrim=start_sample={(first - 1) * 1000}:end_sample={last * 1000},asetpts=PTS-STARTPTS"
    args = [
        "-threads",
        4,
        "-framerate",
        RATE,
        "-start_number",
        first,
        "-i",
        src / "%04d.png",
        "-i",
        sound,
        "-map",
        "0:v:0",
        "-map",
        "1:a:0",
        "-af",
        window,
    ]
    if quicktime:
        args += [
            "-vf",
            picture_filter(size) + ",format=yuv444p10le",
            "-c:v",
            "prores_ks",
            "-profile:v",
            4,
            "-vendor",
            "apl0",
            "-threads",
            10,
            "-c:a",
            "pcm_s24le",
            "-timecode",
            timecode(first),
            "-movflags",
            "+write_colr",
        ]
    else:
        args += [
            "-vf",
            picture_filter(size) + ",format=yuv420p",
            "-c:v",
            "libx264",
            "-preset",
            "slow",
            "-profile:v",
            "high",
            "-threads",
            10,
            "-tune",
            "film",
            "-crf",
            9 if profile == "watch" else 12,
            "-g",
            96,
            "-keyint_min",
            1,
            "-force_key_frames",
            ",".join(f"{t:.8f}" for t in [0, *cuts]),
            "-c:a",
            "aac",
            "-b:a",
            "512k",
            "-aac_coder",
            "fast",
            "-aac_pns",
            "0",
            "-aac_is",
            "0",
            "-movflags",
            "+faststart",
        ]
    ffmpeg(
        *args,
        "-color_primaries",
        "bt709",
        "-color_trc",
        "iec61966-2-1",
        "-colorspace",
        "bt709",
        "-color_range",
        "tv",
        "-ar",
        48000,
        "-metadata",
        "title=" + TITLE + " / " + NAMES[profile],
        "-metadata",
        "artist=Starwake",
        tmp,
    )
    tmp.replace(file)
    print(file, file.stat().st_size, flush=True)


def collect(src, aperture=None, chase=None):
    path = BASE / "Watch" / "Ignition-466-RGB.zip"
    path.parent.mkdir(exist_ok=True)
    temporary = path.with_name("." + path.name)
    count = COUNT + 2
    with zipfile.ZipFile(temporary, "w", zipfile.ZIP_STORED, allowZip64=True) as archive:
        for p in frames(src, TARGETS["watch"], 1, COUNT):
            archive.write(p, "Frames/" + p.name)
        archive.write(AUDIO, "Ignition.wav")
        metadata = dict(
            title=TITLE,
            width=466,
            height=466,
            fps=48,
            firstFrame=1,
            lastFrame=576,
            cuts=CUTS,
            framePattern="Frames/%04d.png",
            color="sRGB",
            audio="Ignition.wav",
            sampleRate=48000,
            samplesPerFrame=1000,
        )
        for view, bank in (("full-circle", aperture), ("chase", chase)):
            _, first, last, key, description = INSERTS[view]
            folder = view.capitalize()
            if bank is None:
                continue
            for p in frames(bank, TARGETS["watch"], first, last):
                archive.write(p, folder + "/" + p.name)
            count += last - first + 1
            metadata[key] = dict(
                framePattern=folder + "/%04d.png",
                firstFrame=first,
                lastFrame=last,
                purpose=f"Replace frames {first} through {last} for {description}. Keep all other images and the audio unchanged.",
            )
        archive.writestr("Clip.json", json.dumps(metadata, indent=2))
    with zipfile.ZipFile(temporary) as z:
        assert len(z.namelist()) == count and z.testzip() is None
    temporary.replace(path)
    print(path, path.stat().st_size, flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    commands = parser.add_subparsers(dest="task", required=True)
    for kind in ("native", "encode", "archive", "insert"):
        cmd = commands.add_parser(kind)
        cmd.add_argument("source", type=Path)
        if kind == "native":
            cmd.add_argument("destination", type=Path)
            cmd.add_argument("--first", type=int, default=1)
            cmd.add_argument("--last", type=int, default=COUNT)
        if kind == "insert":
            cmd.add_argument("view", choices=list(INSERTS))
        if kind == "archive":
            cmd.add_argument("--full-circle", type=Path)
            cmd.add_argument("--chase", type=Path)
        if kind == "encode":
            cmd.add_argument("kind", choices=list(TARGETS))
            cmd.add_argument("--mov", action="store_true")
            cmd.add_argument("--view", choices=list(INSERTS))
    cfg = parser.parse_args()
    if cfg.task == "insert":
        insert(cfg.source, cfg.view)
    if cfg.task == "native":
        native(cfg.source, cfg.destination, cfg.first, cfg.last)
    if cfg.task == "encode":
        master(cfg.source, cfg.kind, cfg.mov, cfg.view)
    if cfg.task == "archive":
        collect(cfg.source, cfg.full_circle, cfg.chase)
