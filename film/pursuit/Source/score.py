import json
from math import pi, sqrt
from pathlib import Path

import numpy as np
import soundfile as sf
from numpy import exp, sin, tanh
from scipy import signal
from scipy.ndimage import maximum_filter1d, uniform_filter1d

from motion import BURN, RATE

OUT = Path(__file__).resolve().parent.parent / "Audio"
OUT.mkdir(exist_ok=True, parents=True)
R = 48000
L = 16.5
N = int(L * R)
BEAT = 0.375
BAR = 4 * BEAT
TICK = BEAT / 4
TWO = 2 * pi
T = np.arange(N) / R
rng = np.random.default_rng(73737)


def empty():
    return np.zeros((N, 2))


motor, passby, steel, keys, guitar, beat, low, lead = map(lambda _: empty(), range(8))


def sec(n):
    return int(round(n * R))


def times(t):
    return np.arange(sec(t)) / R


def midi(k):
    return 440.0 * 2 ** ((k - 69) / 12)


def cosfade(x):
    return 0.5 - 0.5 * np.cos(pi * np.clip(x, 0.0, 1.0))


def shape(t, attack=0.003, release=0.036):
    return cosfade(t / attack) * cosfade((t[-1] - t) / release)


def blend(t, knots):
    return np.interp(t, [p[0] for p in knots], [p[1] for p in knots])


def ph(hz):
    return np.cumsum(hz) / R


def tone(c):
    return sin(TWO * c)


def noise(t):
    return rng.standard_normal(t.size)


def rms(x):
    return np.sqrt(np.mean(x * x) + 1e-16)


def filt(y, lo=0, hi=0, n=2):
    if lo:
        y = signal.sosfilt(signal.butter(n, lo, "high", fs=R, output="sos"), y, axis=0)
    if hi:
        y = signal.sosfilt(signal.butter(n, hi, "low", fs=R, output="sos"), y, axis=0)
    return y


def hiss(t, lo, hi, n=2):
    x = filt(noise(t), lo, hi, n)
    return x / rms(x)


def panstereo(x, p=0):
    p = np.clip(p, -1.0, 1.0)
    return np.stack((x * np.cos((1 + p) * pi * 0.25), x * np.sin((1 + p) * pi * 0.25)), axis=-1)


def write(track, at, x, pan=0, amp=1.0):
    i = sec(at)
    a = max(0, -i)
    j = max(0, i)
    n = min(x.shape[0] - a, N - j)
    if n <= 0:
        return
    v = panstereo(x, pan) if x.ndim == 1 else x
    track[j : j + n] += v[a : a + n] * amp


def delay(x, d):
    n = sec(d)
    return np.pad(x, ((n, 0), (0, 0)))[: len(x)]


def hall(x, time, width, hi, pr=0.012):
    t = times(time * 1.25)
    v = empty()
    for ch in (0, 1):
        wet = x[:, ch] * 0.85 + x[:, 1 - ch] * 0.29
        wave = filt(noise(t), 138, hi)
        ir = wave * (exp(-6 * t / time) + 0.35 * exp(-26 * t / time)) * cosfade(t / 0.026)
        ir /= np.sqrt((ir**2).sum())
        v[:, ch] = signal.oaconvolve(wet, ir)[:N]
    return delay(v, pr) * width


def air(at, dur, gain, f1, f2, pan=0, peakat=0.7, track=passby):
    t = times(dur)
    bell = cosfade(t / (peakat * dur)) * cosfade((dur - t) / ((1 - peakat) * dur))
    x = hiss(t, f1, f2, 3)
    x = x * (0.91 + 0.09 * filt(noise(t), 6, 43) * 8)
    if isinstance(pan, tuple):
        pan = np.linspace(pan[0], pan[1], len(x))
    write(track, at, bell * x * gain, pan)


def thud(at, gain=0.9, key=28, bus=beat):
    t = times(0.91)
    p = midi(key) * t + 5.7 * (1 - exp(-17 * t)) + 0.43 * (1 - exp(-119 * t))
    body = exp(-5.51 * t) * (0.82 * tone(p) + 0.32 * tone(p * 1.99) + 0.19 * tone(p * 3))
    pop = exp(-28 * t) * hiss(t, 116, 838)
    write(bus, at, tanh(body + 0.27 * pop) * gain * shape(t, 0.0017, 0.097))
    for i in (-1, 1):
        air(at + 0.011, 0.65, 0.12 * gain, 216, 2400, i * 0.53, 0.09, bus)


def kick(at, lvl=1):
    t = times(0.315)
    p = 53 * t + 3.21 * (1 - exp(-35 * t)) + 0.77 * (1 - exp(-374 * t)) + 0.38 * (1 - exp(-925 * t))
    a = 1.3 * tone(p) + 0.41 * tone(2 * p + 0.08) + 0.21 * tone(3 * p + 0.18) + 0.15 * tone(4 * p + 0.11)
    a = tanh(a * 1.9) * exp(-13 * t)
    pop = 0.55 * hiss(t, 1547, 7224) * exp(-409 * t) + 0.24 * hiss(t, 220, 346) * exp(-60 * t)
    write(beat, at, (a + pop) * shape(t, 0.00037, 0.036) * lvl)


