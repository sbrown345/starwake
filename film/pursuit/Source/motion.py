from bisect import bisect_left
from dataclasses import dataclass
from functools import lru_cache
from math import atan, hypot, sin, sqrt, tau

RATE = 48
GRAVITY = 9.81
TUBE_R = 17.0
ROLL_R = TUBE_R - 1.23
MOUTH = 312.0
THROAT = 632.0
ENTRY = 280.0
END_RAMP = THROAT + 35
RAMP_GRADE = 0.156
RUNOUT = 2 * RATE
ROLLOUT = THROAT - 6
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
    return smooth((y - ENTRY) / (MOUTH - ENTRY)) * (1 - smooth((y - THROAT) / 32))


BURN = 181
GRID = 132
CRUISE = 62
PUNCH = (BURN - 3, BURN + 33)
RUN_IN = (218, 254)


def green(f):
    return 88 * integral((f - 108) / 44)


def hold(f):
    u = (GRID - 108) / 44
    initial = RUNOUT * ease(u)
    acceleration = RUNOUT * 6 * u * (1 - u) / 44
    length = 2 * (CRUISE - initial) / acceleration
    t = min(1, (f - GRID) / length)
    residual = length * (initial - CRUISE) * (t - t**2 + t**3 / 3)
    return green(GRID) + (CRUISE * (f - GRID) + residual) / RATE


def thrustDistance(f, interval):
    a, b = interval
    edge = (b - a) / 6

    def shoulder(t):
        if t < 0:
            return 0
        if t >= 1:
            return 0.15 + t * (t - 1) / 2
        return t**4 * (0.25 - t / 10)

    swept = shoulder((f - a) / edge) - shoulder((f - b) / edge + 1)
    return swept * edge**2 / ((b - a - edge) * RATE)


JOIN = RUN_IN[-1]
TRACK_TIME = thrustDistance(JOIN, PUNCH) - thrustDistance(JOIN, RUN_IN)
PEAK = CRUISE + (green(JOIN) - hold(JOIN) - (RUNOUT - CRUISE) * thrustDistance(JOIN, RUN_IN)) / TRACK_TIME


def stage(f):
    if f <= GRID or f >= JOIN:
        return green(f)
    return hold(f) + (PEAK - CRUISE) * thrustDistance(f, PUNCH) + (RUNOUT - PEAK) * thrustDistance(f, RUN_IN)


def burnWindow(f, on, top, fall, off):
    return smooth((f - on) / (top - on)) * smooth((off - f) / (off - fall))


def advance(f):
    t = stage(f)
    return t + boostGain * (72 * integral((t - 238) / 72) - 57 * integral((t - (THROAT - 22)) / 57))


du = (ROLLOUT - ROLLIN) / STEPS
arc = [ROLLIN]
for j in range(STEPS):
    u = (j + 0.5) / STEPS
    derivative = 30 * u**2 * (1 - u) ** 2 * tau * ROLL_R / (ROLLOUT - ROLLIN)
    arc.append(arc[-1] + du * hypot(1, derivative))
extra = arc[-1] - ROLLOUT
boostGain = extra / (THROAT - 267.5)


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


def raceHeight(f):
    y = pathFrame(f)
    g = curveAmount(y)
    hover = 0.029 * sin(f * 0.103) * (1 - smooth((y - THROAT + 36) / 68))
    height = section([(1, -0.123), (94, -0.004), (109, 0.134), (122, -0.018), (141, 0)], f)
    tuck = burnWindow(f, 163, BURN - 2, BURN, 194)
    lift = burnWindow(f, 183, 199, 200, 223)
    return 0.958 + g * 0.272 + hover + height - 0.093 * tuck + 0.068 * lift


def crossingFrame(advanceY, edge=END_RAMP):
    left, right = 400.0, 540.0
    if not advanceY(left) < edge < advanceY(right):
        raise ValueError("A launch must cross the ramp")
    for _ in range(45):
        mid = 0.5 * (left + right)
        if advanceY(mid) < edge:
            left = mid
        else:
            right = mid
    return (left + right) * 0.5


def matchSpeed(start, end, speed, frame, lead, launch):
    if frame >= launch:
        return end + speed * ((frame - launch) / RATE)
    d = launch - lead
    u = max(0, (frame - lead) / d)
    return start + (end - start) * smooth(u) + (speed * d / RATE) * u**3 * (-4 + u * (7 - 3 * u))


LIFTOFF = crossingFrame(pathFrame)


@dataclass(frozen=True)
class Flight:
    launch: float
    lane: float
    drift: float
    forward: float
    hover: float

    @property
    def air_time(self):
        vz = RAMP_GRADE * self.forward
        return (vz + sqrt(vz**2 + 2 * GRAVITY * ramp(END_RAMP))) / GRAVITY

    @property
    def capture(self):
        return self.launch + RATE * self.air_time

    def free(self, t):
        return ramp(END_RAMP) + self.hover + t * (self.forward * RAMP_GRADE - 0.5 * GRAVITY * t)

    def height(self, t):
        d = t - self.air_time
        lead = 0.141
        hold = 0.091
        base = self.hover - 0.161
        if d <= -lead:
            return self.free(t)
        if d < hold:
            start = self.air_time - lead
            period = hold + lead
            u = (d + lead) / period
            v = self.forward * RAMP_GRADE - GRAVITY * start
            return (
                self.free(start) * (1 - smooth(u))
                + base * smooth(u)
                + v * period * u * (1 - u) ** 3 * (1 + 3 * u)
                - 0.5 * GRAVITY * period**2 * u**2 * (1 - u) ** 3
            )
        j = d - hold
        return (
            base
            + 0.235 * smooth(j / 0.219)
            - 0.074 * smooth((j - 0.219) / 0.246)
            + 0.017 * smooth((j - 0.46) / 0.4) * sin(5.2 * j)
        )

    def pose(self, f):
        t = (f - self.launch) / RATE
        side = self.lane + self.drift * (t - 0.65 * integral((t - self.air_time) / 0.65))
        return side, END_RAMP + self.forward * t, self.height(t)

    def pitch(self, f):
        t = (f - self.launch) / RATE
        slope = RAMP_GRADE - t * GRAVITY / self.forward
        return atan(slope) * (1 - smooth((t - self.air_time + 0.271) / 0.309))


HERO = Flight(LIFTOFF, -0.71, 1.30, RUNOUT, 0.958)
GATE = END_RAMP + 60
DECK = END_RAMP + 191
