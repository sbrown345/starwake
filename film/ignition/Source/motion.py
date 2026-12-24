from bisect import bisect_left
from functools import lru_cache
from math import atan, hypot, sin, sqrt, tau

RATE = 48
GRAVITY = 9.81
TUBE_R = 17.0
ROLL_R = TUBE_R - 1.23
MOUTH = 312.0
THROAT = 488.0
ENTRY = 280.0
END_RAMP = 523.0
RAMP_GRADE = 0.156
RUNOUT = 2 * RATE
ROLLOUT = 482.0
ROLLIN = 318.0
STEPS = 16384


def ease(t):
    t = min(1, max(0, t))
    return t * t * (3 - 2 * t)


def smooth(t):
    t = min(1, max(0, t))
    return t * t * t * (10 + t * (6 * t - 15))


def integral(t):
    if t <= 0:
        return 0
    if t >= 1:
        return t - 0.5
    return t**3 * (1 - 0.5 * t)


def ramp(y):
    t = (y - THROAT) / (END_RAMP - THROAT)
    return RAMP_GRADE * (END_RAMP - THROAT) * integral(min(t, 1.0))


def rampPitch(y):
    return atan(RAMP_GRADE * ease((y - THROAT) / (END_RAMP - THROAT)))


def curveAmount(y):
    return smooth((y - ENTRY) / (MOUTH - ENTRY)) * (1 - smooth((y - THROAT) / (520 - THROAT)))


def stage(f):
    t = (f - 108) / 44
    return 88 * integral(t)


def advance(f):
    t = stage(f)
    return t + boostGain * (72 * integral((t - 238) / 72) - 57 * integral((t - 466) / 57))


du = (ROLLOUT - ROLLIN) / STEPS
arc = [ROLLIN]
for j in range(STEPS):
    u = (j + 0.5) / STEPS
    derivative = 30 * u**2 * (1 - u) ** 2 * tau * ROLL_R / (ROLLOUT - ROLLIN)
    arc.append(arc[-1] + du * hypot(1, derivative))
extra = arc[-1] - ROLLOUT
boostGain = extra / 220.5


@lru_cache(maxsize=16000)
def pathFrame(f):
    s = advance(f)
    if s <= ROLLIN:
        return s
    if s >= arc[-1]:
        return s - extra
    i = bisect_left(arc, s)
    return ROLLIN + du * (i - 1 + (s - arc[i - 1]) / (arc[i] - arc[i - 1]))


def axisRotation(f):
    return smooth((pathFrame(f) - ROLLIN) / (ROLLOUT - ROLLIN)) * tau


def section(knots, t):
    for i in range(len(knots) - 1):
        a, x = knots[i]
        b, y = knots[i + 1]
        if t <= b:
            return x + (y - x) * ease((t - a) / (b - a))
    return knots[-1][1]


flightLength = (
    (RAMP_GRADE + sqrt(RAMP_GRADE**2 + 2 * GRAVITY * ramp(END_RAMP) / RUNOUT**2)) * RUNOUT**2 / GRAVITY
)
TOUCHDOWN = END_RAMP + flightLength


def vertical(y):
    if y <= END_RAMP:
        return ramp(y)
    t = (y - END_RAMP) / RUNOUT
    return max(0, ramp(END_RAMP) + RAMP_GRADE * RUNOUT * t - GRAVITY * t * t * 0.5)


def jumpPitch(y):
    if y <= END_RAMP:
        return rampPitch(y)
    return atan(RAMP_GRADE - GRAVITY * (y - END_RAMP) / RUNOUT**2) * (1 - ease((y - TOUCHDOWN + 12) / 24))


def raceHeight(f):
    y = pathFrame(f)
    g = curveAmount(y)
    hover = 0.029 * sin(f * 0.103) * (1 - smooth((y - 452) / 68))
    height = section([(1, -0.123), (94, -0.004), (109, 0.134), (122, -0.018), (141, 0)], f)
    return 0.958 + g * 0.272 + hover + height


def crossingFrame(advanceY, edge=END_RAMP):
    left, right = 360.0, 450.0
    if not advanceY(left) < edge < advanceY(right):
        raise ValueError("A launch must cross the ramp")
    for _ in range(45):
        mid = 0.5 * (left + right)
        if advanceY(mid) < edge:
            left = mid
        else:
            right = mid
    return (left + right) * 0.5


def glide(z, vz, sec):
    return z + sec * (vz - 0.5 * GRAVITY * sec)


def matchSpeed(start, end, speed, frame, lead, launch):
    if frame >= launch:
        return end + speed * ((frame - launch) / RATE)
    d = launch - lead
    u = max(0, (frame - lead) / d)
    return start + (end - start) * smooth(u) + (speed * d / RATE) * u**3 * (-4 + u * (7 - 3 * u))


def dolly(knots, t):
    if t <= knots[0][0]:
        return knots[0][1]
    if t >= knots[-1][0]:
        return knots[-1][1]

    def slope(i):
        before, after = knots[i : i + 2]
        return (after[1] - before[1]) / (after[0] - before[0])

    def tangent(i):
        if i == 0:
            return slope(0)
        if i == len(knots) - 1:
            return slope(i - 1)
        a, b = slope(i - 1), slope(i)
        return 0 if a * b <= 0 else 2 * a * b / (a + b)

    j = next(i for i in range(len(knots) - 1) if t <= knots[i + 1][0])
    f0, x0 = knots[j]
    f1, x1 = knots[j + 1]
    h = f1 - f0
    u = (t - f0) / h
    return x0 + (x1 - x0) * ease(u) + h * u * (1 - u) * ((1 - u) * tangent(j) - u * tangent(j + 1))


LIFTOFF = crossingFrame(pathFrame)