def snare(at, lvl=1.0):
    t = times(0.367)
    p = 182 * t + 2.2 * (1 - exp(-47 * t))
    drum = tanh((tone(p) + 0.44 * tone(p * 1.573) + 0.33 * tone(p * 2.08)) * 1.8) * exp(-23.4 * t)
    x = 0.64 * drum + 0.40 * hiss(t, 1230, 11630) * exp(-16 * t) + 0.39 * hiss(t, 721, 2410) * exp(-31 * t)
    write(beat, at, x * shape(t, 0.00021, 0.071) * lvl)
    for k in range(4):
        clap = hiss(t, 1042, 5904)
        write(
            beat,
            at + 0.0084 * k + 0.0007 * k**2,
            clap * shape(t, 0.00035, 0.035) * lvl * 0.226 * exp(-61 * t),
            (-1) ** k * 0.54,
        )


def tom(at, nn, pan, vol):
    t = times(0.42)
    p = midi(nn) * t + 1.26 * (1 - exp(-33 * t))
    x = tone(p) + 0.52 * tone(1.593 * p) + 0.27 * tone(2.52 * p)
    a = exp(-12.1 * t) * tanh(x * 1.6) + 0.22 * hiss(t, 900, 2510) * exp(-43 * t)
    write(beat, at, a * shape(t, 0.00085, 0.068) * vol, pan)


def cym(at, dur, pan, gain, crash=False):
    t = times(dur)
    ring = (
        sum(
            tone((f + rng.uniform(-46, 51)) * t + 0.11 * tone(438 * t))
            for f in [3886, 5076, 5688, 7441, 8973, 11026, 12242, 14462]
        )
        * 0.103
    )
    x = 0.64 * hiss(t, 7018, 15220) + 0.25 * hiss(t, 4902, 9627) + ring
    if crash:
        x += 0.49 * hiss(t, 2615, 6710)
    x *= exp(-t * (4.75 / dur)) * (1 + sin(93 * t) * 0.083)
    write(beat, at, x * shape(t, 0.00048, 0.13 * dur) * gain, pan)


def bash(tick, vol):
    cym(tick * TICK, 1.62, -0.63, 0.295 * vol, True)
    cym(tick * TICK + 0.008, 1.44, 0.67, 0.21 * vol, True)


def osc(p):
    return np.mod(p, 1) * 2.0 - 1.0


def stack(at, dur, chord, lvl, attack=0.052, tail=0.17):
    t = times(dur + tail)
    e = cosfade(t / attack) * cosfade((dur + tail - t) / (tail + 0.05)) * (0.79 + 0.21 * exp(-4 * t))
    for sign in (-1, 1):
        s = np.zeros_like(t)
        for j, n in enumerate(chord):
            for d in (-0.004, 0.004):
                p = midi(n) * t * (1 + sign * 0.0026 + d) + 0.0074 * tone(4.16 * t + j * 0.26) + rng.random()
                s += osc(p) * (0.76 + 0.23 * cosfade(t / 0.32)) + 0.18 * tone(0.5 * p)
        s = tanh(0.32 * s)
        s = filt(s, 167, 2740, 3) * (0.39 + 0.61 * cosfade(t / 0.22))
        write(keys, at, s * e * lvl, sign * 0.79)


def bass(at, note, dur, lvl):
    t = times(dur + 0.045)
    f = midi(note)
    p = f * t + 0.13 * (1 - exp(-142 * t))
    fizz = 0.63 * osc(p * 2 + 0.07) + 0.31 * osc(p * 3 - 0.07) + 0.26 * tone(p * 4 + 0.21)
    drive = tanh(2.1 * (fizz + 0.39 * tone(p) + 0.21 * tone(p * 2)))
    drive = filt(drive, 97, 985, 3) + filt(drive, 1154, 2618, 2) * exp(-54 * t) * 0.47
    lo = tone(p) * 0.82 + 0.35 * tone(2 * p + 0.0)
    write(low, at, (lo + 0.57 * drive) * shape(t, 0.0019, 0.049) * exp(-1.71 * t) * lvl)


def grit(at, notes, duration, lvl, palm=False):
    t = times(duration + 0.066)
    for pan in (-1, 1):
        sound = np.zeros(len(t))
        detune = 1 + pan * 0.0028 + rng.uniform(-0.0011, 0.0011)
        for nn in notes:
            f = midi(nn)
            pos = rng.uniform(0.16, 0.242)
            excitation = 0.06 * tone(t * 4.4) * np.minimum(1.0, t * 1.74)
            start = rng.uniform(-0.2, 0.2)
            for n in range(1, 26):
                stiffness = sqrt(1 + 0.000081 * n * n)
                a = (1 / n**1.13) * sin(pi * pos * n) * sin(pi * 0.291 * n)
                hz = f * detune * n * stiffness
                p = t * hz + n * 0.066 * (1 - exp(-21 * t)) + n * excitation + start * n
                sound += a * tone(p) * exp(-t * (0.99 + 0.226 * n + (13.41 if palm else 0)))
        snap = hiss(t, 2168, 4685) * exp(-116 * t) * 0.083
        s = sound + snap
        s = s + 0.09 * tanh(7 * s)
        s = tanh(filt(s, 88, 4759) * 6.76)
        s = tanh(2.44 * filt(s, 157, 3955, 3))
        s = filt(s, 116, 4847, 4) + 0.31 * filt(s, 1071, 1489) - 0.23 * filt(s, 210, 473)
        if palm:
            s *= exp(-6.24 * t)
        write(guitar, at + (0.0022 if pan > 0 else 0.00063), s * shape(t, 0.00067, 0.076) * lvl, pan * 0.84)


