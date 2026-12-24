from math import pi
from pathlib import Path
from random import Random
from subprocess import run

WIDTH = 17 * pi
src = Path(__file__).resolve().parent


def skin(emission):
    r = Random(2804)
    name = "Ribbon-Signal" if emission else "Ribbon-Carbon"
    svg = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="5341" height="1600" viewBox="0 0 {WIDTH:.6f} 16" preserveAspectRatio="none">'
    ]

    def rect(x, y, w, h, co):
        svg.append(f'<rect x="{x:.5f}" y="{y:.5f}" width="{w:.5f}" height="{h:.5f}" fill="#{co}"/>')

    def line(x1, x2, co):
        rect(x1, 0, x2 - x1, 16, co)

    def chevron(x, y, w, dy, co):
        loop = [
            (x - w, y),
            (x, y - dy),
            (x + w, y),
            (x + w, y + 0.44 * dy),
            (x, y - 0.56 * dy),
            (x - w, y + 0.44 * dy),
        ]
        svg.append('<path d="M' + " L".join("%.4f %.4f" % p for p in loop) + f' Z" fill="#{co}"/>')

    ink = "080e19"
    metal = "4c5a68"
    al = "aebdca"
    blue = "02beff"
    white = "72dcff"
    amber = "ff691e"
    rect(0, 0, WIDTH, 16, "000000" if emission else "20252c")
    if not emission:
        for x in (5.34, 10.58, 14.73, 15.43):
            line(x - 0.02, x + 0.02, "090f1d")
        line(14.83, 14.91, al)
        line(15.04, 17.23, "31405b")
        line(15.37, 15.93, ink)
        for k in range(4):
            rect(16.31, 4 * k, 0.36, 4, "a6bcd3" if k % 2 else "e83116")
        for x in (3.48, 10.5):
            for y in (1, 9):
                rect(x - 0.046, y, 0.092, 3.14, "b7c4cd")
        line(17.22, 18.16, "465066")
        for x in (17.32, 17.47, 17.58, 17.64):
            line(x, x + 0.035, ink)
        line(18.16, WIDTH, "0a101d")
        for q, (start, end, tone) in enumerate(
            [
                (18.16, 20.47, "4c5867"),
                (20.47, 23.9, "19263a"),
                (23.9, 25.5, "313b51"),
                (25.5, 29.16, "1b2b3d"),
                (29.16, 33.69, "0e2031"),
                (33.69, 35.83, "54464a"),
                (35.83, 39.62, "222a3d"),
                (39.62, 41.47, "54515b"),
                (41.47, 45, "263141"),
                (45, 50.2, "0d1928"),
                (50.2, 53.41, "273449"),
            ]
        ):
            w = end - start
            line(start + 0.025, end - 0.025, tone)
            line(start + 0.026, start + 0.055, "8fa1b3")
            for j in (0, 8):
                rect(start, j, w, 0.026, ink)
                for s in (-1, 1):
                    x = start + w * 0.5 + s * (w * 0.5 - 0.17)
                    for y in (0.19, 7.82):
                        svg.append(f'<circle cx="{x:.4f}" cy="{y + j}" r=".041" fill="#070d18"/>')
                if q in (2, 5, 7):
                    x = start + 0.31
                    rect(x, j + 0.52, w - 0.62, 6.96, "101828")
                    for i in range(22):
                        rect(x + 0.06, j + 0.6 + i * 0.31, w - 0.74, 0.127, metal)
                        rect(x + 0.06, j + 0.61 + i * 0.31, w - 0.74, 0.02, al)
                if q in (0, 10):
                    rect(start + 0.52, j + 0.46, w - 1.04, 7.08, "111923")
                    rect(start + 0.65, j + 0.86, w - 1.3, 6.28, "263241")
                if q in (3, 6, 8):
                    for i in range(17):
                        rect(start + 0.21 + i * 0.043, j + 0.52, 0.022, r.uniform(0.18, 0.39), "c3d0d6")
                    rect(end - 0.72, j + 0.52, 0.47, 0.071, "acc3cc")
        for x in (18.23, 20.55, 25.48, 29.24, 33.74, 39.66, 41.5, 45.06, 50.23):
            line(x - 0.072, x + 0.083, "0a1017")
            line(x + 0.092, x + 0.122, "9eacba")
        for x in (22.11, 37.75, 43.22):
            for i in range(3):
                chevron(x, 7.2 + i * 1.26, 1.2, 0.832, "ced4de")
    else:
        line(15.49, 15.6, blue)
        line(15.78, 15.814, white)
        line(18.06, 18.15, "227bfb")
        for x in (3.48, 10.5):
            for y in (1, 9):
                rect(x - 0.046, y, 0.092, 0.31, "5094cf")
        for q, (x, tone, w) in enumerate(
            [
                (18.52, white, 0.13),
                (20.32, blue, 0.082),
                (24.23, blue, 0.132),
                (25.83, white, 0.077),
                (28.55, "0e8ad2", 0.065),
                (29.78, "02beff", 0.17),
                (33.01, amber, 0.16),
                (34.17, "ff9945", 0.052),
                (39.21, amber, 0.136),
                (41.09, "ffac64", 0.112),
                (44.65, "ff4016", 0.096),
                (45.51, "ff6428", 0.086),
                (48.9, amber, 0.187),
                (49.43, "ffc473", 0.058),
                (51.12, "ff8818", 0.23),
            ]
        ):
            step = 4 if q % 3 == 1 else 8
            for i in range(0, 16, step):
                margin = 0.11 if q % 2 else 1.61
                rect(x, i + margin, w, step - margin * 2, tone)
                rect(x + 0.25, i + margin, 0.034, step - margin * 2, tone)
        for x, c in [(22.11, "01a9f6"), (37.75, "ff7412"), (43.22, "fb6721")]:
            for i in range(3):
                chevron(x, 7.2 + i * 1.26, 1.17, 0.72, c)
        for x, c in [(27.08, "66bbd7"), (30.98, "00baff"), (46.46, "ff9f62"), (52.51, "ff7924")]:
            for y in (0.7,):
                for i in range(5):
                    rect(x, y + i * 0.47, 0.29 if i in (0, 1, 6) else 0.13, 0.32, c)
        for x, c in [(19.22, "08cfff"), (24.79, "65dfff"), (35.19, "ff6934"), (40.45, "ff9740")]:
            for a in range(4):
                rect(x, a * 4, 0.048, 2.72, c)
                rect(x + 0.119, a * 4, 0.049, 2.72, c)
        for j in (0,):
            for a, b, c in [
                (18.75, 20.14, "1b6c9e"),
                (21.09, 24.34, "146ea8"),
                (25.82, 26.61, "176fae"),
                (27.78, 28.44, "2878af"),
                (36.44, 39.05, "9d4537"),
                (41.71, 44.22, "ca501c"),
                (47.11, 48.87, "bc5628"),
            ]:
                for i in range(6):
                    rect(a + (b - a) * i / 6, j + 0.09, (b - a) * 0.074, 0.031, c)
    svg.append("</svg>")
    path = src / (name + ".svg")
    path.write_text("\n".join(svg))
    run(["rsvg-convert", str(path), "-o", str(path.with_suffix(".png"))], check=True)


skin(False)
skin(True)
