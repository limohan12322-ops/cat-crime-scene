#!/usr/bin/env python3
"""Cat Crime Scene: Wordless Comedy.

An original procedural illustration, drawn entirely in code with the pure
Python standard library: no dependencies, no network, no input files.
A very pleased house cat sits bolt upright in the middle of the mess it
just made -- one paw resting proudly on an overturned flowerpot, spilled
soil and a drooping plant beside it, a knocked-over coffee cup and a
trail of paw prints on the other side. There is no text anywhere in the
picture: the joke is told by the pose alone.

Fully deterministic: every run writes a byte-identical 1024x1024 PNG
(entry.png) into MAKEFUN_OUTPUT_DIR (default /output, falling back to
the current directory).
"""
import math
import os
import struct
import zlib

W, H = 1024, 1024
S = 2  # supersampling factor for smooth edges
IW, IH = W * S, H * S
px = bytearray(IW * IH * 3)

# palette
INK = (74, 44, 32)          # warm brown outline
WALL_TOP = (253, 236, 205)
WALL_BOT = (248, 214, 168)
WALL_DOT = (240, 196, 148)
FLOOR_A = (196, 138, 88)
FLOOR_B = (178, 120, 74)
FLOOR_LINE = (146, 96, 58)
BASEBOARD = (255, 248, 236)
RUG = (64, 150, 150)
RUG_D = (48, 122, 126)
RUG_RING = (250, 228, 180)
SKY = (168, 222, 248)
SKY_D = (120, 196, 238)
SUN = (255, 214, 84)
CLOUD = (255, 255, 255)
CURTAIN = (232, 110, 96)
CURTAIN_D = (204, 84, 74)
FRAME = (140, 92, 56)
CANVAS = (255, 250, 238)
FISH = (240, 150, 70)
CAT = (244, 156, 66)        # orange tabby
CAT_L = (252, 182, 104)
CAT_D = (214, 116, 42)      # tabby stripes
CREAM = (255, 243, 222)
PINK = (248, 150, 158)
BLUSH = (250, 160, 140)
POT = (204, 102, 64)        # terracotta
POT_D = (170, 78, 46)
POT_L = (226, 134, 88)
SOIL = (96, 64, 40)
SOIL_D = (72, 46, 28)
SOIL_L = (126, 90, 58)
LEAF = (84, 172, 92)
LEAF_D = (56, 140, 70)
LEAF_L = (126, 204, 118)
MUG = (250, 250, 246)
MUG_RED = (214, 64, 64)
COFFEE = (110, 66, 36)
COFFEE_L = (150, 98, 56)
GOLD = (255, 200, 64)
SHADOW = (90, 56, 36)


def _span(y, x0, x1, color, alpha=1.0):
    if y < 0 or y >= IH:
        return
    x0 = max(0, x0)
    x1 = min(IW - 1, x1)
    if x1 < x0:
        return
    i = (y * IW + x0) * 3
    n = x1 - x0 + 1
    if alpha >= 1.0:
        px[i:i + n * 3] = bytes(color) * n
    else:
        r, g, b = color
        ia = 1.0 - alpha
        for k in range(i, i + n * 3, 3):
            px[k] = int(px[k] * ia + r * alpha)
            px[k + 1] = int(px[k + 1] * ia + g * alpha)
            px[k + 2] = int(px[k + 2] * ia + b * alpha)


def ellipse(cx, cy, rx, ry, color, alpha=1.0):
    cx, cy, rx, ry = cx * S, cy * S, rx * S, ry * S
    for y in range(int(cy - ry), int(cy + ry) + 1):
        t = (y - cy) / ry
        if abs(t) > 1:
            continue
        dx = rx * math.sqrt(1 - t * t)
        _span(y, int(cx - dx), int(cx + dx), color, alpha)


def circle(cx, cy, r, color, alpha=1.0):
    ellipse(cx, cy, r, r, color, alpha)


def rect(x0, y0, x1, y1, color, alpha=1.0):
    for y in range(int(y0 * S), int(y1 * S) + 1):
        _span(y, int(x0 * S), int(x1 * S), color, alpha)


def rrect(x0, y0, x1, y1, r, color, alpha=1.0):
    rect(x0 + r, y0, x1 - r, y1, color, alpha)
    rect(x0, y0 + r, x1, y1 - r, color, alpha)
    for cx, cy in ((x0 + r, y0 + r), (x1 - r, y0 + r),
                   (x0 + r, y1 - r), (x1 - r, y1 - r)):
        circle(cx, cy, r, color, alpha)