def riff(at, nn, dur, gain, prev=None):
    t = times(dur + 0.061)
    f = midi(nn)
    push = 0 if prev is None else (midi(prev) - f) * 0.011 * (1 - exp(-t / 0.011))
    p = f * t + push + 0.039 * tone(5.81 * t) * cosfade((t - 0.039) / 0.159)
    for pan in (-1, 1):
        q = p * (1 + 0.0023 * pan) + 0.054 * pan
        a = osc(q) + 0.57 * tone(q * 0.5) + 0.29 * osc(2 * q + 0.032 * tone(t * 1.63))
        b = tanh(1.16 * (a + 0.062 * osc(3 * q + 0.38) + 0.18 * tone(4 * q + 0.2)))
        x = filt(b, 224, 4312, 3) + 0.21 * filt(b, 1670, 3800) * exp(-19 * t)
        amp = (0.745 + 0.27 * exp(-22 * t)) * (1 - 0.12 * tone(5.83 * t) * cosfade((t - 0.056) / 0.127))
        write(lead, at, x * shape(t, 0.0043, 0.067) * amp * gain, pan * 0.39)
    y = 0.53 * tone(p / 2) + 0.32 * tone(p + 0.026 * tone(2 * p)) + 0.19 * tone(1.5 * p)
    write(lead, at, tanh(1.72 * y) * gain * 0.74 * shape(t, 0.0024, 0.052))


def score():
    hook = [(0, 76, 3), (3, 71, 1.5), (6, 74, 2), (8, 76, 1.6), (10, 79, 3), (13, 78, 1), (14, 74, 2)]
    answer = [(0, 76, 5), (6, 74, 1.6), (8, 71, 2.6), (11, 67, 1), (12, 69, 2), (14, 71, 2)]
    climb = [(0, 71, 2), (2, 74, 1), (3, 79, 3), (6, 81, 2), (8, 83, 4), (12, 81, 1.6), (14, 79, 1.6)]
    thud(0.018, 0.82, 28)
    stack(-0.27, 1.513, [40, 47, 54, 59, 64, 67], 0.155, 0.91, 0.59)
    for s, n in [(-0.083, 28), (0.768, 28)]:
        bass(s, n, 0.59, 0.158)
    for i in range(7):
        cym(0.749 + i * TICK, 0.14, 0.33 * (-1) ** i, 0.044 + 0.011 * i)
    for i in (4, 7, 10, 12, 14):
        tom(TICK * i, 45 - i * 0.33, 0.14 * (-1) ** i, 0.133 + 0.019 * i)
    thud(TICK * 16, 0.776, 28)
    bash(16, 0.55)
    stack(1.44, 1.36, [40, 47, 52, 59, 66, 67], 0.159, 0.086, 0.318)
    for bar, (n, ch) in enumerate(
        [
            (40, [47, 52, 59, 64, 67]),
            (40, [47, 52, 59, 64, 67, 71]),
            (36, [48, 55, 60, 64, 71]),
            (43, [47, 50, 55, 59, 62, 67]),
            (38, [45, 50, 57, 62, 66, 69]),
            (45, [45, 52, 57, 59, 64, 67]),
        ],
        1,
    ):
        if bar != 1:
            stack(bar * BAR, 1.38 if bar != 6 else 0.563, ch, 0.134, 0.046, 0.191)
            bash(bar * 16, 0.726 if bar in (2, 4) else 0.54)
        steps = [0, 3, 6, 8, 11, 14] if bar % 2 else [0, 3, 6, 8, 10, 12, 14]
        for j in steps:
            if bar == 6 and j > 5:
                continue
            if bar == 1 and j >= 14:
                continue
            at = bar * BAR + j * TICK
            chord = (n, n + 7, n + 12)
            grit(at, chord, 0.174 if j % 4 else 0.249, 0.154 if not j % 4 else 0.193, j % 4 != 0)
        for j in (0, 2, 3, 5, 6, 8, 10, 11, 12, 14, 15):
            if bar == 6 and j > 5:
                continue
            if bar == 1 and j > 13:
                continue
            t = bar * BAR + j * TICK
            bass(
                t,
                n - (0 if j in (3, 11, 15) else 12),
                TICK * (1.56 if not j % 2 else 0.84),
                0.421 if j % 2 == 0 else 0.233,
            )
        for j in (0, 3, 6, 8, 10, 14):
            if bar == 6 and j > 6 or bar == 1 and j > 12:
                continue
            if j == 3 and bar in (1, 3):
                continue
            kick(bar * BAR + j * TICK, 1 if j % 4 == 0 else 0.764)
        for j in [4, 12] if bar < 6 else [4]:
            snare(bar * BAR + j * TICK, 0.911)
        for j in range(16):
            if bar == 6 and j > 4 or bar == 1 and j > 14:
                continue
            cym(
                bar * BAR + j * TICK + 0.003 * (j % 2),
                0.077 if j % 4 != 2 else 0.168,
                (-0.39 if j % 2 == 0 else 0.31),
                (0.102 if j % 2 else 0.172) * (0.83 if bar == 1 else 1),
            )
    for j, n in enumerate((47, 46, 44, 42, 38, 35)):
        tom(2.716 + j * 0.0451, n, 0.69 - j * 0.27, 0.28 + 0.019 * j)
    for s in [29, 30, 31]:
        snare(TICK * s, 0.241 + 0.083 * (s - 28))
    for bar, phrase in [
        (2, hook),
        (3, answer),
        (4, climb),
        (
            5,
            [
                (0, 78, 3),
                (3, 81, 2),
                (5, 76, 2.89),
                (8, 74, 2.8),
                (11, 71, 0.96),
                (12, 74, 1.85),
                (14, 78, 1.92),
            ],
        ),
        (6, [(0, 79, 2.92), (3, 83, 3.58)]),
    ]:
        last = None
        for j, n, d in phrase:
            riff(BAR * bar + j * TICK, n, TICK * d, 0.223, last)
            last = n
    thud(6.0, 0.533, 31)
    for j, n in enumerate([47, 48, 45, 43]):
        tom(8.624 + j * TICK, n, -0.44 + 0.31 * j, 0.173 + 0.026 * j)
    stack(9.523, 1.584, [45, 50, 54, 59, 64, 69], 0.148, 0.294, 0.679)
    riff(9.604, 81, 0.793, 0.109, 83)
    air(9.34, 0.946, 0.112, 743, 6708, (-0.65, 0.63), 0.383, keys)
    stack(10.89, 1.379, [36, 43, 52, 55, 59, 62, 67], 0.169, 0.367, 0.465)
    bass(10.55, 33, 0.694, 0.129)
    bass(11.25, 36, 1.347, 0.19)
    for j, n in [(0, 71), (2, 76), (4, 79), (7, 83), (10, 86), (13, 83), (16, 79), (20, 76), (22, 74)]:
        at = 10.484 + j * TICK
        t = times(1.161)
        p = t * midi(n) * (1 + 0.00085 * sin(TWO * 2.5 * t))
        sound = (tone(p) + 0.41 * tone(p * 0.501) + 0.18 * tone(2.004 * p)) * exp(-3.61 * t)
        sound += 0.391 * tone(3.01 * p) * exp(-9.22 * t)
        write(keys, at, sound * shape(t, 0.012, 0.332) * 0.091, 0.476 * sin(1.24 * j))
    stack(12.497, 0.811, [38, 45, 50, 57, 62, 66, 69], 0.138, 0.184, 0.327)
    air(11.875, 1.17, 0.115, 406, 8876, (0.54, -0.42), 0.836, keys)
    for i, j in enumerate([0, 2, 4, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15]):
        t = 12 + j * TICK
        tom(t, 48 - i * 1.009, -0.383 + 0.062 * i, 0.11 + 0.017 * i)
        if j in (0, 6, 10, 14):
            kick(t, 0.44 + 0.017 * j)
        if j in (9, 10, 12, 14, 15):
            snare(t, 0.158 + 0.052 * (j - 8))
    for i, n in enumerate([71, 74, 76, 78]):
        riff(12.749 + i * 2 * TICK, n, 1.87 * TICK, 0.114 + i * 0.009)
    for i, (j, root) in enumerate([(0, 36), (3, 38), (6, 35)]):
        at = 13.5 + j * TICK
        grit(at, [root, root + 7, root + 12], 0.232, 0.192)
        bass(at, root - 12, 0.216, 0.389)
        kick(at, 0.856)
        tom(at, 45 - i * 3.1, -0.57 + 0.61 * i, 0.275)
    for j, n, d in [(0, 79, 2.38), (3, 81, 2.54), (6, 78, 1.78)]:
        riff(13.5 + j * TICK, n, d * TICK, 0.164)
    lock = 14.25
    kick(lock, 1.033)
    snare(lock, 0.674)
    thud(lock, 0.817, 28)
    bash(152, 0.923)
    stack(lock, 1.173, [40, 47, 52, 55, 59, 62, 66], 0.213, 0.05, 0.778)
    bass(lock, 28, 1.258, 0.412)
    grit(lock, [40, 47, 52], 1.096, 0.173)
    riff(lock, 76, 0.885, 0.171, 78)
    for i, n in enumerate([71, 76, 79, 83, 86]):
        riff(lock + 0.019 + i * 0.026, n, 0.598 + i * 0.067, 0.042)
    stack(14.786, 0.754, [47, 52, 59, 66, 67, 76], 0.128, 0.25, 0.778)


