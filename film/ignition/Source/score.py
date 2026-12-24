from math import pi, sqrt
from pathlib import Path

import numpy as np
import soundfile as sf
from numpy import exp, sin, tanh
from scipy import signal
from scipy.ndimage import maximum_filter1d, uniform_filter1d

OUT = Path(__file__).resolve().parent.parent / "Audio"
OUT.mkdir(exist_ok=True, parents=True)
R = 48000
L = 12.0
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
        ],
        1,
    ):
        if bar != 1:
            stack(bar * BAR, 1.38 if bar != 5 else 0.563, ch, 0.134, 0.046, 0.191)
            bash(bar * 16, 0.726 if bar in (2, 4) else 0.54)
        steps = [0, 3, 6, 8, 11, 14] if bar % 2 else [0, 3, 6, 8, 10, 12, 14]
        for j in steps:
            if bar == 5 and j > 5:
                continue
            if bar == 1 and j >= 14:
                continue
            at = bar * BAR + j * TICK
            chord = (n, n + 7, n + 12)
            grit(at, chord, 0.174 if j % 4 else 0.249, 0.154 if not j % 4 else 0.193, j % 4 != 0)
        for j in (0, 2, 3, 5, 6, 8, 10, 11, 12, 14, 15):
            if bar == 5 and j > 5:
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
            if bar == 5 and j > 6 or bar == 1 and j > 12:
                continue
            if j == 3 and bar in (1, 3):
                continue
            kick(bar * BAR + j * TICK, 1 if j % 4 == 0 else 0.764)
        for j in [4, 12] if bar < 5 else [4]:
            snare(bar * BAR + j * TICK, 0.911)
        for j in range(16):
            if bar == 5 and j > 4 or bar == 1 and j > 14:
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
    for bar, phrase in [(2, hook), (3, answer), (4, climb), (5, [(0, 78, 3), (3, 81, 2), (5, 76, 2)])]:
        last = None
        for j, n, d in phrase:
            riff(BAR * bar + j * TICK, n, TICK * d, 0.223, last)
            last = n
    thud(6.0, 0.533, 31)
    stack(8.104, 0.816, [45, 50, 54, 59, 64, 69], 0.15, 0.21, 0.54)
    riff(8.185, 74, 0.611, 0.105, 76)
    air(8.29, 0.71, 0.115, 701, 6718, (-0.6, 0.61), 0.963, keys)
    for i, j in enumerate((0, 3, 6, 7, 8, 9, 10)):
        t = 9.0 + j * TICK
        root = (36, 38, 35, 35, 35, 35, 35)[i]
        if j in (0, 3, 6):
            grit(t, [root, root + 7, root + 12], 0.19, 0.217)
            bass(t, root - 12, 0.152, 0.41)
            kick(t, 0.79)
        tom(t, 45 - i * 1.12, -0.74 + 0.24 * i, 0.411)
        if j > 6:
            snare(t, 0.293 + 0.078 * (j - 7))
    for j, n, d in [(0, 76, 2.65), (3, 79, 2.43), (6, 83, 2.24), (9, 78, 2.82)]:
        riff(9 + j * TICK, n, d * TICK, 0.184)
    lock = 10.125
    kick(lock, 1.15)
    snare(lock, 0.85)
    thud(lock, 1.0, 28)
    bash(108, 1.06)
    stack(lock, 1.388, [40, 47, 52, 55, 59, 62, 66], 0.193, 0.051, 0.362)
    bass(lock, 28, 1.386, 0.437)
    grit(lock, [40, 47, 52], 1.136, 0.189)
    riff(lock, 76, 0.642, 0.176, 78)
    for i, n in enumerate([71, 76, 79, 83, 86]):
        riff(lock + 0.014 + i * 0.023, n, 0.497 + i * 0.062, 0.045)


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
        latch(d, [922, 451, 521, 643, 1284, 836, 739, 532, 628][i], 0.716 if i < 4 else 0.437, (-1) ** i * 0.29)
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