def polygon(pts, color, alpha=1.0):
    pts = [(x * S, y * S) for x, y in pts]
    ys = [p[1] for p in pts]
    for y in range(int(min(ys)), int(max(ys)) + 1):
        xs = []
        n = len(pts)
        for i in range(n):
            x1, y1 = pts[i]
            x2, y2 = pts[(i + 1) % n]
            if (y1 <= y < y2) or (y2 <= y < y1):
                xs.append(x1 + (y - y1) * (x2 - x1) / (y2 - y1))
        xs.sort()
        for i in range(0, len(xs) - 1, 2):
            _span(y, int(xs[i]), int(xs[i + 1]), color, alpha)


def rellipse(cx, cy, rx, ry, rot, color, alpha=1.0):
    """Filled ellipse rotated by rot radians."""
    pts = []
    for i in range(48):
        a = 2 * math.pi * i / 48
        x, y = rx * math.cos(a), ry * math.sin(a)
        pts.append((cx + x * math.cos(rot) - y * math.sin(rot),
                    cy + x * math.sin(rot) + y * math.cos(rot)))
    polygon(pts, color, alpha)


def blob(cx, cy, rx, ry, wobble, phase, color, alpha=1.0):
    """Irregular puddle / soil mound outline."""
    pts = []
    for i in range(56):
        a = 2 * math.pi * i / 56
        f = 1.0 + wobble * math.sin(3 * a + phase) \
            + wobble * 0.6 * math.sin(5 * a + phase * 2.0)
        pts.append((cx + rx * f * math.cos(a), cy + ry * f * math.sin(a)))
    polygon(pts, color, alpha)


def line(x1, y1, x2, y2, width, color, alpha=1.0):
    dist = math.hypot(x2 - x1, y2 - y1)
    steps = max(1, int(dist * S / max(1.0, width * S * 0.35)))
    for i in range(steps + 1):
        t = i / steps
        circle(x1 + (x2 - x1) * t, y1 + (y2 - y1) * t, width / 2,
               color, alpha)


def polyline(pts, width, color, alpha=1.0):
    for a, b in zip(pts, pts[1:]):
        line(a[0], a[1], b[0], b[1], width, color, alpha)


def arc(cx, cy, rx, ry, a0, a1, width, color, alpha=1.0, rot=0.0):
    steps = max(8, int(abs(a1 - a0) * max(rx, ry) * S / 3))
    pts = []
    for i in range(steps + 1):
        a = a0 + (a1 - a0) * i / steps
        x, y = rx * math.cos(a), ry * math.sin(a)
        pts.append((cx + x * math.cos(rot) - y * math.sin(rot),
                    cy + x * math.sin(rot) + y * math.cos(rot)))
    polyline(pts, width, color, alpha)


def bezier(p0, p1, p2, p3, width, color, alpha=1.0):
    pts = []
    for i in range(61):
        t = i / 60
        mt = 1 - t
        pts.append((
            mt ** 3 * p0[0] + 3 * mt * mt * t * p1[0]
            + 3 * mt * t * t * p2[0] + t ** 3 * p3[0],
            mt ** 3 * p0[1] + 3 * mt * mt * t * p1[1]
            + 3 * mt * t * t * p2[1] + t ** 3 * p3[1]))
    polyline(pts, width, color, alpha)


def sparkle(cx, cy, r, color):
    polygon([(cx, cy - r), (cx + r * 0.22, cy - r * 0.22), (cx + r, cy),
             (cx + r * 0.22, cy + r * 0.22), (cx, cy + r),
             (cx - r * 0.22, cy + r * 0.22), (cx - r, cy),
             (cx - r * 0.22, cy - r * 0.22)], color)


def leaf(cx, cy, length, width, rot, color):
    """Pointed leaf: two quadratic-ish edges from base to tip."""
    pts = []
    for i in range(21):
        t = i / 20
        x = length * (t - 0.5)
        y = -width * math.sin(math.pi * t)
        pts.append((cx + x * math.cos(rot) - y * math.sin(rot),
                    cy + x * math.sin(rot) + y * math.cos(rot)))
    for i in range(20, -1, -1):
        t = i / 20
        x = length * (t - 0.5)
        y = width * math.sin(math.pi * t) * 0.8
        pts.append((cx + x * math.cos(rot) - y * math.sin(rot),
                    cy + x * math.sin(rot) + y * math.cos(rot)))
    polygon(pts, color)
    tip = (cx + length * 0.5 * math.cos(rot),
           cy + length * 0.5 * math.sin(rot))
    base = (cx - length * 0.5 * math.cos(rot),
            cy - length * 0.5 * math.sin(rot))
    line(base[0], base[1], tip[0], tip[1], 3.5, LEAF_D, 0.7)