score()


def latch(at, pitch, lvl, pan):
    t = times(0.237)
    spring = (
        sum(
            tone(k * pitch * t + 0.064 * exp(-76 * t)) * exp(-a * t)
            for k, a in ((1, 52), (1.49, 57), (2.62, 31), (3.7, 88), (5.56, 59))
        )
        * 0.094
    )
    strike = hiss(t, 1860, 9240) * 0.28 * exp(-273 * t) + 0.42 * hiss(t, 320, 2670) * exp(-127 * t)
    write(steel, at, (strike + spring) * lvl * shape(t, 0.000145, 0.021), pan)
    back = hiss(t, 101, 661) * exp(-89 * t) * 0.213 + tone(
        t * pitch * 0.38 + 0.48 * (1 - exp(-79 * t))
    ) * 0.31 * exp(-33 * t)
    write(steel, at + 0.0084, lvl * back * shape(t, 0.000225, 0.032), pan * 0.87)


def rotor():
    t = times(2.86)
    rate = blend(
        t,
        [
            (0, 4),
            (0.16, 6),
            (0.39, 18),
            (0.82, 63),
            (1.25, 115),
            (1.48, 177),
            (1.58, 144),
            (1.88, 132),
            (2.22, 157),
            (2.84, 221),
        ],
    )
    r = ph(rate)
    for j, a in enumerate(np.arange(1, int(r[-1]), 1)):
        i = int(np.searchsorted(r, a))
        if t[i] > 1.34:
            break
        latch(t[i], rng.uniform(982, 1351), 0.43 * exp(-t[i] * 1.74), 0.25 + 0.28 * sin(j * 0.78))
    for s in (-1, 1):
        flutter = 1.0 + 0.0013 * tone(32 * t) + 0.0041 * tone(6.41 * t + 0.1 * s) + 0.0083 * s
        f = ph(rate * flutter)
        p = f * 0.5
        n = hiss(t, 67, 656, 3)
        churn = n * (0.65 + 0.19 * tone(f * 2.88) + 0.19 * tone(5.79 * f + 0.16))
        saw = (
            0.55 * tone(p * 2)
            + 0.25 * tone(4.983 * p)
            + 0.19 * tone(p * 6)
            + 0.118 * tone(p * 9.012)
            + 0.083 * tone(13 * p)
        )
        spray = 0.28 * hiss(t, 2669, 5869, 2) * (0.5 + 0.27 * tone(6 * f) + 0.11 * tone(12 * f))
        blade = tone(f * 9 + 0.14 * tone(p)) + 0.32 * tone(f * 16.001) + 0.12 * tone(f * 22.36)
        blade *= 0.6 + 0.21 * tone(5.46 * t) + 0.19 * tone(22 * t)
        spin = 0.35 * tanh(saw * 1.5) + 0.36 * churn + 0.059 * blade + 0.32 * spray
        e = blend(
            t,
            [
                (0, 0),
                (0.06, 0.17),
                (0.27, 0.23),
                (0.89, 0.64),
                (1.21, 0.79),
                (1.47, 0.94),
                (1.53, 0.49),
                (2.15, 0.32),
                (2.32, 0.58),
                (2.71, 0.12),
                (2.86, 0),
            ],
        )
        write(motor, 0, spin * e * shape(t, 0.013, 0.02), 0.32 + s * 0.439)
    for i, d in enumerate((0.021, 0.087, 0.289, 0.37, 1.095, 1.155, 1.249, 1.353, 1.414)):
        latch(
            d, [922, 451, 521, 643, 1284, 836, 739, 532, 628][i], 0.716 if i < 4 else 0.437, (-1) ** i * 0.29
        )
    for i in range(5):
        latch(1.0 + 0.25 * i, 344 + 34 * i, 0.54, (i - 2) * 0.28)
    air(0.123, 0.33, 0.063, 673, 7853, 0.59, 0.06, steel)
    air(0.21, 1.31, 0.094, 388, 4923, (0.34, -0.47), 0.877)
    thud(1.309, 0.764, 32, motor)
    air(1.233, 0.62, 0.242, 51, 537, (0.28, -0.229), 0.261)
    air(1.239, 0.54, 0.133, 682, 7369, 0.06, 0.3)
    for s in (-1, 1):
        latch(2.237 + 0.009 * s, 422, 0.81, s * 0.72)
        air(2.16, 0.653, 0.141, 156, 980, s * 0.83, 0.29, steel)
        air(2.176, 0.728, 0.079, 1000, 4596, s * 0.71, 0.181, steel)
    thud(2.332, 0.722, 27, motor)


