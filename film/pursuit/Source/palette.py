import subprocess
from pathlib import Path

import numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter

from reel import COUNT, RATE, TARGETS


def screen(size):
    bayer = np.array([[0, 2], [3, 1]], dtype=np.float32)
    for _ in range(2):
        bayer = np.block([[4 * bayer, 4 * bayer + 2], [4 * bayer + 3, 4 * bayer + 1]])
    repeat = (size + 7) // 8
    return np.tile((bayer + 0.5) / 32 - 1, (repeat, repeat))[:size, :size]


def adjusted(rgb, pattern, frame):
    mean = rgb.mean(axis=2)
    level = mean / 255.0
    bias = np.array([3.3, 0.95, 4.65], np.float32)
    gate = np.clip((mean - 1.5) / 7.0, 0.0, 1.0)
    edges = gaussian_filter(abs(mean - gaussian_filter(mean, 1.1)), 1.0)
    smooth = 1.0 / (1.0 + (edges / 9.0) ** 1.55)
    amount = 6.2 if frame < 109 or frame >= 649 else 9.0
    flats = np.clip((smooth - 0.47) * 2.8, 0.0, 1.0)
    envelope = (4 * level * (1.0 - level)) ** 0.4 * (0.14 + 0.86 * smooth)
    rgb += gate[:, :, None] * (bias + (pattern * amount * flats * envelope)[:, :, None])
    return np.clip(rgb.round(), 0.0, 255.0).astype("uint8")


def sample_frames(rate):
    period = 1000 // rate
    duration = COUNT * 1000 // RATE
    if duration % period or rate > RATE:
        raise ValueError("The encoded frame interval must divide the clip duration exactly")
    return [1 + round(t * RATE / 1000) for t in range(0, duration, period)]


def layer_video(source: Path, yuv: Path, rate: int):
    width, height = TARGETS["watch"]
    matrix = screen(width)
    filt = "scale=iw:ih:flags=lanczos+accurate_rnd+full_chroma_int:in_range=pc:out_range=pc:out_color_matrix=bt601,format=yuv420p"
    args = [
        "ffmpeg",
        "-loglevel",
        "error",
        "-nostdin",
        "-y",
        "-filter_threads",
        "4",
        "-f",
        "rawvideo",
        "-s",
        f"{width}x{height}",
        "-r",
        str(rate),
        "-pix_fmt",
        "rgb24",
        "-i",
        "-",
        "-vf",
        filt,
        "-f",
        "yuv4mpegpipe",
        str(yuv),
    ]
    with subprocess.Popen(args, stdin=subprocess.PIPE) as proc:
        try:
            for f in sample_frames(rate):
                with Image.open(source / f"{f:04d}.png") as image:
                    data = np.array(image, dtype=np.float32)
                proc.stdin.write(adjusted(data, matrix, f).tobytes())
        finally:
            proc.stdin.close()
    if proc.returncode:
        raise subprocess.CalledProcessError(proc.returncode, args)