def paw_print(cx, cy, size, rot, color, alpha=0.85):
    """One little paw print: main pad plus four toes."""
    def place(dx, dy):
        return (cx + dx * math.cos(rot) - dy * math.sin(rot),
                cy + dx * math.sin(rot) + dy * math.cos(rot))
    mx, my = place(0, size * 0.25)
    rellipse(mx, my, size * 0.55, size * 0.45, rot, color, alpha)
    for dx, dy in ((-0.62, -0.42), (-0.22, -0.66), (0.22, -0.66),
                   (0.62, -0.42)):
        tx, ty = place(dx * size, dy * size)
        rellipse(tx, ty, size * 0.2, size * 0.27, rot, color, alpha)


class Rng:
    def __init__(self, seed):
        self.s = seed

    def next(self):
        self.s = (self.s * 1103515245 + 12345) & 0x7FFFFFFF
        return self.s / 0x7FFFFFFF


# ---------------------------------------------------------------- room

def room():
    # wall gradient
    for y in range(int(648 * S)):
        t = y / (648 * S)
        c = tuple(int(WALL_TOP[i] + (WALL_BOT[i] - WALL_TOP[i]) * t)
                  for i in range(3))
        _span(y, 0, IW - 1, c)
    # subtle wallpaper dots
    rng = Rng(4242)
    for row in range(9):
        for col in range(13):
            x = 44 + col * 80 + (40 if row % 2 else 0)
            y = 48 + row * 72
            circle(x, y, 5, WALL_DOT, 0.5)
    # floor planks
    rect(0, 648, W, H, FLOOR_A)
    plank_h = [648, 706, 772, 848, 934, 1024]
    for i in range(len(plank_h) - 1):
        if i % 2:
            rect(0, plank_h[i], W, plank_h[i + 1], FLOOR_B)
        line(0, plank_h[i], W, plank_h[i], 4, FLOOR_LINE, 0.8)
    for x, y0, y1 in ((210, 648, 706), (640, 648, 706), (420, 706, 772),
                      (880, 706, 772), (150, 772, 848), (560, 772, 848),
                      (330, 848, 934), (760, 848, 934), (90, 934, 1024),
                      (520, 934, 1024), (910, 934, 1024)):
        line(x, y0, x - 14, y1, 4, FLOOR_LINE, 0.55)
    # baseboard
    rect(0, 622, W, 650, BASEBOARD)
    line(0, 622, W, 622, 4, (226, 204, 172))
    line(0, 650, W, 650, 4, FLOOR_LINE, 0.7)
    # sunlight patch slanting from the window
    polygon([(120, 650), (360, 650), (560, 1024), (240, 1024)],
            (255, 240, 190), 0.20)
    window()
    picture()
    # rug
    ellipse(512, 876, 452, 138, INK)
    ellipse(512, 872, 446, 132, RUG)
    ellipse(512, 872, 398, 108, RUG_RING)
    ellipse(512, 872, 366, 94, RUG)
    ellipse(512, 872, 300, 70, RUG_D, 0.55)
    for i in range(18):
        a = 2 * math.pi * i / 18
        circle(512 + 382 * math.cos(a), 872 + 101 * math.sin(a), 6,
               RUG_RING, 0.9)


