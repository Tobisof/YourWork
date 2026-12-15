#!/usr/bin/env python3
"""Draws the park scene and writes it to ../scene.js.

Run:  python3 tools/build_scene.py      (standard library only)

Every object is a hand-written clean path. `rough()` then gives it the wobbly
edge of a screen print, and `stipple()` adds the dry-brush texture. World units
are arbitrary; script.js uses the same coordinates for its camera stops.
The scene has three depth layers: far (skyline, ship), mid (tree, bench, Tobi)
and front (street lamp).
"""
import math
import random
import re
from pathlib import Path

CREAM, NAVY, PANTS = "#e8ddcc", "#2b3a50", "#384a63"
RED, PLANK, LINING = "#d5543f", "#c4452f", "#9c3a2c"
MASK, MID, HAZE, GLOW = "#e36a45", "#6f7d90", "#93a0b2", "#f7cb6b"

rnd = random.Random(11)


# ---------- geometry ----------
def flat(d, n=22):
    """Flatten an absolute M/L/C/Q/Z path to one list of points."""
    tok = re.findall(r"[MLCQZ]|-?\d+\.?\d*", d)
    pts, i, cmd = [], 0, ""
    while i < len(tok):
        if tok[i].isalpha():
            cmd, i = tok[i], i + 1
            if cmd == "Z":
                continue
        take = {"M": 1, "L": 1, "Q": 2, "C": 3}[cmd]
        p = [(float(tok[i + 2 * k]), float(tok[i + 2 * k + 1])) for k in range(take)]
        i += 2 * take
        if take == 1:
            pts.append(p[0])
            continue
        a = pts[-1]
        for k in range(1, n + 1):
            t, u = k / n, 1 - k / n
            if take == 2:
                w = (u * u, 2 * u * t, t * t)
            else:
                w = (u**3, 3 * u * u * t, 3 * u * t * t, t**3)
            q = [a] + p
            pts.append((sum(c * v[0] for c, v in zip(w, q)), sum(c * v[1] for c, v in zip(w, q))))
    return pts


def rect(x0, y0, x1, y1):
    return [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]


def circle(cx, cy, r, ry=None, rot=0, n=40):
    ry, c, s = ry or r, math.cos(math.radians(rot)), math.sin(math.radians(rot))
    out = []
    for k in range(n):
        a = 2 * math.pi * k / n
        x, y = r * math.cos(a), ry * math.sin(a)
        out.append((cx + x * c - y * s, cy + x * s + y * c))
    return out


def resample(pts, step, closed=True):
    """Even spacing along the outline; sharp corners are kept and flagged."""
    pts = [p for i, p in enumerate(pts) if i == 0 or math.dist(p, pts[i - 1]) > 1e-6]
    if closed and math.dist(pts[0], pts[-1]) < 1e-6:
        pts.pop()
    n = len(pts)

    def corner(i):
        if not closed and i in (0, n - 1):
            return True
        a, b, c = pts[i - 1], pts[i], pts[(i + 1) % n]
        t = math.atan2(c[1] - b[1], c[0] - b[0]) - math.atan2(b[1] - a[1], b[0] - a[0])
        return abs((t + math.pi) % (2 * math.pi) - math.pi) > 0.6

    out, carry = [], 0.0
    for i in range(n if closed else n - 1):
        a, b = pts[i], pts[(i + 1) % n]
        if corner(i):
            out.append((a[0], a[1], True))
            carry = 0.0
        length = math.dist(a, b)
        d = step - carry
        while d < length - (step * 0.4 if corner((i + 1) % n) else 0):
            t = d / length
            out.append((a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t, False))
            d += step
        carry = (length - (d - step)) if not corner((i + 1) % n) else 0.0
    if not closed:
        out.append((pts[-1][0], pts[-1][1], True))
    return out