BURN_AT = (BURN - 1) / RATE
trajectory = np.loadtxt(OUT.parent / "Proof" / "motion.csv", skiprows=1, delimiter=",")
timeline = (trajectory[:, 0] - 1) / RATE
forwardMS = np.gradient(trajectory[:, 2], 1 / RATE)


def inrush():
    t = times(1.35)
    speed = np.interp(t + BURN_AT, timeline, forwardMS)
    fuel = cosfade(t / 0.066) * cosfade((1.35 - t) / 0.643)
    thud(BURN_AT + 0.013, 0.758, 30, motor)
    for side in (-1, 1):
        air(BURN_AT - 0.411, 0.38, 0.139, 229, 2058, (0.78 * side, 0.19 * side), 0.777, motor)
        air(BURN_AT - 0.247, 0.234, 0.067, 1875, 6740, 0.55 * side, 0.691, motor)
        at = BURN_AT + 0.023 + 0.009 * side
        turbulence = 1.0 + 0.084 * hiss(t, 7, 51) + 0.036 * hiss(t, 91, 180)
        blades = ph((54 + 0.711 * speed) * (1 + 0.012 * side))
        crackle = hiss(t, 231, 1325, 3) * 0.27 + hiss(t, 1751, 5412) * 0.041
        body = 0.48 * hiss(t, 64, 378) + 0.166 * tone(blades) + 0.087 * tone(2.032 * blades)
        flux = tanh(1.72 * body) * 0.417 + crackle * (0.617 + 0.162 * tone(blades * 1.5))
        swell = 0.34 + 0.824 * exp(-4.67 * t) + 0.003 * (speed - 62)
        write(motor, at, flux * fuel * turbulence * swell, side * 0.558)
        air(at, 0.62, 0.215, 85, 712, (0.25 * side, 0.92 * side), 0.195, passby)
        air(at + 0.15, 1.01, 0.084, 484, 3188, (0.3 * side, 0.97 * side), 0.491, passby)
        air(at + 0.368 + 0.085 * side, 0.423, 0.245, 88, 993, 0.91 * side, 0.294, passby)