def window():
    x0, y0, x1, y1 = 78, 72, 336, 452
    # frame + sky
    rrect(x0 - 12, y0 - 12, x1 + 12, y1 + 12, 14, INK)
    rrect(x0 - 6, y0 - 6, x1 + 6, y1 + 6, 10, BASEBOARD)
    rect(x0, y0, x1, y1, SKY)
    rect(x0, 300, x1, y1, SKY_D, 0.55)
    # sun with rays
    for i in range(8):
        a = 2 * math.pi * i / 8 + 0.4
        line(268 + 44 * math.cos(a), 148 + 44 * math.sin(a),
             268 + 60 * math.cos(a), 148 + 60 * math.sin(a), 7, SUN)
    circle(268, 148, 38, SUN)
    circle(268, 148, 30, (255, 228, 130))
    # clouds + distant hill
    for cx, cy, rx, ry in ((140, 150, 52, 22), (176, 138, 40, 20),
                           (128, 262, 44, 18), (162, 252, 34, 16)):
        ellipse(cx, cy, rx, ry, CLOUD, 0.95)
    hill = [(x0, y1), (x0, 408)]
    for i in range(21):
        t = i / 20
        hill.append((x0 + (x1 - x0) * t,
                     408 - 34 * math.sin(math.pi * t) + 10 * t))
    hill.append((x1, y1))
    polygon(hill, (140, 206, 140))
    hill2 = [(x0, y1), (x0, 436)]
    for i in range(21):
        t = i / 20
        hill2.append((x0 + (x1 - x0) * t,
                      436 - 22 * math.sin(math.pi * (0.25 + 0.75 * t))))
    hill2.append((x1, y1))
    polygon(hill2, (112, 190, 122))
    # muntins
    line(207, y0, 207, y1, 10, BASEBOARD)
    line(x0, 262, x1, 262, 10, BASEBOARD)
    # curtains
    for side in (0, 1):
        cx = x0 + 6 if side == 0 else x1 - 6
        sgn = 1 if side == 0 else -1
        pts = [(cx, y0 - 18), (cx + sgn * 58, y0 - 18),
               (cx + sgn * 40, 240), (cx + sgn * 62, y1 + 26),
               (cx + sgn * 6, y1 + 26)]
        polygon(pts, INK)
        pts = [(cx + sgn * 4, y0 - 12), (cx + sgn * 52, y0 - 12),
               (cx + sgn * 35, 240), (cx + sgn * 56, y1 + 18),
               (cx + sgn * 8, y1 + 18)]
        polygon(pts, CURTAIN)
        for f in (0.35, 0.65):
            bezier((cx + sgn * 52 * f, y0 - 8),
                   (cx + sgn * 30 * f, 200),
                   (cx + sgn * 44 * f, 360),
                   (cx + sgn * 52 * f, y1 + 12), 5, CURTAIN_D, 0.8)
    # curtain rod + sill
    line(x0 - 34, y0 - 26, x1 + 34, y0 - 26, 9, FRAME)
    circle(x0 - 38, y0 - 26, 11, GOLD)
    circle(x1 + 38, y0 - 26, 11, GOLD)
    rrect(x0 - 22, y1 + 8, x1 + 22, y1 + 30, 8, BASEBOARD)
    line(x0 - 22, y1 + 30, x1 + 22, y1 + 30, 4, (226, 204, 172))


def picture():
    """Crooked framed fish picture -- knocked askew, of course."""
    cx, cy, hw, hh, rot = 812, 196, 118, 92, 0.13

    def pt(dx, dy):
        return (cx + dx * math.cos(rot) - dy * math.sin(rot),
                cy + dx * math.sin(rot) + dy * math.cos(rot))

    polygon([pt(-hw - 10, -hh - 10), pt(hw + 10, -hh - 10),
             pt(hw + 10, hh + 10), pt(-hw - 10, hh + 10)], INK)
    polygon([pt(-hw, -hh), pt(hw, -hh), pt(hw, hh), pt(-hw, hh)], FRAME)
    polygon([pt(-hw + 14, -hh + 14), pt(hw - 14, -hh + 14),
             pt(hw - 14, hh - 14), pt(-hw + 14, hh - 14)], CANVAS)
    # little waves
    for dy in (48, 66):
        pts = []
        for i in range(25):
            dx = -86 + 172 * i / 24
            pts.append(pt(dx, dy + 6 * math.sin(i * 1.4)))
        polyline(pts, 5, SKY_D)
    # fish body + tail + fin + eye
    rellipse(cx, cy - 6, 62, 34, rot, FISH)
    polygon([pt(52, -6), pt(96, -38), pt(96, 26)], (222, 120, 52))
    polygon([pt(-6, -34), pt(20, -58), pt(30, -30)], (222, 120, 52))
    ex, ey = pt(-34, -16)
    circle(ex, ey, 7, INK)
    circle(ex + 2, ey - 2, 2.5, CLOUD)
    arc(cx - 52, cy - 4, 16, 20, -1.1, 1.1, 5, (222, 120, 52), rot=rot)
    for dx, dy, r in ((30, -52, 8), (52, -70, 6), (-70, -58, 6)):
        bx, by = pt(dx, dy)
        arc(bx, by, r, r, 0, math.pi * 2, 4, SKY_D)