def engines():
    for s in (-1, 1):
        t = times(7.854)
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
                (5.956, 309),
                (6.318, 339),
                (6.533, 341),
                (6.767, 269),
                (7.43, 236),
                (7.854, 202),
            ],
        )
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
                (6.336, 0.64),
                (6.66, 0.96),
                (6.79, 0.624),
                (7.01, 0.25),
                (7.53, 0.106),
                (7.724, 0.15),
                (7.854, 0),
            ],
        )
        throttle = (0.58 * grit + 0.46 * exhaust + 0.125 * rush) * acceleration
        pan = s * 0.374 + 0.146 * tone(0.72 * t) + 0.173 * tone(0.54 * t + 0.227)
        write(motor, 1.515, throttle * shape(t, 0.029, 0.067), pan)
    for at in (2.696, 3.386, 4.538, 6.024, 7.85):
        latch(at, 355 + rng.uniform(-35, 76), 0.396, rng.uniform(-0.3, 0.3))
        air(at, 0.32, 0.155, 78, 778, rng.uniform(-0.3, 0.3), 0.142, motor)
    t = times(2.961)
    torque = 0.65 * tone(59 * t + 0.29 * tone(5.575 * t)) + 0.153 * tone(121.45 * t) + 0.186 * hiss(t, 104, 706)
    write(motor, 9.0, torque * shape(t, 0.03, 0.61) * 0.176)


def fly(at, dur, note, gain, reverse=1, dist=1.0):
    t = times(dur)
    u = (t - dur * 0.5) / (dur * 0.13 * dist)
    radial = u / np.sqrt(1 + u * u)
    scale = 1 / (1 + u * u) ** 0.643
    p = ph(note * (1.0 - 0.335 * radial) * (0.992 + 0.004 * tone(6.44 * t)))
    turbines = (
        0.315 * tone(p)
        + 0.23 * tone(1.984 * p)
        + 0.128 * tone(p * 4.12)
        + 0.126 * tone(p * 5.941)
        + 0.043 * tone(p * 13.12)
    )
    v = tanh(turbines * 1.56 + 0.11 * osc(p))
    rush = hiss(t, 89, 979) * 0.43 + hiss(t, 840, 5307) * 0.124
    drive = (v + rush + tone(0.5 * p) * 0.25) * shape(t, 0.081, 0.11) * scale * gain
    write(passby, at - dur * 0.5, drive, radial * reverse * 0.875)
    air(at - 0.085, dur * 0.54, 0.059 * gain, 2046, 7712, reverse * 0.75, 0.16)


def metal():
    rotor()
    engines()
    for z in [2.604, 2.985, 3.23, 3.609, 3.747, 4.034, 4.31]:
        for s in (-1, 1):
            air(z - 0.086 + 0.008 * s, 0.196, 0.061, 139, 1708, s * 0.76, 0.377)
    fly(3.427, 0.767, 179, 0.326, -1)
    fly(3.926, 0.82, 137, 0.473, 1)
    fly(4.48, 0.85, 161, 0.318, -1)
    fly(5.225, 1.14, 264, 0.569, -1)
    fly(5.929, 0.693, 196, 0.393, 1)
    fly(6.351, 0.784, 224, 0.44, -1)
    fly(6.616, 0.79, 182, 0.389, 1)
    fly(7.625, 0.581, 183, 0.24, 1)
    for j in range(12):
        t = 5.914 + 0.164 * j
        air(t - 0.062, 0.179, 0.105, 124, 1004, sin(j * pi / 6) * 0.74, 0.388)
    tube = cosfade((T - 5.887) / 0.203) * cosfade((7.991 - T) / 0.263)
    voice = (motor + passby) * tube[:, None]
    reflections = (
        delay(voice[:, ::-1], 0.037) * 0.32 + delay(voice, 0.109) * 0.286 + hall(voice, 1.32, 0.45, 4670)
    )
    passby[:] += reflections
    air(7.221, 0.96, 0.132, 941, 4667, (-0.7, 0.71), 0.83)
    air(7.663, 0.86, 0.246, 40, 511, (-0.24, 0.27), 0.62)
    thud(8.071, 0.593, 29, passby)
    for s in (-1, 1):
        air(8.144, 0.979, 0.074, 703, 2813, s * 0.715, 0.177)
        air(8.278, 0.814, 0.056, 2711, 9518, s * 0.48, 0.897)
    latch(8.995, 842, 1.1, 0)
    air(8.994, 0.592, 0.128, 62, 836, (-0.74, 0.66), 0.133)
    fly(9.481, 0.623, 214, 0.291, 1)
    air(9.47, 0.867, 0.136, 116, 1616, (-0.76, 0.64), 0.66, steel)
    air(9.756, 0.481, 0.104, 1732, 6928, (-0.79, 0.81), 0.614, steel)
    latch(10.121, 614, 0.978, -0.159)
    latch(10.142, 1051, 0.659, 0.254)
    air(10.255, 0.576, 0.042, 2309, 12861, (-0.54, 0.64), 0.38, steel)
    thud(10.120, 0.588, 25, steel)
    air(10.086, 1.65, 0.14, 71, 762, 0.15, 0.072, steel)
    for i in range(7):
        t = times(1.86)
        f = (389.7, 461.8, 612.0, 970.1, 1412.0, 2601.8, 3349.2)[i]
        strike = tone(f * t + 0.122 * exp(-69 * t)) * exp(-(4 + 0.44 * i) * t) * shape(t, 0.0015, 0.29)
        write(steel, 10.123 + 0.002 * i, strike * 0.032, (-1) ** i * 0.583)