def engines():
    for s in (-1, 1):
        t = times(14.81)
        jet = blend(
            t,
            [
                (0, 55),
                (0.397, 66),
                (0.689, 143),
                (0.925, 188),
                (1.17, 226),
                (1.23, 193),
                (1.622, 242),
                (1.88, 219),
                (2.62, 271),
                (2.983, 287),
                (3.112, 219),
                (3.76, 281),
                (4.36, 289),
                (4.64, 252),
                (4.96, 283),
                (5.217, 302),
                (5.66, 297),
                (6.05, 309),
                (6.52, 327),
                (6.75, 291),
                (7.24, 305),
                (7.78, 342),
                (8.133, 337),
                (8.328, 263),
                (8.88, 216),
                (9.72, 179),
                (10.41, 198),
                (11.063, 239),
                (11.328, 301),
                (11.445, 227),
                (11.749, 256),
                (12.322, 289),
                (12.453, 256),
                (12.97, 296),
                (13.56, 277),
                (14.81, 206),
            ],
        )
        clock = t + 1.515
        drive = np.interp(clock + 0.052, timeline, forwardMS)
        onset = clock - BURN_AT
        linked = cosfade((onset + 0.92) / 0.457) * cosfade((1.598 - onset) / 0.368)
        jet = jet * (1 - linked) + (67.1 + drive * 1.916) * linked
        jitter = (
            1.0 + 0.0091 * s + 0.0031 * tone((8.71 + s * 0.419) * t) + 0.0023 * tone((17.34 + s * 0.811) * t)
        )
        angle = ph(jet * jitter)
        rattle = 0.051 * tone(4.27 * t + 0.162 * s) + 0.036 * tone(19.21 * t) + 0.0117 * hiss(t, 18, 36)
        exhaust = hiss(t, 73, 1238, 2) * (
            0.571 + 0.137 * tone(angle) * tone(1.86 * angle) + 0.107 * tone(2.0 * angle)
        )
        rush = hiss(t, 511, 3154, 2) * (0.73 + 0.13 * tone(angle * 4.2) + 0.16 * tone(18.72 * t))
        body = 0
        for i, (order, amplitude) in enumerate(
            [
                (0.5, 0.88),
                (1, 0.93),
                (2, 0.61),
                (3, 0.37),
                (4, 0.21),
                (5.029, 0.23),
                (7.5, 0.106),
                (11.04, 0.092),
                (13.011, 0.06),
            ]
        ):
            body += tone(order * angle + rattle * (1.0 + order * 0.36) + i * 0.186) * amplitude
        run = tanh(0.87 * body + 0.16 * exhaust + 0.26 * osc(0.5 * angle))
        fan = 0.11 * tone(3.053 * angle + 0.11 * tone(10 * t)) + 0.063 * tone(
            6.12 * angle + 0.19 * tone(24 * t)
        )
        fan *= 1.65 + 1.04 * rattle
        grit = filt(run, 96, 2467) + fan
        acceleration = blend(
            t,
            [
                (0, 0),
                (0.19, 0.24),
                (0.749, 0.595),
                (0.94, 0.89),
                (1.66, 0.64),
                (2.27, 0.49),
                (2.98, 0.61),
                (3.727, 0.53),
                (4.41, 0.47),
                (4.62, 0.51),
                (5.43, 0.44),
                (5.87, 0.548),
                (6.336, 0.604),
                (6.67, 0.474),
                (7.345, 0.535),
                (7.806, 0.811),
                (8.138, 0.787),
                (8.367, 0.286),
                (9.247, 0.174),
                (9.802, 0.156),
                (10.398, 0.222),
                (11.089, 0.464),
                (11.302, 0.741),
                (11.429, 0.33),
                (11.62, 0.626),
                (11.985, 0.583),
                (12.42, 0.481),
                (12.703, 0.491),
                (13.325, 0.346),
                (14.023, 0.137),
                (14.81, 0),
            ],
        )
        acceleration *= 1 - 0.482 * cosfade((onset + 0.216) / 0.155) * cosfade((0.036 - onset) / 0.069)
        acceleration += 0.109 * cosfade(onset / 0.136) * cosfade((1.385 - onset) / 0.432)
        throttle = (0.58 * grit + 0.46 * exhaust + 0.125 * rush) * acceleration
        pan = s * 0.374 + 0.146 * tone(0.72 * t) + 0.173 * tone(0.54 * t + 0.227)
        write(motor, 1.515, throttle * shape(t, 0.029, 0.067), pan)
    for at in (2.696, 3.386, 4.538, 6.024, 8.19, 9.283, 12.838, 13.969):
        latch(at, 355 + rng.uniform(-35, 76), 0.396, rng.uniform(-0.3, 0.3))
        air(at, 0.32, 0.155, 78, 778, rng.uniform(-0.3, 0.3), 0.142, motor)
    t = times(3.71)
    torque = (
        0.65 * tone(59 * t + 0.29 * tone(5.575 * t)) + 0.153 * tone(121.45 * t) + 0.186 * hiss(t, 104, 706)
    )
    write(motor, 12.735, torque * shape(t, 0.03, 1.65) * 0.141)


def field():
    proof = OUT.parent / "Proof"
    grid = json.loads((proof / "flight.json").read_text())
    poses = np.asarray([r[3] for r in grid["motion"]])
    camera = np.asarray([r[2] for r in grid["motion"]])
    bank = np.radians(trajectory[:, 10])
    ticks = timeline
    assert len(poses) == len(ticks) == N // (R // RATE)
    listener = (
        0.74 * camera
        + 0.26 * poses[:, next(j for j, name in enumerate(grid["craft"]) if name.startswith("07"))]
    )
    voices = {
        "01": (178, 0.233),
        "14": (209, 0.221),
        "21": (151, 0.227),
        "36": (242, 0.211),
        "87": (188, 0.218),
    }
    for i, label in enumerate(grid["craft"]):
        if label.startswith("07"):
            continue
        note, gain = voices[label[:2]]
        craft = poses[:, i]
        emitted = ticks.copy()
        for _ in range(6):
            d = np.stack([np.interp(emitted, ticks, q) for q in craft.T], axis=-1) - listener
            dist = np.sqrt(np.sum(d * d, axis=1) + 4)
            emitted = ticks - dist / 343
        speed = np.linalg.norm(np.gradient(craft, 1 / RATE, axis=0), axis=1)
        hz = note * (0.33 + 0.00683 * np.interp(emitted, ticks, speed)) * np.gradient(emitted, 1 / RATE)
        f = ph(np.interp(T, ticks, hz) * (1 + 0.006 * tone(T * (5.41 + i * 0.27))))
        body = tanh(
            0.69 * tone(f)
            + 0.295 * tone(2 * f)
            + 0.28 * tone(3.011 * f)
            + 0.136 * tone(5.999 * f)
            + 0.166 * tone(f * 0.5)
        )
        whine = 0.11 * tone((i + 6.001) * f + 0.07 * tone(6.13 * T))
        rush = 0.358 * hiss(T, 112, 961) + 0.098 * hiss(T, 1191, 5612)
        distance = np.interp(T, ticks, dist)
        direction = np.interp(T, ticks, (d[:, 0] * np.cos(bank) + d[:, 2] * np.sin(bank)) / dist)
        fade = cosfade((T - 1.3) / 1.14) * cosfade((10.944 - T) / 1.87)
        write(
            passby, 0, (body + whine + rush) * gain * fade * (7 / (distance + 1.7)) ** 1.25, 0.92 * direction
        )