# ------------------------------------------------------------- the mess

def coffee_mess():
    # puddle with splashes
    blob(216, 930, 178, 46, 0.16, 1.3, COFFEE)
    blob(216, 926, 150, 36, 0.14, 2.1, COFFEE_L, 0.75)
    blob(180, 922, 84, 20, 0.12, 0.4, (186, 136, 86), 0.8)
    for x, y, r in ((44, 892, 12), (70, 958, 9), (392, 904, 10),
                    (420, 948, 7), (330, 972, 8), (96, 986, 7),
                    (452, 920, 6)):
        circle(x, y, r, COFFEE)
        circle(x - r * 0.3, y - r * 0.3, r * 0.3, COFFEE_L)
    # drip trail toward the cat
    for x, y, r in ((408, 896, 6), (436, 884, 5), (462, 876, 4)):
        circle(x, y, r, COFFEE, 0.9)


def foreground():
    """Knocked-over mug + paw prints, drawn in front of the cat."""
    # lighter paw prints pressed into the coffee puddle
    paw_print(318, 916, 20, 1.2, COFFEE_L, 0.55)
    paw_print(366, 896, 18, 1.35, COFFEE_L, 0.4)
    # soil paw prints trailing away from the pot across the rug
    paw_print(648, 948, 18, -1.15, SOIL_D, 0.65)
    paw_print(592, 972, 17, -1.35, SOIL_D, 0.45)
    # mug shadow
    ellipse(162, 908, 104, 22, SHADOW, 0.30)
    # handle, up in the air
    arc(204, 830, 40, 34, math.pi * 1.05, math.pi * 2.25, 17, INK)
    arc(204, 830, 40, 34, math.pi * 1.05, math.pi * 2.25, 10, MUG)
    # body: tapered cylinder lying on its side, opening to the left
    polygon([(94, 816), (238, 836), (238, 908), (94, 924)], INK)
    polygon([(100, 823), (232, 842), (232, 902), (100, 917)], MUG)
    # red stripe + polka dots (no lettering, ever)
    polygon([(162, 832), (196, 836), (196, 908), (162, 910)], MUG_RED)
    for x, y in ((126, 854), (126, 886), (214, 862), (214, 890)):
        circle(x, y, 8, MUG_RED, 0.85)
    # rim + dark coffee inside
    ellipse(96, 870, 30, 58, INK)
    ellipse(96, 870, 24, 51, MUG)
    ellipse(94, 872, 18, 44, COFFEE)
    ellipse(90, 856, 8, 20, COFFEE_L)
    # base ring
    ellipse(236, 872, 16, 38, INK)
    ellipse(236, 872, 11, 32, (232, 230, 222))
    # pouring stream into the puddle
    bezier((82, 908), (70, 932), (76, 946), (94, 958), 13, COFFEE)
    bezier((82, 908), (70, 932), (76, 946), (94, 958), 6, COFFEE_L)

