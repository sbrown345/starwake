import numpy as np
from imagequant import quantize_raw_rgba_bytes
from PIL import Image

NOISE_SIDE = 64
SPREAD_COST = 0.05
BIAS = (2, 1, 2)


def blue_noise(seed=7):
    n = NOISE_SIDE
    d = np.minimum(np.arange(n), n - np.arange(n))
    kernel = np.fft.rfft2(np.exp(-(d[:, None] ** 2 + d[None] ** 2) / (2 * 1.5 ** 2)))

    def density(on):
        return np.fft.irfft2(np.fft.rfft2(on.astype(float)) * kernel, s=(n, n))

    rng = np.random.default_rng(seed)
    start = np.zeros((n, n), bool)
    start.flat[rng.choice(n * n, n * n // 10, replace=False)] = True
    while True:
        tight = np.argmax(np.where(start, density(start), -np.inf))
        start.flat[tight] = False
        gap = np.argmin(np.where(start, np.inf, density(start)))
        start.flat[gap] = True
        if gap == tight:
            break
    rank = np.zeros(n * n)
    on = start.copy()
    for r in range(int(start.sum()) - 1, -1, -1):
        at = np.argmax(np.where(on, density(on), -np.inf))
        on.flat[at] = False
        rank[at] = r
    on = start.copy()
    for r in range(int(start.sum()), n * n):
        at = np.argmin(np.where(on, np.inf, density(on)))
        on.flat[at] = True
        rank[at] = r
    return ((rank + 0.5) / (n * n)).reshape(n, n).astype(np.float32)


def on_screen(rgb):
    r, g, b = (rgb[..., 0] >> 3), (rgb[..., 1] >> 2), (rgb[..., 2] >> 3)
    return np.stack([r << 3 | r >> 2, g << 2 | g >> 4, b << 3 | b >> 2], -1).astype(np.uint8)


def grained(image, noise, shift=(0, 0)):
    """256 colours; each pixel is one of the two palette colours that mix closest to it, picked by the noise."""
    w, h = image.size
    _, rgba = quantize_raw_rgba_bytes(image.convert("RGBA").tobytes(), w, h, dithering_level=0, max_colors=256)
    raw = np.frombuffer(bytes(rgba), np.uint8).reshape(-1, 4)[:, :3].astype(int)
    stored = np.minimum(raw + BIAS, 255).astype(np.uint8)
    shown = on_screen(stored).astype(np.float32)
    apart = shown[None] - shown[:, None]
    apart_sq = (apart ** 2).sum(-1)
    pixels = np.asarray(image.convert("RGB"), np.float32).reshape(-1, 3)
    pick = np.empty(len(pixels), np.uint8)
    rows = np.roll(noise, shift, (0, 1))
    threshold = np.tile(rows, (h // NOISE_SIDE + 1, w // NOISE_SIDE + 1))[:h, :w].reshape(-1)
    for a in range(0, len(pixels), 8192):
        x = pixels[a:a + 8192]
        far = (x ** 2).sum(1)[:, None] - 2 * x @ shown.T + (shown ** 2).sum(1)[None]
        near = far.argmin(1)
        base = far[np.arange(len(x)), near]
        gap = apart_sq[near]
        along = (base[:, None] + gap - far) / 2
        share = np.clip(along / np.maximum(gap, 1e-6), 0, 0.5)
        error = base[:, None] - 2 * share * along + share ** 2 * gap + SPREAD_COST * share * (1 - share) * gap
        other = error.argmin(1)
        mix = share[np.arange(len(x)), other]
        pick[a:a + 8192] = np.where(threshold[a:a + 8192] < mix, other, near)
    frame = Image.fromarray(pick.reshape(h, w), "P")
    frame.putpalette(stored.tobytes())
    return frame