def metal():
    rotor()
    engines()
    field()
    for z in [2.604, 2.985, 3.23, 3.609, 3.747, 4.034, 4.31]:
        for s in (-1, 1):
            air(z - 0.086 + 0.008 * s, 0.196, 0.061, 139, 1708, s * 0.76, 0.377)
    for j in range(20):
        t = 5.914 + 0.168 * j
        air(t - 0.066, 0.19, 0.097, 124, 1004, sin(j * pi / 10) * 0.76, 0.388)
    tube = cosfade((T - 5.887) / 0.203) * cosfade((9.403 - T) / 0.221)
    voice = (motor + passby) * tube[:, None]
    reflections = (
        delay(voice[:, ::-1], 0.037) * 0.32 + delay(voice, 0.109) * 0.286 + hall(voice, 1.32, 0.45, 4670)
    )
    passby[:] += reflections
    air(8.68, 0.956, 0.136, 941, 4667, (-0.73, 0.71), 0.734)
    air(9.083, 0.881, 0.255, 41, 514, (-0.25, 0.26), 0.583)
    thud(9.599, 0.526, 29, passby)
    for s in (-1, 1):
        air(9.604, 1.187, 0.084, 711, 2813, s * 0.715, 0.165)
        air(9.863, 0.701, 0.074, 2521, 8791, s * 0.68, 0.601)
        air(10.07, 0.662, 0.117, 92, 744, s * 0.79, 0.487)
        air(10.375, 2.836, 0.092, 84, 521, s * 0.79, 0.547)
        air(10.473, 2.517, 0.044, 602, 5758, s * 0.57, 0.555)
        air(11.736, 1.742, 0.121, 74, 564, s * 0.51, 0.639)
        for j in range(6):
            at = 11.781 + 0.26 * j
            air(at - 0.088, 0.179, 0.048 + 0.006 * j, 404, 4931, s * 0.83, 0.469)
    air(12.533, 0.507, 0.183, 79, 794, (-0.31, 0.38), 0.659, steel)
    thud(12.885, 0.696, 29, steel)
    latch(12.91, 362, 0.37, -0.224)
    latch(12.938, 284, 0.326, 0.359)
    air(12.917, 0.381, 0.129, 618, 4105, (-0.56, 0.58), 0.173, steel)
    air(13.27, 0.736, 0.14, 87, 1408, (-0.42, 0.47), 0.447, steel)
    for j in range(6):
        air(13.572 + j * 0.09375, 0.156, 0.061, 284, 2607, (-1) ** j * 0.71, 0.37)
    arch = cosfade((T - 13.45) / 0.293) * cosfade((15.929 - T) / 1.12)
    voice = arch[:, None] * (motor + steel)
    passby[:] += delay(voice[:, ::-1], 0.057) * 0.256 + hall(voice, 1.724, 0.389, 5761)
    air(13.742, 0.774, 0.138, 135, 1623, (-0.62, 0.56), 0.643, steel)
    latch(14.232, 614, 0.766, -0.159)
    latch(14.259, 1051, 0.527, 0.254)
    air(14.105, 0.576, 0.046, 2319, 12861, (-0.47, 0.54), 0.38, steel)
    thud(14.242, 0.481, 25, steel)
    air(14.191, 1.829, 0.097, 71, 762, 0.15, 0.072, steel)
    for i, f in enumerate([391.8, 493.4, 657.7, 987.6, 1317.9, 2641.8, 3349.2]):
        t = times(2.167)
        strike = tone(f * t + 0.122 * exp(-69 * t)) * exp(-(3.46 + 0.44 * i) * t) * shape(t, 0.0015, 0.321)
        write(steel, 14.25 + 0.002 * i, strike * 0.026, (-1) ** i * 0.583)


metal()