def plant_pot():
    # soil spill first (under the pot rim)
    blob(902, 918, 116, 42, 0.20, 0.7, SOIL)
    blob(892, 910, 88, 32, 0.18, 2.4, SOIL_D, 0.85)
    blob(862, 902, 48, 20, 0.15, 4.0, SOIL_L, 0.8)
    # scattered clumps + crumbs
    rng = Rng(90210)
    for _ in range(46):
        x = 700 + rng.next() * 300
        y = 884 + rng.next() * 96
        r = 3 + rng.next() * 7
        circle(x, y, r, SOIL if rng.next() > 0.4 else SOIL_L, 0.95)
    for x, y, r in ((664, 936, 13), (700, 962, 10), (958, 856, 9),
                    (636, 900, 8)):
        circle(x, y, r, SOIL)
        circle(x - 3, y - 3, r * 0.4, SOIL_L)
    # soil paw prints
    paw_print(676, 892, 19, -1.1, SOIL_D, 0.75)
    paw_print(632, 918, 18, -1.3, SOIL_D, 0.55)
    # shadow
    ellipse(800, 906, 150, 26, SHADOW, 0.30)
    # pot body lying on its side, rim to the right
    polygon([(694, 726), (848, 692), (848, 896), (694, 864)], INK)
    polygon([(701, 733), (841, 700), (841, 888), (701, 857)], POT)
    # shading + highlight bands along the body
    polygon([(701, 800), (841, 820), (841, 888), (701, 857)], POT_D, 0.65)
    polygon([(701, 733), (841, 700), (841, 736), (701, 766)], POT_L, 0.8)
    # decorative groove rings (now vertical stripes)
    for fx in (0.30, 0.55, 0.80):
        x_top = 701 + (841 - 701) * fx
        y_top = 733 + (700 - 733) * fx
        y_bot = 857 + (888 - 857) * fx
        line(x_top, y_top + 6, x_top, y_bot - 6, 6, POT_D, 0.7)
    # base (left end)
    ellipse(700, 795, 22, 68, INK)
    ellipse(700, 795, 16, 60, POT_D)
    ellipse(698, 795, 9, 46, POT)
    # rim (right end) with soil visible inside
    ellipse(850, 794, 38, 106, INK)
    ellipse(850, 794, 31, 98, POT_L)
    ellipse(852, 794, 24, 86, POT)
    ellipse(854, 794, 18, 74, SOIL_D)
    ellipse(856, 780, 12, 52, SOIL)
    for x, y, r in ((848, 730, 7), (860, 800, 8), (846, 856, 6),
                    (858, 748, 5)):
        circle(x, y, r, SOIL_L)
    # broken shard in front
    polygon([(756, 928), (806, 910), (820, 946), (778, 958)], INK)
    polygon([(762, 928), (802, 916), (812, 942), (780, 950)], POT)
    polygon([(762, 928), (802, 916), (806, 930), (776, 938)], POT_L)
    # the plant, flopped out of the rim, leaves drooping
    bezier((856, 760), (912, 724), (952, 742), (962, 792), 9, LEAF_D)
    bezier((858, 800), (922, 800), (958, 828), (950, 876), 9, LEAF_D)
    bezier((854, 728), (896, 684), (938, 678), (966, 712), 8, LEAF_D)
    leaf(936, 742, 104, 26, 0.55, LEAF)
    leaf(958, 812, 96, 24, 1.15, LEAF_L)
    leaf(922, 690, 92, 23, -0.15, LEAF_L)
    leaf(896, 846, 84, 21, 1.55, LEAF)
    leaf(966, 716, 74, 19, 0.9, LEAF_D)
    # fallen leaves on the floor
    leaf(612, 958, 72, 17, 0.25, LEAF)
    leaf(884, 972, 66, 16, -0.35, LEAF_L)
    leaf(548, 916, 56, 14, 0.9, LEAF_D)
    # dust puff + flying soil bits near the rim
    for x, y, r in ((884, 668, 20), (916, 648, 15), (852, 640, 13)):
        circle(x, y, r, (255, 246, 228), 0.55)
    for x, y, r in ((896, 700, 6), (928, 724, 5), (868, 706, 4),
                    (944, 684, 4)):
        circle(x, y, r, SOIL)


# ------------------------------------------------------------------ cat

