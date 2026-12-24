import subprocess
from pathlib import Path

import numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter


def screen(size):
    u = np.arange(size, dtype="float64")
    phase = u[:, None] * 0.06711056 + u[None, :] * 0.00583715
    return (2.0 * ((52.982 * (phase % 1.0)) % 1.0) - 1.0).astype("float32")


def adjusted(rgb, pattern, frame):
    mean = rgb.mean(axis=2)
    level = mean / 255.0
    bias = np.array([3.3, 0.95, 4.65], np.float32)
    gate = np.clip((mean - 1.5) / 7.0, 0.0, 1.0)
    edges = gaussian_filter(abs(mean - gaussian_filter(mean, 1.1)), 1.0)
    smooth = 1.0 / (1.0 + (edges / 9.0) ** 1.55)
    amount = 8.5 if frame < 73 else 8.0 if frame >= 433 else 14.0
    envelope = (4 * level * (1.0 - level)) ** 0.4 * (0.14 + 0.86 * smooth)
    rgb += gate[:, :, None] * (bias + (pattern * amount * envelope)[:, :, None])
    return np.clip(rgb.round(), 0.0, 255.0).astype("uint8")


def layer_video(source: Path, yuv: Path, rate: int):
    matrix = screen(466)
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
        "466x466",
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
            for n in range(12 * rate):
                f = min(576, 1 + (2 * n + 1) * 48 // (2 * rate))
                with Image.open(source / f"{f:04d}.png") as image:
                    data = np.array(image, dtype=np.float32)
                proc.stdin.write(adjusted(data, matrix, f).tobytes())
        finally:
            proc.stdin.close()
    if proc.returncode:
        raise subprocess.CalledProcessError(proc.returncode, args)