def dynamics():
    saved = rng.bit_generator.state
    inrush()
    rng.bit_generator.state = saved
    duck = np.ones(N)
    for bn in [*range(8, 27), *range(33, 39)]:
        diff = T - bn * BEAT
        duck -= (diff >= 0) * 0.196 * exp(-np.maximum(diff, 0) * 16)
    duck = duck[:, None]
    loud = blend(
        T,
        [
            (0, 0.875),
            (1.2, 0.893),
            (2.2, 1.0),
            (2.94, 0.86),
            (3.12, 1.0),
            (3.505, 0.957),
            (3.703, 0.677),
            (3.791, 0.892),
            (4.251, 0.874),
            (4.875, 1.006),
            (5.92, 0.986),
            (6.52, 0.96),
            (8.873, 1),
            (9.594, 0.92),
            (9.912, 0.813),
            (10.68, 1.0),
            (12.371, 0.928),
            (12.863, 0.801),
            (13.19, 0.985),
            (14.185, 0.844),
            (14.25, 1.04),
            (15.66, 0.953),
            (16.5, 0.624),
        ],
    )[:, None]
    space = lead + delay(lead[:, ::-1], BEAT * 0.75) * 0.195 + delay(lead, BEAT * 1.5) * 0.117
    theme = keys * 1.05 + guitar * 0.96 + space * 1.28 + low * 0.946
    theme = theme * duck + hall(lead + 0.73 * keys + 0.685 * guitar, 2.153, 0.225, 8577)
    drums = beat + hall(beat, 0.814, 0.118, 8657)
    airRide = blend(
        T,
        [
            (0, 0.61),
            (0.33, 0.82),
            (1.243, 1.16),
            (1.42, 1.12),
            (1.51, 0.73),
            (2.27, 1.08),
            (2.95, 1.0),
            (3.21, 0.57),
            (3.454, 0.59),
            (3.702, 0.48),
            (3.756, 0.86),
            (4.091, 0.738),
            (4.32, 0.745),
            (4.46, 0.86),
            (4.85, 0.54),
            (5.19, 0.68),
            (5.5, 0.53),
            (5.924, 0.88),
            (6.18, 0.44),
            (7.562, 0.59),
            (8.61, 0.593),
            (9.32, 0.763),
            (9.61, 0.893),
            (9.941, 0.353),
            (10.765, 0.363),
            (11.339, 0.376),
            (12.489, 0.656),
            (12.889, 0.917),
            (13.562, 0.663),
            (14.24, 0.543),
            (15.573, 0.277),
            (16.50, 0.074),
        ],
    )[:, None]
    turbine = airRide * (motor + hall(motor, 0.634, 0.185, 4661))
    airtrack = (
        passby * (1 - 0.32 * cosfade((T - 5.92) / 0.23) * cosfade((9.36 - T) / 0.19))[:, None]
        + steel
        + hall(steel + passby, 0.968, 0.19, 7811)
    )
    gate = (
        shape(T, 0.015, 1.059)
        * blend(
            T,
            [
                (0, 0.48),
                (0.37, 0.74),
                (1.22, 0.83),
                (1.3, 1.16),
                (1.51, 0.84),
                (2.15, 0.7),
                (2.28, 1.06),
                (2.94, 0.87),
                (3.0, 1.05),
                (3.46, 0.983),
                (3.706, 0.776),
                (3.749, 1.096),
                (4.158, 1.0),
                (5.9, 0.959),
                (6.1, 1.08),
                (8.763, 0.997),
                (9.579, 1.069),
                (9.862, 0.786),
                (10.331, 0.808),
                (11.073, 0.68),
                (11.596, 0.731),
                (12.391, 0.882),
                (12.862, 1.045),
                (13.227, 0.924),
                (13.526, 1.0),
                (14.181, 0.812),
                (14.253, 1.116),
                (14.714, 0.981),
                (15.462, 0.841),
                (16.5, 0.608),
            ],
        )
    )[:, None]
    stems = {
        "01  Score": filt(theme, 33, 15977) * loud * gate,
        "02  Drums": filt(drums, 27, 16900) * gate * 0.845,
        "03  Turbines": filt(turbine, 42, 13533) * gate * 0.675,
        "04  Air and metal": filt(airtrack, 44, 16143) * gate * 0.765,
    }
    res = sum(stems.values())
    env = np.sqrt(uniform_filter1d(np.sum(res**2, axis=1) * 0.5, sec(0.112), mode="constant").clip(0))
    comp = (0.1 / np.maximum(env, 0.181)) ** 0.327
    comp = np.clip(comp, 0.454, 0.82)
    high = np.max(np.abs(res), axis=1) * comp
    limiter = 1.0 / np.maximum(1, maximum_filter1d(high, sec(0.025)) * 1.08)
    limiter = uniform_filter1d(limiter, sec(0.014))
    scale = (limiter * comp)[:, None]
    peak = np.abs(signal.resample_poly(res * scale, 4, 1, axis=0)).max()
    gain = 10 ** (-2.54 / 20) / peak
    scale *= gain
    result = np.zeros((N, 2), dtype=np.int32)
    prepared = []
    for name, track in stems.items():
        filename = OUT / (name + ".wav")
        final = track * scale
        pcm = np.rint(final * 2**23).astype("int32") * 256
        result += pcm
        sf.write(filename, pcm, R, "PCM_24")
        prepared.append(
            {
                "name": name,
                "rms": round(float(20 * np.log10(rms(final))), 3),
                "peak": round(float(20 * np.log10(np.max(np.abs(final)))), 3),
            }
        )
    sf.write(OUT / "Pursuit.wav", result, R, "PCM_24")
    print(prepared)
    print(
        "RMS",
        round(20 * np.log10(rms(result / 2.0**31)), 3),
        "Peak",
        round(float(np.max(np.abs(result / 2.0**31))), 3),
    )
    for start in range(int(2 * L)):
        s = slice(int(start * R * 0.5), int((start + 1) * R * 0.5))
        print(
            "%5.2fs" % (start * 0.5),
            *(round(float(20 * np.log10(max(1.0e-5, rms(st[s] * scale[s])))), 1) for st in stems.values()),
        )


dynamics()