def cat():
    cx = 462  # cat centre line
    # ground shadow
    ellipse(cx, 902, 238, 40, SHADOW, 0.30)
    # tail curling up on the left, tip flicked with pride
    bezier((300, 848), (188, 856), (164, 700), (218, 592), 74, INK)
    bezier((300, 848), (188, 856), (164, 700), (218, 592), 58, CAT)
    bezier((218, 592), (238, 540), (292, 528), (316, 566), 58, CAT)
    bezier((218, 592), (238, 540), (292, 528), (316, 566), 74, INK,
           alpha=0.0)
    # tail stripes + cream tip
    for x1, y1, x2, y2 in ((168, 748, 224, 762), (170, 664, 226, 672),
                           (206, 592, 258, 574)):
        line(x1, y1, x2, y2, 15, CAT_D, 0.9)
    circle(312, 564, 27, CREAM)
    arc(312, 564, 27, 27, math.pi * 0.7, math.pi * 1.7, 7, INK, 0.35)
    # haunches (sitting pear shape)
    ellipse(cx, 726, 214, 176, INK)
    ellipse(cx, 720, 206, 168, CAT)
    ellipse(cx - 120, 776, 96, 104, CAT_L, 0.55)
    ellipse(cx + 128, 784, 88, 96, CAT_D, 0.35)
    # hind paws splayed at the base
    for sgn in (-1, 1):
        ellipse(cx + sgn * 156, 868, 62, 30, INK)
        ellipse(cx + sgn * 156, 864, 56, 26, CAT)
        ellipse(cx + sgn * 174, 860, 30, 18, CREAM)
        for dx in (-14, 6):
            line(cx + sgn * 184 + dx, 848, cx + sgn * 184 + dx, 870,
                 4.5, CAT_D)
    # right front leg reaching out to claim the pot
    line(cx + 96, 612, 706, 712, 76, INK)
    line(cx + 96, 612, 706, 712, 62, CAT)
    line(cx + 116, 596, 688, 688, 18, CAT_L, 0.65)
    for t in (0.42, 0.66):
        x = cx + 96 + (706 - cx - 96) * t
        y = 612 + (712 - 612) * t
        line(x - 10, y - 24, x + 14, y + 22, 12, CAT_D, 0.85)
    # chest, held high and proud
    ellipse(cx, 574, 172, 188, INK)
    ellipse(cx, 568, 164, 180, CAT)
    ellipse(cx - 62, 500, 92, 118, CAT_L, 0.6)
    # cream belly / chest bib
    ellipse(cx, 652, 104, 148, CREAM)
    ellipse(cx, 560, 78, 96, CREAM)
    # chest fluff zigzag
    for i, dx in enumerate((-52, -26, 0, 26, 52)):
        polygon([(cx + dx - 15, 486 + abs(dx) * 0.35),
                 (cx + dx + 15, 486 + abs(dx) * 0.35),
                 (cx + dx, 530 + abs(dx) * 0.35)], CREAM)
    # side stripes on the body
    for sgn in (-1, 1):
        for dy, ln in ((560, 22), (612, 26), (664, 22)):
            arc(cx + sgn * 118, dy, ln, 18,
                math.pi * (0.15 if sgn > 0 else 0.65),
                math.pi * (0.85 if sgn > 0 else 1.35), 11, CAT_D, 0.85)
    # left front leg, planted straight and prim
    line(cx - 74, 668, cx - 80, 848, 76, INK)
    line(cx - 74, 668, cx - 80, 848, 62, CAT)
    line(cx - 96, 700, cx - 100, 820, 20, CAT_L, 0.7)
    ellipse(cx - 74, 658, 32, 36, CAT)
    ellipse(cx - 80, 866, 48, 27, INK)
    ellipse(cx - 80, 862, 43, 23, CREAM)
    for dx in (-16, 0, 16):
        line(cx - 80 + dx, 848, cx - 80 + dx, 870, 4.5, CAT_D)
    # the claiming paw, resting on top of the overturned pot
    ellipse(726, 714, 52, 34, INK)
    ellipse(726, 710, 47, 30, CAT)
    ellipse(738, 716, 34, 22, CREAM)
    for dx in (-24, -6, 12, 28):
        line(726 + dx, 692, 726 + dx - 3, 718, 4.5, CAT_D)
    ellipse(742, 724, 22, 10, PINK, 0.4)  # paw pad hint
    head(cx)
    # pride sparkles around the head
    for x, y, r in ((216, 300, 22), (700, 268, 26), (756, 392, 17),
                    (186, 452, 15), (664, 150, 15)):
        sparkle(x, y, r, GOLD)
        sparkle(x, y, r * 0.45, (255, 240, 190))