metal()


def dynamics():
    duck = np.ones(N)
    for bn in range(8, 27):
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
            (5.92, 0.986),
            (6.52, 0.96),
            (7.833, 1.0),
            (8.18, 0.6),
            (8.68, 0.916),
            (9, 1.0),
            (10.03, 0.847),
            (10.13, 1.07),
            (11.29, 0.945),
            (12, 0.15),
        ],
    )[:, None]
    space = lead + delay(lead[:, ::-1], BEAT * 0.75) * 0.195 + delay(lead, BEAT * 1.5) * 0.117
    theme = keys * 1.05 + guitar * 0.96 + space * 1.28 + low * 0.946
    theme = theme * duck + hall(lead + 0.73 * keys + 0.685 * guitar, 1.82, 0.213, 8577)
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
            (4.32, 0.58),
            (4.46, 0.86),
            (4.85, 0.54),
            (5.19, 0.68),
            (5.5, 0.53),
            (5.924, 0.88),
            (6.18, 0.44),
            (7.562, 0.59),
            (7.81, 0.773),
            (8.11, 0.852),
            (8.26, 0.31),
            (8.86, 0.286),
            (9.13, 0.644),
            (10.04, 0.662),
            (12, 0.37),
        ],
    )[:, None]
    turbine = airRide * (motor + hall(motor, 0.634, 0.185, 4661))
    airtrack = (
        passby * (1 - 0.32 * cosfade((T - 5.92) / 0.23) * cosfade((7.9 - T) / 0.19))[:, None]
        + steel
        + hall(steel + passby, 0.968, 0.19, 7811)
    )
    gate = (
        shape(T, 0.015, 0.39)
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
                (5.9, 0.959),
                (6.1, 1.08),
                (7.8, 1.0),
                (8.1, 1.07),
                (8.35, 0.657),
                (8.91, 0.591),
                (9.0, 0.92),
                (10.01, 0.77),
                (10.131, 1.15),
                (10.52, 0.964),
                (11.33, 0.847),
                (12, 0.6),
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
    sf.write(OUT / "Ignition.wav", result, R, "PCM_24")
    print(prepared)
    print(
        "RMS",
        round(20 * np.log10(rms(result / 2.0**31)), 3),
        "Peak",
        round(float(np.max(np.abs(result / 2.0**31))), 3),
    )
    for start in range(0, 24):
        s = slice(int(start * R * 0.5), int((start + 1) * R * 0.5))
        print(
            "%5.2fs" % (start * 0.5),
            *(round(float(20 * np.log10(max(1.0e-5, rms(st[s] * scale[s])))), 1) for st in stems.values()),
        )


dynamics()