def rough(pts, amp=1.3, step=4.0):
    """Closed outline -> path data with a printed, slightly torn edge."""
    p = resample(pts, step)
    n = len(p)
    knots = [rnd.uniform(-1, 1) for _ in range(max(4, n // 4))]
    q = []
    for i, (x, y, c) in enumerate(p):
        a, b = p[i - 1], p[(i + 1) % n]
        dx, dy = b[0] - a[0], b[1] - a[1]
        m = math.hypot(dx, dy) or 1
        u = i / n * len(knots)
        k = int(u)
        slow = knots[k % len(knots)] * (1 - u + k) + knots[(k + 1) % len(knots)] * (u - k)
        o = amp * (0.75 * slow + 0.6 * rnd.uniform(-1, 1)) * (0.4 if c else 1)
        q.append((x - dy / m * o, y + dx / m * o, c))
    f = lambda v: f"{v:.1f}".rstrip("0").rstrip(".")
    mid = lambda a, b: ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2)
    cx, cy = (round(v, 1) for v in mid(q[-1], q[0]))
    d = [f"M{f(cx)} {f(cy)}"]
    for i, (x, y, c) in enumerate(q):
        ex, ey = (round(v, 1) for v in mid(q[i], q[(i + 1) % n]))
        op = "l" if c else "q"
        d.append(f"{op}{f(x - cx)} {f(y - cy)} " + (f"l{f(ex - x)} {f(ey - y)}" if c else f"{f(ex - cx)} {f(ey - cy)}"))
        if c:  # follow the rounding actually written, so errors do not add up
            cx = round(cx + float(f(x - cx)) + float(f(ex - x)), 1)
            cy = round(cy + float(f(y - cy)) + float(f(ey - y)), 1)
        else:
            cx, cy = ex, ey
    return re.sub(r" -", "-", "".join(d)) + "z"


def brush(pts, w0, w1=None, wm=None, step=4.0):
    """Open line -> tapered outline (start width, end width, middle width)."""
    w1 = w0 if w1 is None else w1
    wm = (w0 + w1) / 2 if wm is None else wm
    p = resample(pts, step, closed=False)
    n, left, right = len(p), [], []
    for i, (x, y, _) in enumerate(p):
        a, b = p[max(0, i - 1)], p[min(n - 1, i + 1)]
        dx, dy = b[0] - a[0], b[1] - a[1]
        m, t = math.hypot(dx, dy) or 1, i / max(1, n - 1)
        w = ((1 - t) ** 2 * w0 + 2 * t * (1 - t) * (2 * wm - (w0 + w1) / 2) + t * t * w1) / 2
        left.append((x - dy / m * w, y + dx / m * w))
        right.append((x + dy / m * w, y - dx / m * w))
    return left + right[::-1]


def inside(x, y, poly):
    hit, j = False, len(poly) - 1
    for i in range(len(poly)):
        (xi, yi), (xj, yj) = poly[i], poly[j]
        if (yi > y) != (yj > y) and x < (xj - xi) * (y - yi) / (yj - yi) + xi:
            hit = not hit
        j = i
    return hit


# ---------- svg output ----------
def wind(p):
    """Same direction for every outline: overlaps in one path must not cut holes."""
    area = sum(p[i - 1][0] * p[i][1] - p[i][0] * p[i - 1][1] for i in range(len(p)))
    return p if area > 0 else p[::-1]


def fill(color, *polys, amp=1.3, step=4.0, extra=""):
    polys = [wind(p) for p in polys]
    return f'<path fill="{color}" {extra}d="{"".join(rough(p, amp, step) for p in polys)}"/>'


def ink(pts, color, w0, w1=None, wm=None, amp=0.5, step=4.0):
    return fill(color, brush(pts, w0, w1, wm, step), amp=amp, step=step)


def stipple(poly, count, color, width=1.8, length=5.0, dens=None, angle=None, opacity=1):
    """Short random dashes inside a polygon; dens(x, y) -> 0..1 thins them out."""
    xs, ys = [p[0] for p in poly], [p[1] for p in poly]
    d, px, py, made, tries = [], 0.0, 0.0, 0, 0
    while made < count and tries < count * 40:
        tries += 1
        x, y = rnd.uniform(min(xs), max(xs)), rnd.uniform(min(ys), max(ys))
        if not inside(x, y, poly) or (dens and rnd.random() > dens(x, y)):
            continue
        a = rnd.uniform(0, 6.28) if angle is None else angle + rnd.gauss(0, 0.25)
        n = rnd.uniform(0.1, 1) ** 2 * length + 0.1
        x, y = round(x, 1), round(y, 1)
        ex, ey = round(math.cos(a) * n, 1), round(math.sin(a) * n, 1)
        d.append(f"{'m' if d else 'M'}{x - px:.1f} {y - py:.1f}l{ex} {ey}")
        px, py, made = x + ex, y + ey, made + 1
    return (f'<path fill="none" stroke="{color}" stroke-width="{width}" stroke-linecap="round" '
            f'opacity="{opacity}" d="{"".join(d)}"/>')


def place(pts, x, y, scale=1.0, rot=0.0, flip=1):
    c, s = math.cos(math.radians(rot)), math.sin(math.radians(rot))
    return [(x + scale * (flip * px * c - py * s), y + scale * (flip * px * s + py * c)) for px, py in pts]


LEAF = [(0, -50), (9, -30), (24, -36), (21, -17), (48, -20), (40, -7), (50, 2), (24, 12), (27, 24), (5, 18),
        (2, 48), (-2, 48), (-5, 18), (-27, 24), (-24, 12), (-50, 2), (-40, -7), (-48, -20), (-21, -17),
        (-24, -36), (-9, -30)]

CLOUD = flat("M0 70 C14 71 22 63 25 54 C14 38 28 20 45 25 C50 5 80 0 91 16 C106 8 124 22 117 39 "
             "C136 45 139 68 122 76 C121 93 98 100 84 89 C70 103 46 98 41 83 C28 88 11 83 0 70 Z")
CURL_A = flat("M47 46 C60 34 78 42 74 56 C71 66 58 65 58 56")
CURL_B = flat("M116 41 C104 38 94 46 97 57 C100 66 111 64 110 57")


def cloud(x, y, scale, rot, flip=1):
    """Akatsuki cloud: red shape, cream rim, two curls."""
    body = place(CLOUD, x, y, scale, rot, flip)
    out = [f'<path fill="{RED}" stroke="{CREAM}" stroke-width="{8 * scale:.1f}" stroke-linejoin="round" '
           f'paint-order="stroke" d="{rough(body, 0.8, 4)}"/>']
    for curl in (CURL_A, CURL_B):
        out.append(ink(place(curl, x, y, scale, rot, flip), NAVY, 3.4 * scale, 1.2 * scale, amp=0.3, step=3))
    out.append(stipple(body, int(60 * scale), "#f0a48c", 1.3, 4))
    return "".join(out)


# ---------- far layer ----------
def far():
    base, x, top, windows = 916, -1700, [], []
    while x < 3700:
        w = rnd.choice([34, 46, 58, 72, 90])
        h = rnd.choice([34, 42, 50, 58, 66, 78, 92])
        y = base - h
        top += [(x, y), (x + w, y)]
        if rnd.random() < 0.35:  # rooftop detail: water tank or stepped attic
            k = rnd.uniform(0.2, 0.6) * w
            top[-1:-1] = [(x + k, y), (x + k, y - 11), (x + k + 13, y - 11), (x + k + 13, y)]
        for _ in range(h // 22):
            windows.append((x + rnd.uniform(6, w - 10), y + rnd.uniform(9, h - 14)))
        x += w
    out = [fill(MID, [(-1700, base)] + top + [(3700, base)], amp=1.6, step=5)]
    tower = [(1538, base), (1538, 830), (1552, 830), (1552, 784), (1564, 784), (1564, 748), (1573, 748), (1577, 700),
             (1580, 655), (1583, 700), (1587, 748), (1596, 748), (1596, 784), (1608, 784), (1608, 830), (1622, 830), (1622, base)]
    spire = [(700, base), (700, 838), (707, 834), (711, 806), (714, 778), (717, 806), (721, 834), (728, 838), (728, base)]
    out.append(fill(MID, tower, spire, amp=1.0, step=4))
    for cx in (1732, 2470):  # harbour cranes
        out.append(fill(MID, rect(cx - 4, 800, cx + 4, base), rect(cx + 22, 800, cx + 30, base),
                        [(cx - 60, 800), (cx + 46, 792), (cx + 46, 800), (cx - 60, 806)],
                        [(cx + 6, 795), (cx + 12, 752), (cx + 17, 752), (cx + 22, 795)], amp=0.8))
        out.append(ink([(cx - 58, 802), (cx + 14, 754), (cx + 44, 794)], MID, 2.4, amp=0.3))
    skyline = [(-1700, base)] + top + [(3700, base)]
    out.append(stipple(skyline, 2600, CREAM, 1.6, 5, lambda x, y: 0.25 + 0.75 * ((y - 820) / 96 if y > 820 else 0), opacity=0.55))
    out.append('<g class="lit">' + "".join(
        f'<rect x="{a:.0f}" y="{b:.0f}" width="4.6" height="6.4" fill="{GLOW}"/>' for a, b in windows) + "</g>")
    # river
    for _ in range(150):
        x, y = rnd.uniform(-1650, 3600), rnd.uniform(930, 984)
        w = rnd.uniform(30, 190)
        out.append(ink([(x, y), (x + w / 2, y + rnd.uniform(-1, 1)), (x + w, y)], MID, 0.6, 0.6, rnd.uniform(1.8, 4.2), amp=0.6, step=7))
    # container ship; its cargo is the tech stack, laid out in HTML
    hull = flat("M1996 922 L2384 922 L2384 938 C2380 952 2372 960 2362 964 L2030 964 C2014 956 2002 940 1996 922 Z")
    out.append(fill(CREAM, flat("M1984 914 L2394 914 L2394 968 L2014 968 Z"), amp=0.6))
    out.append(fill("#3a4a61", hull, amp=0.8, step=3))
    out.append(fill(PLANK, [(2024, 955), (2376, 955), (2362, 965), (2030, 965)], amp=0.6, step=3))
    out.append(fill("#3a4a61", rect(2346, 852, 2376, 924), rect(2340, 862, 2382, 869), rect(2356, 828, 2360, 852), amp=0.6, step=3))
    out.append(fill(CREAM, *[rect(2350 + 8 * k, 874, 2355 + 8 * k, 880) for k in range(3)], amp=0.3, step=2))
    out.append(stipple(hull, 110, HAZE, 1, 3, opacity=0.8))
    return "".join(out)


# ---------- mid layer ----------
def twigs(x, y, ang, length, width, depth, acc):
    """Recursive bare branch. Angles in degrees, 0 = right, -90 = up."""
    pts, a = [(x, y)], ang
    for _ in range(5):
        a += rnd.uniform(-13, 13)
        x, y = x + math.cos(math.radians(a)) * length / 5, y + math.sin(math.radians(a)) * length / 5
        pts.append((x, y))
    acc.append(brush(pts, width, max(1.6, width * 0.5), step=6))
    if depth == 0:
        return
    for k in range(2 if depth > 1 else 3):
        j = rnd.randint(2, 5)
        side = 1 if k % 2 else -1
        twigs(*pts[j], a + side * rnd.uniform(20, 48), length * rnd.uniform(0.5, 0.72), max(1.8, width * 0.5), depth - 1, acc)


def tree():
    trunk = flat("M-292 -1400 C-300 -600 -284 200 -292 800 C-294 1100 -292 1300 -300 1440 C-306 1474 -330 1494 -372 1512 "
                 "C-300 1506 -280 1520 -240 1514 C-190 1508 -150 1526 -90 1514 C-40 1504 0 1516 44 1506 C-2 1488 -26 1466 -28 1430 "
                 "C-30 1200 -34 1000 -30 800 C-28 700 -30 640 -36 560 C-52 200 -60 -600 -64 -1400 Z", 40)
    limbs = []
    main = flat("M-60 610 C10 520 60 440 130 372 C220 300 330 262 470 236")
    limbs.append(brush(main, 74, 9, 34, step=6))
    for j, ang, ln in ((30, -62, 190), (36, 24, 130), (40, -34, 170), (43, 18, 120)):
        twigs(*main[min(j, len(main) - 1)] if j < len(main) else main[-1], ang, ln, 9, 2, limbs)
    twigs(*main[12], -80, 260, 18, 3, limbs)
    twigs(*main[18], 30, 120, 8, 1, limbs)
    left, right = [], []
    for y, ang, ln, w in ((420, -145, 330, 40), (60, -38, 420, 44), (-160, -150, 420, 44), (-420, -42, 420, 40), (-700, -140, 380, 40)):
        twigs(-60 if abs(ang) < 90 else -270, y, ang, ln, w, 3, right if abs(ang) < 90 else left)
    text_zone = lambda x, y: 0.05 if 740 < y < 1400 else 0.8
    return (f'<g class="branch">{fill(NAVY, *limbs, *right, amp=1.6, step=6)}</g>'
            + fill(NAVY, *left, amp=1.8, step=7) + fill(NAVY, trunk, amp=2.4, step=6)
            + stipple(trunk, 1500, HAZE, 1.8, 12, text_zone, angle=math.pi / 2, opacity=0.7)
            + stipple(trunk, 700, CREAM, 1.5, 4, lambda x, y: text_zone(x, y) * (1 if x > -90 else 0.35), opacity=0.8))


def railing():
    bars = [rect(-1700, 990, 3700, 1003), rect(-1700, 1160, 3700, 1168)]
    x = -1690
    while x < 3700:
        bars.append(rect(x, 1000, x + 6, 1164))
        x += 40
    posts = [rect(x, 978, x + 16, 1206) for x in range(-1500, 3700, 400)]
    knobs = [circle(x + 8, 974, 11) for x in range(-1500, 3700, 400)]
    return fill(NAVY, *bars, *posts, *knobs, amp=0.9, step=7)


def ground():
    band = lambda x0, x1, y0, y1: rect(x0, y0, x1, y1)
    fade = lambda y0, y1: (lambda x, y: min(1, 3.2 * min(y - y0, y1 - y) / (y1 - y0)))
    out = [stipple(band(-1700, 3700, 1200, 1250), 4200, MID, 3.2, 11, fade(1194, 1256), angle=0)]
    shadow = flat("M-420 1640 C-200 1585 400 1590 900 1588 C1300 1586 1600 1596 1700 1636 C1640 1690 1200 1700 700 1698 C200 1700 -200 1704 -420 1640 Z")
    out.append(stipple(shadow, 4300, MID, 3.4, 12, lambda x, y: 1 - abs(y - 1640) / 70, angle=0))
    out.append(stipple(band(-500, 120, 1490, 1540), 420, MID, 3, 10, fade(1480, 1550), angle=0))
    for _ in range(26):
        x, y = rnd.uniform(-1500, 3500), rnd.uniform(1480, 2300)
        out.append(stipple(band(x, x + 150, y, y + 14), 26, MID, 2.4, 9, angle=0, opacity=0.8))
    for x, y, s, r in ((-190, 1628, .42, 20), (-60, 1770, .5, -30), (300, 1830, .6, 14), (980, 1745, .46, 50), (1240, 1822, .62, -18),
                       (1560, 1560, .4, 80), (2150, 1700, .56, 10), (2300, 1560, .38, -50), (-420, 1840, .6, 40), (2560, 1850, .6, -15)):
        leaf = [(a, y + (b - y) * 0.42) for a, b in place(LEAF, x, y, s, r)]  # lying flat
        out.append(fill(RED, leaf, amp=0.6, step=3))
    return "".join(out)


def bench():
    out = []
    posts = [rect(x, 886, x + 34, 1260) for x in (170, 830, 1392)]
    out.append(fill(NAVY, *posts, amp=1.2))
    iron = []
    for x in (150, 1376):
        iron.append(flat(f"M{x} 1360 L{x + 92} 1360 C{x + 86} 1400 {x + 66} 1420 {x + 62} 1460 C{x + 60} 1530 {x + 60} 1580 {x + 72} 1622 "
                         f"C{x + 92} 1628 {x + 100} 1640 {x + 98} 1650 L{x + 6} 1650 C{x + 4} 1636 {x + 14} 1626 {x + 30} 1620 "
                         f"C{x + 34} 1560 {x + 30} 1500 {x + 26} 1450 C{x + 22} 1420 {x + 6} 1400 {x} 1360 Z"))
        iron.append(flat(f"M{x - 34} 1360 L{x + 6} 1360 C{x} 1440 {x - 6} 1520 {x - 2} 1584 L{x + 4} 1600 L{x - 60} 1600 C{x - 56} 1584 {x - 40} 1580 {x - 32} 1572 Z"))
    iron.append(flat("M866 1360 L912 1360 C904 1430 902 1520 906 1604 L926 1618 L852 1618 C858 1602 868 1600 874 1590 Z"))
    out.append(fill(NAVY, *iron, amp=1.2))
    for y, l, r in ((900, 92, 1488), (1014, 86, 1494), (1128, 80, 1500)):
        out.append(fill(NAVY, rect(l + 4, y + 6, r - 2, y + 97), amp=1.0, step=6))
        plank = [(l, y + 1), (r - 4, y), (r, y + 92), (l - 2, y + 91)]
        out.append(fill(PLANK, plank, amp=1.6, step=5))
        out.append(stipple(plank, 560, "#e79a84", 1.4, 6, lambda x, y: 0.12 if x > 745 else 1, opacity=0.8))
    for y0, y1, l, r in ((1250, 1268, 66, 1516), (1274, 1294, 48, 1538), (1301, 1362, 28, 1566)):
        slat = [(l + 8, y0), (r - 12, y0), (r, y1), (l, y1)]
        out.append(fill(PLANK, slat, amp=1.5, step=5))
        out.append(stipple(slat, int((y1 - y0) * 11), "#e79a84", 1.5, 7, angle=0, opacity=0.8))
    # closed laptop and a mug on the seat
    out.append(fill(NAVY, flat("M1102 1256 L1120 1234 L1300 1234 L1290 1262 L1104 1262 Z"), amp=0.7, step=3))
    out.append(fill(HAZE, [(1120, 1234), (1300, 1234), (1296, 1240), (1115, 1240)], amp=0.4, step=3))
    out.append(fill(CREAM, rect(1352, 1222, 1382, 1262), amp=0.7, step=3))
    out.append(ink(flat("M1380 1230 C1400 1228 1400 1252 1380 1250"), CREAM, 5, amp=0.4, step=3))
    out.append(fill(NAVY, rect(1352, 1234, 1382, 1239), amp=0.3, step=3))
    return "".join(out)


def foot(toes, sandal, strap, sole):
    out = [fill(NAVY, sandal, amp=0.9, step=3), fill(CREAM, *toes, amp=0.4, step=2.5), ink(sole, HAZE, 1.4, amp=0.3)]
    out += [ink(s, HAZE, 1.4, 0.8, amp=0.3) for s in strap]
    return "".join(out)


def wraps(outline, lines):
    return (fill(CREAM, outline, amp=0.8, step=3) + stipple(outline, 60, HAZE, 1.2, 5)
            + "".join(ink(flat(l), NAVY, 2.4, 1.2, amp=0.3, step=3) for l in lines))


def tobi():
    out, defs = [], []
    # coat lining seen behind the legs
    lining = flat("M470 1240 C452 1330 440 1420 428 1492 C500 1520 620 1516 700 1460 C690 1380 650 1290 610 1210 Z")
    out.append(fill(LINING, lining, amp=1.2))
    out.append(stipple(lining, 420, NAVY, 2, 9, lambda x, y: 0.3 + (y < 1380) * 0.7))
    # coat tail on the right, hanging over the seat
    tail = flat("M640 1090 C668 1170 704 1262 752 1384 C742 1404 728 1414 716 1418 C690 1340 660 1260 618 1190 Z")
    out.append(fill(NAVY, tail, amp=1.2))
    defs.append(f'<clipPath id="tail"><path d="{rough(tail, 0.4)}"/></clipPath>')
    out.append(f'<g clip-path="url(#tail)">{cloud(672, 1136, 0.95, 66)}</g>')
    # standing leg
    leg = flat("M470 1120 C462 1230 474 1330 494 1404 C500 1444 520 1458 560 1458 C600 1458 620 1442 622 1404 C630 1330 640 1240 660 1130 Z")
    out.append(fill(PANTS, leg, amp=1.2))
    out.append(wraps(flat("M524 1448 C546 1458 576 1458 598 1446 C596 1500 590 1548 596 1600 L532 1602 C536 1550 526 1500 524 1448 Z"),
                     ["M526 1478 C548 1488 574 1486 597 1474", "M529 1508 C550 1514 574 1516 594 1506", "M531 1540 C552 1540 574 1548 592 1538",
                      "M533 1570 C552 1576 576 1570 593 1574"]))
    out.append(foot([circle(540 + 19.6 * k - k * k * 0.5, 1731 + abs(k - 1.4) * 1.6, 9.3 - k * 0.7, 13 - k * 0.8) for k in range(5)],
                    flat("M530 1594 C550 1604 578 1604 598 1592 C604 1634 626 1672 640 1718 C646 1746 644 1764 632 1770 C600 1780 556 1780 528 1770 "
                         "C516 1758 518 1736 520 1714 C518 1670 532 1634 530 1594 Z"),
                    [flat("M536 1630 C560 1640 588 1638 608 1626"), flat("M526 1690 C556 1676 600 1676 628 1692")],
                    flat("M522 1754 C556 1762 606 1762 640 1752")))
    out.append(fill(NAVY, rect(528, 1708, 632, 1715), amp=0.6, step=3))
    # crossed leg
    thigh = flat("M452 1120 C480 1050 530 1012 580 1016 C626 1022 660 1070 676 1130 C692 1190 704 1236 712 1284 C690 1300 660 1318 636 1330 "
                 "C610 1280 590 1240 560 1210 C530 1184 490 1170 452 1170 Z")
    out.append(fill(PANTS, thigh, amp=1.2))
    out.append(wraps(flat("M634 1322 C662 1318 690 1304 708 1280 C720 1318 732 1350 748 1384 C736 1402 716 1412 696 1414 C676 1380 652 1350 634 1322 Z"),
                     ["M648 1342 C676 1338 702 1322 716 1300", "M664 1364 C690 1360 714 1344 726 1324", "M680 1390 C704 1384 726 1370 738 1352"]))
    toes = [circle(770 + 15 * k, 1492 - 8.6 * k, 12.5 - k * 0.8, 7.4 - k * 0.4, 48) for k in range(5)]
    out.append(foot(toes, flat("M694 1408 C714 1408 736 1398 750 1380 C774 1400 806 1426 838 1446 C850 1456 850 1470 840 1478 C808 1500 772 1520 738 1532 "
                               "C722 1532 716 1520 712 1506 C702 1470 700 1440 694 1408 Z"),
                    [flat("M704 1438 C726 1436 750 1424 764 1406"), flat("M746 1502 C764 1480 796 1462 826 1450")],
                    flat("M736 1524 C774 1512 810 1494 842 1470")))
    # coat
    coat = flat("M334 808 C300 816 274 834 262 866 C250 920 238 976 222 1034 C212 1070 222 1098 244 1122 C258 1138 276 1150 292 1158 "
                "C282 1204 268 1246 262 1296 C256 1350 250 1404 252 1452 C296 1496 352 1526 418 1542 C426 1480 440 1400 456 1300 "
                "C466 1220 482 1140 512 1084 C530 1054 552 1034 580 1022 C606 1034 624 1060 640 1092 C646 1112 648 1132 652 1150 "
                "C668 1128 690 1094 688 1054 C682 1004 656 966 642 922 C628 884 606 852 576 838 C552 826 534 816 514 808 Z")
    out.append(fill(NAVY, coat, amp=1.4))
    defs.append(f'<clipPath id="coat"><path d="{rough(coat, 0.4)}"/></clipPath>')
    out.append('<g clip-path="url(#coat)">')
    out.append(cloud(252, 1318, 1.16, -46))
    out.append(cloud(386, 884, 1.12, 2))
    out.append(cloud(196, 946, 0.78, -64))
    out.append("</g>")
    light = lambda x, y: max(0.07, min(1, (x - 520) / 90) * (y < 1010), 0.9 * math.exp(-((x - 585 + (y - 1040) * 0.3) / 60) ** 2 - ((y - 1045) / 46) ** 2),
                             0.8 * math.exp(-((y - 1150 - (330 - x) * 0.5) / 24) ** 2) * (x < 420))
    out.append(stipple(coat, 1150, HAZE, 1.5, 6, light, opacity=0.85))
    out.append(stipple(thigh, 300, HAZE, 1.5, 6, lambda x, y: max(0.05, (x - 600) / 90), opacity=0.7))
    # folds and seams
    for d, w in (("M296 1156 C330 1120 372 1096 410 1090", 5), ("M642 930 C636 990 640 1040 652 1090", 4), ("M292 900 C286 960 288 1010 304 1056", 4)):
        out.append(ink(flat(d), "#17243a", w, 1, amp=0.4))
    out.append(ink(flat("M442 840 C444 872 456 906 462 950 C466 990 466 1010 478 1030 C482 1044 482 1054 478 1066"), PLANK, 7, 6, amp=0.7))
    out.append(ink(flat("M578 1024 C536 1038 508 1076 490 1124 C466 1196 458 1290 444 1380 C436 1436 428 1490 420 1540"), PLANK, 6, 9, amp=0.8))
    out.append(ink(flat("M572 1024 C520 1034 474 1066 436 1104"), PLANK, 5, 2, amp=0.5))
    # back of the collar, head, then the front of the collar
    out.append(fill(LINING, flat("M312 772 C340 752 400 744 440 744 C480 744 506 748 526 754 C522 806 340 812 312 772 Z"), amp=0.7, step=3))
    hair = []
    cx, cy, spikes = 392, 692, 11
    for k in range(spikes):
        a0 = math.radians(-50 - k * 17.2)
        a1 = a0 - math.radians(17.2)
        tip = a0 - math.radians(12 + 3 * math.sin(k * 2.1))
        r = 76 if k < 9 else 78
        long = (104, 112, 100, 116, 106, 118, 108, 114, 106, 108, 96)[k]
        hair.append((cx + r * math.cos(a0), cy + r * math.sin(a0)))
        m = (a0 * 0.35 + tip * 0.65)
        hair.append((cx + (r + long) / 2 * math.cos(m), cy + (r + long) / 2 * math.sin(m)))
        hair.append((cx + long * math.cos(tip), cy + long * math.sin(tip)))
        hair.append((cx + (r + 10) * math.cos(tip * 0.45 + a1 * 0.55), cy + (r + 10) * math.sin(tip * 0.45 + a1 * 0.55)))
    hair += [(340, 770), (440, 772), (476, 742), (430, 640)]
    out.append(fill(NAVY, hair, amp=0.6, step=3))
    skin = flat("M392 700 C398 688 412 688 420 700 C430 724 446 740 470 748 C456 764 420 768 398 762 C388 744 386 716 392 700 Z")
    out.append(fill("#43556e", skin, amp=0.6, step=3))
    out.append(ink(flat("M398 704 C386 692 372 700 374 716 C376 732 388 740 396 734"), "#5a6c85", 4, 2, amp=0.4, step=3))
    out.append(ink(flat("M392 708 C384 704 380 712 383 720"), "#5a6c85", 2.4, 1.2, amp=0.3, step=2))
    # spiral mask: each line runs from the eye hole to the rim while turning
    mask = flat("M404 618 C424 606 452 622 472 650 C490 676 502 706 500 726 C496 744 472 752 450 744 C420 730 398 694 391 662 C387 640 392 626 404 618 Z", 30)
    rim, (hx, hy) = resample(mask, 2), (451, 664)
    out.append(fill(NAVY, [(hx + (x - hx) * 1.035, hy + (y - hy) * 1.035) for x, y in mask], amp=0.5, step=3))
    out.append(fill(MASK, mask, amp=0.4, step=3))
    out.append(stipple(mask, 130, "#f6b294", 1.2, 5, lambda x, y: 0.2 + 0.8 * (x + y < 1080), opacity=0.8))
    for k in range(11):
        line = []
        for j in range(26):
            t = 0.06 + 0.94 * j / 25
            u = (k / 11 + 0.30 * (1 - t) ** 1.2) % 1
            bx, by, _ = rim[int(u * len(rim)) % len(rim)]
            line.append((hx + (bx - hx) * t, hy + (by - hy) * t))
        for _ in range(3):
            line[1:-1] = [tuple((a[i] + 2 * b[i] + c[i]) / 4 for i in (0, 1)) for a, b, c in zip(line, line[1:], line[2:])]
        out.append(ink(line, NAVY, 1.4, 3.0, 2.6, amp=0.2, step=3))
    out.append(fill(NAVY, circle(hx, hy, 9.5, 11.5, -20), amp=0.5, step=2.5))
    collar = flat("M312 772 C316 800 326 818 328 842 C380 868 474 866 524 838 C520 806 526 780 526 754 C496 784 440 792 396 790 C360 788 332 782 312 772 Z")
    out.append(fill(NAVY, collar, amp=1.0, step=3))
    out.append(stipple(collar, 230, HAZE, 1.4, 5, lambda x, y: 0.25 + 0.75 * (x > 470), opacity=0.9))
    out.append(ink(flat("M312 772 C340 784 380 791 420 790 C470 788 504 778 526 754"), "#4f6079", 2, 1.5, amp=0.3, step=3))
    out.append(ink(flat("M438 791 C439 812 440 836 442 858"), PLANK, 7, amp=0.5, step=3))
    return f"<defs>{''.join(defs)}</defs>" + "".join(out)


def mid():
    return railing() + ground() + tree() + bench() + tobi()


# ---------- front layer ----------
def front():
    cx, out = 1880, []
    sym = lambda pts: [(cx + x, y) for x, y in pts] + [(cx - x, y) for x, y in pts[::-1]]
    out.append('<g class="lit halo">' + "".join(
        f'<path fill="{GLOW}" opacity=".22" d="{rough(circle(cx, 585, r, n=90), 3, 9)}"/>' for r in (230, 330, 450)) + "</g>")
    out.append(stipple(rect(1660, 1770, 2140, 1840), 700, MID, 3.2, 11,
                       lambda x, y: max(0, 1 - ((x - 1900) / 240) ** 2 - ((y - 1803) / 36) ** 2), angle=0))
    glass = [(cx - 122, 432), (cx + 122, 432), (cx + 98, 742), (cx - 98, 742)]
    out.append(fill(CREAM, glass, amp=0.5, step=6))
    out.append(f'<g class="lit">{fill(GLOW, glass, amp=0.5, step=6)}</g>')
    bars = []
    for s in (1, -1):
        bars.append([(cx + s * 132, 428), (cx + s * 146, 428), (cx + s * 117, 742), (cx + s * 104, 742)])
        bars.append([(cx + s * 112, 428), (cx + s * 119, 428), (cx + s * 97, 742), (cx + s * 90, 742)])
    roof = sym([(0, 226), (5, 232), (9, 244), (5, 254), (8, 262), (20, 270), (20, 280), (10, 288), (16, 300), (40, 312), (44, 326), (34, 334),
                (54, 350), (92, 372), (134, 392), (150, 400), (166, 396), (170, 408), (158, 420), (158, 434), (0, 434)])
    collar = sym([(0, 736), (122, 736), (128, 744), (124, 756), (100, 760), (76, 776), (54, 800), (34, 820), (34, 836), (44, 842), (44, 856), (28, 864), (0, 864)])
    post = sym([(0, 860), (19, 860), (19, 1010), (32, 1016), (32, 1034), (22, 1042), (25, 1440), (40, 1450), (40, 1470), (34, 1480), (38, 1560), (56, 1640),
                (64, 1700), (80, 1708), (80, 1728), (72, 1736), (76, 1782), (94, 1790), (94, 1812), (0, 1812)])
    rest = [rect(cx - 82, 900, cx + 82, 909), circle(cx - 86, 904, 10), circle(cx + 86, 904, 10)]
    out.append(fill(NAVY, *bars, roof, collar, post, *rest, amp=1.2, step=4))
    left = lambda x, y: 0.9 if x < cx - 6 and abs(x - cx) < 90 else 0.3
    for p, n in ((roof, 260), (collar, 120), (post, 620)):
        out.append(stipple(p, n, HAZE, 1.5, 6, left, opacity=0.8))
    for x in (-40, -14, 14, 40):  # fluted base
        out.append(ink([(cx + x * 0.62, 1500), (cx + x, 1696)], "#17243a", 4, 5, amp=0.4))
    return "".join(out)


def leaf():
    return f'<path fill="{RED}" d="{rough(LEAF, 1.2, 5)}"/>'


root = Path(__file__).resolve().parent.parent
scene = {"far": far(), "mid": mid(), "front": front(), "leaf": leaf()}
body = ",\n".join(f"  {k}: `{v}`" for k, v in scene.items())
(root / "scene.js").write_text(f"// Generated by tools/build_scene.py. Edit that file, not this one.\nwindow.SCENE = {{\n{body},\n}};\n")
print({k: f"{len(v) // 1024} KB" for k, v in scene.items()})