def head(cx):
    cy = 352
    # ears
    for sgn in (-1, 1):
        bx = cx + sgn * 118
        polygon([(bx - 66, cy - 84), (bx + sgn * 26, cy - 216),
                 (bx + 72, cy - 62)], INK)
        polygon([(bx - 56, cy - 88), (bx + sgn * 24, cy - 198),
                 (bx + 62, cy - 68)], CAT)
        polygon([(bx - 30, cy - 92), (bx + sgn * 20, cy - 168),
                 (bx + 38, cy - 78)], PINK)
    # head
    ellipse(cx, cy, 182, 152, INK)
    ellipse(cx, cy - 6, 174, 145, CAT)
    ellipse(cx - 58, cy - 74, 104, 72, CAT_L, 0.65)
    # forehead tabby stripes
    for dx, ln in ((-52, 40), (-18, 50), (18, 50), (52, 40)):
        line(cx + dx, cy - 140, cx + dx * 1.06, cy - 140 + ln, 12,
             CAT_D, 0.9)
    # cheek stripes
    for sgn in (-1, 1):
        for dy in (-6, 30):
            arc(cx + sgn * 152, cy + dy, 34, 16,
                math.pi * (0.2 if sgn > 0 else 0.55),
                math.pi * (0.8 if sgn > 0 else 1.45), 10, CAT_D, 0.85)
    # cream muzzle + chin, lifted high
    ellipse(cx, cy + 66, 104, 74, CREAM)
    ellipse(cx - 66, cy + 52, 52, 44, CREAM, 0.9)
    ellipse(cx + 66, cy + 52, 52, 44, CREAM, 0.9)
    # blush
    ellipse(cx - 118, cy + 44, 32, 18, BLUSH, 0.65)
    ellipse(cx + 118, cy + 44, 32, 18, BLUSH, 0.65)
    # smug closed eyes: happy upward arcs, brows raised
    for sgn in (-1, 1):
        ex = cx + sgn * 74
        arc(ex, cy - 6, 38, 26, math.pi * 1.08, math.pi * 1.92, 11, INK)
        arc(ex, cy - 58, 34, 18, math.pi * 1.15, math.pi * 1.85, 8,
            CAT_D)
        # little lash flick at the outer corner
        line(ex + sgn * 36, cy - 14, ex + sgn * 50, cy - 26, 8, INK)
    # nose
    polygon([(cx - 17, cy + 34), (cx + 17, cy + 34), (cx, cy + 56)],
            INK)
    polygon([(cx - 13, cy + 36), (cx + 13, cy + 36), (cx, cy + 52)],
            PINK)
    ellipse(cx - 5, cy + 40, 5, 3, (255, 220, 224))
    # smug smirk: small curve pulled to one side, tiny fang of triumph
    line(cx, cy + 54, cx, cy + 68, 6, INK)
    arc(cx + 26, cy + 62, 30, 20, math.pi * 0.05, math.pi * 0.95, 8,
        INK)
    arc(cx - 22, cy + 64, 22, 15, math.pi * 0.15, math.pi * 0.8, 7,
        INK)
    polygon([(cx + 38, cy + 76), (cx + 52, cy + 74), (cx + 45, cy + 94)],
            CREAM)
    line(cx + 38, cy + 76, cx + 45, cy + 94, 3.5, INK, 0.6)
    line(cx + 52, cy + 74, cx + 45, cy + 94, 3.5, INK, 0.6)
    # whiskers, fanned wide with satisfaction
    for sgn in (-1, 1):
        for dy, lift in ((34, -26), (52, -4), (70, 20)):
            bezier((cx + sgn * 62, cy + dy),
                   (cx + sgn * 140, cy + dy + lift * 0.5),
                   (cx + sgn * 196, cy + dy + lift),
                   (cx + sgn * 238, cy + dy + lift * 1.25),
                   4.5, (255, 255, 255), 0.9)


# ---------------------------------------------------------------- output

def downsample():
    out = bytearray(W * H * 3)
    for y in range(H):
        r0 = (2 * y) * IW * 3
        r1 = (2 * y + 1) * IW * 3
        o = y * W * 3
        for x in range(W):
            i0 = r0 + 6 * x
            i1 = r1 + 6 * x
            j = o + 3 * x
            out[j] = (px[i0] + px[i0 + 3] + px[i1] + px[i1 + 3]) >> 2
            out[j + 1] = (px[i0 + 1] + px[i0 + 4] + px[i1 + 1]
                        + px[i1 + 4]) >> 2
            out[j + 2] = (px[i0 + 2] + px[i0 + 5] + px[i1 + 2]
                        + px[i1 + 5]) >> 2
    return bytes(out)


def png_bytes(rgb):
    raw = bytearray()
    stride = W * 3
    for y in range(H):
        raw.append(0)
        raw += rgb[y * stride:(y + 1) * stride]

    def chunk(kind, data):
        body = kind + data
        return (struct.pack(">I", len(data)) + body
                + struct.pack(">I", zlib.crc32(body) & 0xFFFFFFFF))

    ihdr = struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0)
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr)
            + chunk(b"IDAT", zlib.compress(bytes(raw), 9))
            + chunk(b"IEND", b""))


def main():
    room()
    coffee_mess()
    plant_pot()
    cat()
    foreground()
    data = png_bytes(downsample())
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR") or "/output"
    try:
        os.makedirs(out_dir, exist_ok=True)
        path = os.path.join(out_dir, "entry.png")
        with open(path, "wb") as f:
            f.write(data)
        os.chmod(path, 0o644)
        print("wrote %s (%d bytes)" % (path, len(data)))
    except OSError:
        with open("entry.png", "wb") as f:
            f.write(data)
        print("wrote entry.png (%d bytes)" % len(data))


if __name__ == "__main__":
    main()
