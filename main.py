"""First Slice, 500 Grams - one 1024x1024 picture, pure stdlib.

A tiny flour-dusted kitchen robot kneels and proudly presents a
hilariously lopsided sourdough loaf on a tray to a small mouse
holding up a plate: the first slice is cut, steam curling, in a
warm textured storybook kitchen. Rendered with a small scanline
rasteriser at 2x supersampling, then box-downsampled.
Deterministic: speckles come from a seeded LCG, no clock, no
randomness module, no files read. Writes /output/entry.png
(falls back to ./entry.png locally).
"""

import math
import os
import struct
import zlib

W = 1024
SS = 2
S = W * SS

CREAM = (243, 231, 201)
WALL = (238, 222, 188)
SAGE = (164, 180, 148)
SAGE_D = (112, 136, 104)
TEAL = (92, 152, 146)
TEAL_D = (62, 116, 112)
MINT = (168, 214, 196)
INK = (74, 48, 36)
TERRA = (192, 108, 78)
TERRA_D = (164, 86, 60)
RED = (176, 82, 72)
GOLD = (216, 162, 86)
GOLD_D = (186, 128, 62)
CRUST = (198, 138, 72)
CRUMB = (246, 226, 182)
SKY = (172, 206, 220)
WOOD = (166, 120, 82)
WOOD_D = (132, 92, 60)
WHITE = (252, 250, 244)
GREY = (150, 148, 152)
PINK = (232, 168, 160)
CHALK = (52, 78, 70)
YELLOW = (232, 196, 110)


class Canvas:
    def __init__(self):
        self.px = bytearray(S * S * 3)

    def set(self, x, y, col):
        if 0 <= x < S and 0 <= y < S:
            i = (y * S + x) * 3
            self.px[i:i + 3] = bytes(col)

    def rect(self, x0, y0, x1, y1, col):
        x0, y0 = max(0, int(x0 * SS)), max(0, int(y0 * SS))
        x1, y1 = min(S, int(x1 * SS)), min(S, int(y1 * SS))
        row = bytes(col) * max(0, x1 - x0)
        for y in range(y0, y1):
            i = (y * S + x0) * 3
            self.px[i:i + len(row)] = row

    def ellipse(self, cx, cy, rx, ry, col):
        cx, cy, rx, ry = cx * SS, cy * SS, rx * SS, ry * SS
        for y in range(max(0, int(cy - ry)), min(S, int(cy + ry) + 1)):
            t = (y - cy) / ry
            if abs(t) >= 1:
                continue
            dx = rx * math.sqrt(1 - t * t)
            x0, x1 = max(0, int(cx - dx)), min(S, int(cx + dx))
            row = bytes(col) * max(0, x1 - x0)
            i = (y * S + x0) * 3
            self.px[i:i + len(row)] = row

    def disc(self, cx, cy, r, col):
        self.ellipse(cx, cy, r, r, col)

    def poly(self, pts, col):
        pts = [(x * SS, y * SS) for x, y in pts]
        ys = [p[1] for p in pts]
        for y in range(max(0, int(min(ys))), min(S, int(max(ys)) + 1)):
            xs = []
            n = len(pts)
            for i in range(n):
                x0, y0 = pts[i]
                x1, y1 = pts[(i + 1) % n]
                if (y0 <= y < y1) or (y1 <= y < y0):
                    xs.append(x0 + (y - y0) * (x1 - x0) / (y1 - y0))
            xs.sort()
            for i in range(0, len(xs) - 1, 2):
                x0, x1 = max(0, int(xs[i])), min(S, int(xs[i + 1]))
                row = bytes(col) * max(0, x1 - x0)
                j = (y * S + x0) * 3
                self.px[j:j + len(row)] = row

    def line(self, x0, y0, x1, y1, w, col):
        steps = max(2, int(math.hypot(x1 - x0, y1 - y0) * SS / max(1, w)))
        for i in range(steps + 1):
            t = i / steps
            self.disc(x0 + (x1 - x0) * t, y0 + (y1 - y0) * t, w / 2, col)

    def rrect(self, x0, y0, x1, y1, r, col):
        self.rect(x0 + r, y0, x1 - r, y1, col)
        self.rect(x0, y0 + r, x1, y1 - r, col)
        for cx, cy in [(x0 + r, y0 + r), (x1 - r, y0 + r),
                       (x0 + r, y1 - r), (x1 - r, y1 - r)]:
            self.disc(cx, cy, r, col)

    def orect(self, x0, y0, x1, y1, r, fill, w=5):
        self.rrect(x0 - w, y0 - w, x1 + w, y1 + w, r + w, INK)
        self.rrect(x0, y0, x1, y1, r, fill)

    def oellipse(self, cx, cy, rx, ry, fill, w=5):
        self.ellipse(cx, cy, rx + w, ry + w, INK)
        self.ellipse(cx, cy, rx, ry, fill)


class Rng:
    def __init__(self, seed):
        self.s = seed

    def next(self, n):
        self.s = (self.s * 1103515245 + 12345) & 0x7FFFFFFF
        return self.s % n


def wallpaper(c):
    c.rect(0, 0, W, 706, WALL)
    # diamond lattice + dot motif, muted sage on cream
    for y in range(0, 706 * SS):
        fy = y / SS
        row = y * S * 3
        for x in range(S):
            fx = x / SS
            a = (fx + fy) % 13
            b = (fx - fy) % 13
            if a < 2.3 or b < 2.3:
                col = SAGE
            elif (fx % 13 < 4 and fy % 13 < 4):
                col = TERRA
            elif ((fx + 7.5) % 13 < 3.2 and (fy + 7.5) % 13 < 3.2):
                col = SAGE_D
            else:
                continue
            i = row + x * 3
            c.px[i:i + 3] = bytes(col)


def floor(c):
    # subway tile band
    c.rect(0, 700, W, 764, TEAL_D)
    for r in range(2):
        y = 704 + r * 30
        off = 28 if r else 0
        for x in range(-1, 20):
            c.rect(x * 56 + off + 3, y, x * 56 + off + 53, y + 26,
                   MINT if (x + r) % 2 else TEAL)
    # checker floor, rows grow toward viewer
    y = 764
    heights = [26, 30, 36, 44, 54, 70]
    for r, h in enumerate(heights):
        for x in range(18):
            col = TERRA if (x + r) % 2 else CREAM
            c.rect(x * 58 + 2, y + 2, x * 58 + 56, y + h - 2, col)
            if (x + r) % 2:
                c.disc(x * 58 + 29, y + h / 2, 5, TERRA_D)
            else:
                c.disc(x * 58 + 29, y + h / 2, 4, TERRA)
        y += h
    # patterned rug under the actors
    c.oellipse(512, 918, 400, 92, RED, 4)
    c.ellipse(512, 918, 356, 76, CREAM)
    c.ellipse(512, 918, 312, 60, TEAL)
    c.ellipse(512, 918, 262, 46, CREAM)
    for i in range(24):
        a = i * math.pi / 12
        c.disc(512 + 334 * math.cos(a), 918 + 68 * math.sin(a), 7, TERRA)
    for i in range(18):
        a = i * math.pi / 9
        c.disc(512 + 236 * math.cos(a), 918 + 40 * math.sin(a), 6, RED)


def window(c):
    c.orect(56, 84, 292, 372, 10, SKY, 6)
    c.disc(238, 138, 30, YELLOW)
    c.oellipse(140, 150, 52, 20, WHITE, 3)
    c.oellipse(196, 176, 44, 17, WHITE, 3)
    c.poly([(56, 372), (150, 268), (226, 372)], SAGE)
    c.poly([(150, 372), (238, 292), (292, 372)], SAGE_D)
    c.rect(166, 84, 182, 372, WOOD_D)
    c.rect(56, 218, 292, 234, WOOD_D)
    # striped curtains
    for side, x0 in [(0, 40), (1, 268)]:
        for i in range(5):
            c.rect(x0 + i * 11, 66, x0 + i * 11 + 8, 330,
                   RED if i % 2 else CREAM)
        c.poly([(x0, 330), (x0 + 55, 330), (x0 + 40, 386),
                (x0 + 12, 386)], RED)
    c.rect(34, 58, 314, 74, WOOD_D)
    # sill plant
    c.poly([(120, 372), (196, 372), (184, 420), (132, 420)], TERRA)
    c.rect(114, 360, 202, 378, TERRA_D)
    for dx, dy in [(-34, -34), (0, -52), (34, -34), (-18, -58),
                   (20, -60)]:
        c.line(158, 364, 158 + dx, 364 + dy, 7, SAGE_D)
        c.oellipse(158 + dx, 360 + dy, 17, 11, SAGE, 3)


def shelf(c):
    c.rect(688, 196, 982, 214, WOOD)
    c.rect(688, 214, 982, 222, WOOD_D)
    jars = [(724, 92, RED), (792, 116, GOLD), (862, 84, TEAL),
            (930, 106, TERRA)]
    rng = Rng(77)
    for cx, h, col in jars:
        c.orect(cx - 27, 196 - h, cx + 27, 196, 9, CREAM, 4)
        for _ in range(46):
            c.disc(cx - 20 + rng.next(40), 196 - h + 12 + rng.next(h - 22),
                   3.4, col)
        c.rect(cx - 29, 188 - h, cx + 29, 202 - h, WOOD_D)
        c.rect(cx - 15, 158, cx + 15, 184, WHITE)
        c.line(cx - 9, 171, cx + 9, 171, 4, INK)
    # hanging pans and utensils
    for cx, r, col in [(726, 34, GREY), (806, 27, TERRA),
                       (876, 31, TEAL), (946, 24, GOLD)]:
        c.line(cx, 222, cx, 252, 6, INK)
        c.oellipse(cx, 252 + r, r, r, col, 4)
        c.ellipse(cx, 252 + r, r * 0.62, r * 0.62, CREAM)
        c.disc(cx, 252 + r, 6, INK)


SEG = {"0": "abcdef", "1": "bc", "2": "abged", "3": "abgcd",
       "4": "fgbc", "5": "afgcd", "6": "afgedc", "7": "abc",
       "8": "abcdefg", "9": "abfgcd"}


def digit(c, x, y, s, ch, col):
    w, h = s * 0.58, s
    segs = {"a": (x, y, x + w, y), "b": (x + w, y, x + w, y + h / 2),
            "c": (x + w, y + h / 2, x + w, y + h),
            "d": (x, y + h, x + w, y + h),
            "e": (x, y + h / 2, x, y + h), "f": (x, y, x, y + h / 2),
            "g": (x, y + h / 2, x + w, y + h / 2)}
    for k in SEG[ch]:
        a, b, d, e = segs[k]
        c.line(a, b, d, e, 7, col)


def chalkboard(c):
    c.orect(372, 56, 664, 206, 8, CHALK, 7)
    c.rect(372, 56, 664, 68, WOOD)
    for i, ch in enumerate("500"):
        digit(c, 404 + i * 44, 86, 52, ch, WHITE)
    c.disc(548, 132, 7, WHITE)
    for i, ch in enumerate("230"):
        digit(c, 404 + i * 44, 146, 40, ch, YELLOW)
    for i, ch in enumerate("38"):
        digit(c, 556 + i * 36, 146, 40, ch, MINT)
    c.line(578, 104, 640, 104, 6, WHITE)
    c.line(578, 122, 624, 122, 6, WHITE)


def bunting(c):
    cols = [RED, YELLOW, TEAL, TERRA, SAGE]
    for i in range(14):
        x = 18 + i * 72
        y = 26 + int(16 * math.sin(i * 0.9))
        c.poly([(x, y), (x + 56, y + 4), (x + 28, y + 58)], cols[i % 5])
        c.disc(x + 28, y + 22, 6, CREAM)


def loaf(c, cx, cy):
    # tray
    c.oellipse(cx, cy + 108, 196, 34, GREY, 5)
    c.ellipse(cx, cy + 100, 176, 27, CREAM)
    # lopsided loaf: big left lobe, drooping right lobe
    c.oellipse(cx - 58, cy, 150, 104, CRUST, 6)
    c.oellipse(cx + 96, cy + 44, 96, 72, CRUST, 6)
    c.ellipse(cx - 58, cy - 26, 128, 76, GOLD)
    c.ellipse(cx + 96, cy + 26, 76, 52, GOLD)
    # scoring slashes
    for dx, dy in [(-140, -52), (-78, -74), (-14, -66), (52, -30),
                   (112, 6)]:
        c.line(cx + dx, cy + dy + 26, cx + dx + 44, cy + dy - 14, 13,
               CRUMB)
        c.line(cx + dx, cy + dy + 26, cx + dx + 44, cy + dy - 14, 5,
               GOLD_D)
    # crust hatch + seeds
    rng = Rng(1234)
    for _ in range(240):
        a = rng.next(628) / 100
        r = 36 + rng.next(104)
        x = cx - 40 + r * math.cos(a) * 1.25
        y = cy + 6 + r * math.sin(a) * 0.72
        c.line(x, y, x + 13, y - 7, 3.6, GOLD_D)
    for _ in range(46):
        a = rng.next(628) / 100
        r = 30 + rng.next(104)
        c.ellipse(cx - 40 + r * math.cos(a) * 1.28,
                  cy + r * math.sin(a) * 0.7, 6, 3.4, CREAM)
    # cut face + leaning first slice
    c.oellipse(cx + 158, cy + 58, 42, 58, CRUMB, 5)
    for dx, dy in [(-16, -26), (10, -8), (-8, 16), (16, 30), (-20, 34)]:
        c.disc(cx + 158 + dx, cy + 58 + dy, 6, GOLD)
    # leaning slice: rounded-top bread slice, crust rim, crumb holes
    c.oellipse(cx + 238, cy + 92, 46, 52, CRUST, 5)
    c.rect(cx + 192, cy + 92, cx + 284, cy + 146, CRUST)
    c.ellipse(cx + 238, cy + 92, 36, 42, CRUMB)
    c.rect(cx + 202, cy + 92, cx + 274, cy + 138, CRUMB)
    for dx, dy in [(220, 78), (252, 96), (228, 118), (258, 128)]:
        c.disc(cx + dx, cy + dy, 6, GOLD)
    # steam curls
    for dx in (-110, -20, 70):
        pts = [(cx + dx + 16 * math.sin(t / 9), cy - 118 - t)
               for t in range(0, 76, 8)]
        for i in range(len(pts) - 1):
            c.line(pts[i][0], pts[i][1], pts[i + 1][0], pts[i + 1][1],
                   7, WHITE)


def robot(c):
    # kneeling legs + feet
    c.oellipse(356, 856, 86, 40, TEAL_D, 6)
    c.oellipse(478, 872, 92, 38, TEAL_D, 6)
    c.oellipse(292, 892, 52, 24, RED, 5)
    c.oellipse(548, 896, 56, 24, RED, 5)
    for x in (272, 312, 528, 568):
        c.line(x, 884, x, 902, 5, CREAM)
    # body with panel seams, rivets, apron
    c.orect(300, 540, 528, 852, 64, TEAL, 7)
    c.rect(300, 640, 528, 654, TEAL_D)
    c.rect(300, 760, 528, 774, TEAL_D)
    c.poly([(344, 654), (484, 654), (506, 852), (322, 852)], CREAM)
    for i in range(8):
        c.line(348 + i * 19, 662, 340 + i * 22, 844, 4, TERRA)
    for i in range(9):
        c.line(338, 676 + i * 19, 490, 676 + i * 19, 3.4, GOLD)
    # chest gauge + vent slits above the apron
    c.oellipse(356, 596, 27, 27, CREAM, 4)
    for i in range(8):
        a = i * math.pi / 4
        c.line(356 + 17 * math.cos(a), 596 + 17 * math.sin(a),
               356 + 23 * math.cos(a), 596 + 23 * math.sin(a), 4, INK)
    c.line(356, 596, 372, 582, 6, RED)
    for i in range(5):
        c.line(408, 578 + i * 13, 492, 578 + i * 13, 6, TEAL_D)
    c.orect(376, 742, 452, 812, 12, WHITE, 4)
    c.line(376, 770, 452, 770, 5, RED)
    c.disc(414, 716, 17, RED)
    c.disc(414, 716, 8, YELLOW)
    rng = Rng(99)
    for _ in range(38):
        c.disc(316 + rng.next(196), 556 + rng.next(90), 4, MINT)
    for x, y in [(322, 566), (506, 566), (322, 826), (506, 826)]:
        c.disc(x, y, 8, GOLD)
        c.disc(x, y, 3.4, INK)
    # arms reaching right, presenting the tray
    c.line(500, 612, 640, 668, 52, TEAL)
    c.line(500, 612, 640, 668, 52, TEAL)
    c.line(488, 700, 612, 724, 46, TEAL_D)
    c.oellipse(652, 672, 34, 28, MINT, 5)
    c.oellipse(624, 728, 32, 26, MINT, 5)
    for dx in (-16, 0, 16):
        c.line(652 + dx, 656, 652 + dx, 636, 9, MINT)
    # head: big, earnest, flour-dusted
    c.orect(282, 286, 546, 548, 92, MINT, 7)
    c.poly([(356, 548), (472, 548), (452, 496), (376, 496)], TEAL_D)
    c.rect(282, 462, 546, 478, TEAL)
    # ears / side dials
    c.oellipse(276, 420, 30, 44, GOLD, 5)
    c.oellipse(552, 420, 30, 44, GOLD, 5)
    c.disc(276, 420, 11, RED)
    c.disc(552, 420, 11, RED)
    # antenna with heart
    c.line(414, 288, 414, 224, 11, INK)
    c.disc(392, 208, 21, RED)
    c.disc(436, 208, 21, RED)
    c.poly([(374, 216), (454, 216), (414, 264)], RED)
    c.disc(398, 200, 7, WHITE)
    # face screen
    c.orect(322, 330, 506, 472, 58, CHALK, 5)
    # eyes looking right toward the mouse, beaming
    for cx in (378, 456):
        c.ellipse(cx, 396, 27, 34, WHITE)
        c.disc(cx + 9, 402, 15, INK)
        c.disc(cx + 14, 394, 6, WHITE)
    c.line(348, 348, 402, 340, 9, WHITE)
    c.line(430, 340, 484, 348, 9, WHITE)
    c.oellipse(340, 446, 24, 15, PINK, 3)
    c.oellipse(488, 446, 24, 15, PINK, 3)
    # open proud smile, drawn last so nothing covers it
    c.ellipse(414, 444, 32, 22, INK)
    c.ellipse(414, 456, 19, 10, PINK)
    # flour dust on head and shoulders
    rng = Rng(4242)
    for _ in range(70):
        c.disc(300 + rng.next(228), 296 + rng.next(44), 5, WHITE)
    for _ in range(46):
        c.disc(306 + rng.next(216), 540 + rng.next(40), 4.6, WHITE)
    c.oellipse(352, 306, 30, 11, WHITE, 3)


def mouse(c):
    # tail curl
    pts = [(918, 872), (962, 856), (976, 812), (950, 786), (922, 800)]
    for i in range(len(pts) - 1):
        c.line(pts[i][0], pts[i][1], pts[i + 1][0], pts[i + 1][1], 9,
               PINK)
    # body, head, ears
    c.oellipse(852, 838, 74, 62, GREY, 6)
    c.ellipse(838, 856, 44, 40, CREAM)
    c.oellipse(806, 748, 34, 34, GREY, 5)
    c.oellipse(884, 738, 36, 36, GREY, 5)
    c.disc(806, 748, 18, PINK)
    c.disc(884, 738, 19, PINK)
    c.oellipse(842, 782, 56, 50, GREY, 6)
    c.poly([(796, 796), (742, 818), (798, 838)], GREY)
    c.disc(748, 818, 10, RED)
    for dy in (-12, 0, 12):
        c.line(756, 818 + dy // 2, 706, 812 + dy, 3.4, INK)
    c.ellipse(826, 772, 15, 19, WHITE)
    c.disc(820, 776, 8.4, INK)
    c.disc(823, 770, 3.4, WHITE)
    c.oellipse(872, 806, 17, 11, PINK, 3)
    c.ellipse(812, 826, 15, 10, INK)
    c.ellipse(812, 820, 15, 8, GREY)
    # arms holding plate up, napkin tucked
    c.line(806, 830, 742, 786, 24, GREY)
    c.line(872, 842, 806, 800, 24, GREY)
    c.oellipse(716, 776, 66, 20, WHITE, 5)
    c.ellipse(716, 772, 46, 13, SKY)
    c.poly([(884, 846), (930, 830), (924, 884), (888, 892)], WHITE)
    c.line(892, 852, 922, 842, 4, RED)
    c.oellipse(806, 904, 36, 16, PINK, 4)
    c.oellipse(896, 904, 36, 16, PINK, 4)


def side_table(c):
    # checkered cloth table, left: rolling pin, bowl, flour sack
    for r in range(9):
        for i in range(12):
            c.rect(48 + i * 19, 512 + r * 19, 48 + i * 19 + 17,
                   512 + r * 19 + 17, RED if (i + r) % 2 else CREAM)
    c.rect(40, 500, 284, 516, WOOD_D)
    c.rect(58, 684, 78, 806, WOOD_D)
    c.rect(246, 684, 266, 806, WOOD_D)
    # rolling pin
    c.line(84, 478, 214, 452, 30, WOOD)
    c.line(62, 484, 88, 477, 13, WOOD_D)
    c.line(210, 453, 238, 446, 13, WOOD_D)
    for i in range(7):
        c.line(102 + i * 16, 462 - i * 2, 102 + i * 16, 486 - i * 2,
               4, WOOD_D)
    # flour sack with digit anchor
    c.orect(96, 556, 196, 676, 22, CREAM, 5)
    c.rect(96, 556, 196, 584, TERRA)
    for i, ch in enumerate("500"):
        digit(c, 112 + i * 27, 600, 34, ch, TERRA_D)
    c.line(112, 652, 180, 652, 5, TERRA_D)
    # mixing bowl with dough
    c.poly([(206, 596), (282, 596), (262, 656), (226, 656)], TEAL)
    c.oellipse(244, 596, 40, 15, CRUMB, 4)
    for i in range(5):
        c.line(216 + i * 14, 612, 222 + i * 12, 646, 4, TEAL_D)


def clock(c):
    c.oellipse(928, 452, 58, 58, CREAM, 6)
    c.ellipse(928, 452, 46, 46, WHITE)
    for i in range(12):
        a = i * math.pi / 6
        c.line(928 + 36 * math.cos(a), 452 + 36 * math.sin(a),
               928 + 44 * math.cos(a), 452 + 44 * math.sin(a), 5, INK)
    c.line(928, 452, 928, 420, 7, INK)
    c.line(928, 452, 952, 466, 7, RED)
    c.disc(928, 452, 7, INK)
    # patterned oven mitt hanging left of the clock
    c.line(796, 500, 796, 528, 6, INK)
    c.orect(764, 528, 828, 622, 26, RED, 5)
    c.oellipse(828, 586, 20, 30, RED, 5)
    for r in range(5):
        for i in range(3):
            c.disc(780 + i * 17, 546 + r * 17, 5, CREAM)


def foreground(c):
    rng = Rng(2026)
    # flour footprints and dust
    for x, y in [(220, 884), (262, 922), (196, 950), (640, 930),
                 (688, 892)]:
        c.oellipse(x, y, 24, 13, WHITE, 3)
    for _ in range(260):
        c.disc(60 + rng.next(900), 780 + rng.next(220), 3.2, WHITE)
    # wheat stalks in a jug, left
    c.poly([(96, 824), (176, 824), (162, 934), (110, 934)], TEAL)
    c.rect(90, 810, 182, 830, TEAL_D)
    for dx in (-62, -32, -4, 26, 56):
        c.line(136, 816, 136 + dx, 686, 5, GOLD_D)
        for t in range(6):
            x = 136 + dx * (0.8 + t * 0.04)
            y = 752 - t * 14
            c.line(x, y, x - 17, y - 15, 11, GOLD)
            c.line(x, y - 6, x + 17, y - 21, 11, GOLD)
    # eggs + measuring cup, right foreground
    for x, y in [(636, 952), (682, 964), (658, 926)]:
        c.oellipse(x, y, 24, 30, CREAM, 4)
    c.poly([(724, 916), (792, 916), (780, 976), (736, 976)], GREY)
    for i in range(3):
        c.line(736, 934 + i * 14, 764, 934 + i * 14, 4, INK)
    # scattered hearts of steam-side charm
    for x, y, s in [(640, 300, 15), (700, 356, 11), (596, 238, 10)]:
        c.disc(x - s * 0.55, y, s * 0.62, RED)
        c.disc(x + s * 0.55, y, s * 0.62, RED)
        c.poly([(x - s, y + 4), (x + s, y + 4), (x, y + s * 1.5)], RED)


def halftone(c):
    # riso print texture: darker dot grid over everything except
    # the robot face screen and the mouse face, kept clean to read
    step = 18
    r = 5
    for cy in range(step // 2, S, step):
        for cx in range(step // 2, S, step):
            fx, fy = cx / SS, cy / SS
            if 316 < fx < 512 and 324 < fy < 478:
                continue
            if 776 < fx < 910 and 716 < fy < 846:
                continue
            for y in range(cy - r, cy + r + 1):
                if not 0 <= y < S:
                    continue
                for x in range(cx - r, cx + r + 1):
                    if not 0 <= x < S:
                        continue
                    if (x - cx) ** 2 + (y - cy) ** 2 > r * r:
                        continue
                    i = (y * S + x) * 3
                    c.px[i] = int(c.px[i] * 0.72)
                    c.px[i + 1] = int(c.px[i + 1] * 0.72)
                    c.px[i + 2] = int(c.px[i + 2] * 0.72)


def render():
    c = Canvas()
    wallpaper(c)
    floor(c)
    window(c)
    shelf(c)
    chalkboard(c)
    bunting(c)
    side_table(c)
    clock(c)
    robot(c)
    loaf(c, 664, 548)
    # hands gripping under the tray, drawn over its rim
    c.line(520, 706, 612, 696, 42, TEAL)
    c.oellipse(628, 694, 34, 24, MINT, 5)
    for dx in (-18, -6, 6, 18):
        c.line(628 + dx, 682, 628 + dx, 656, 10, MINT)
    mouse(c)
    foreground(c)
    halftone(c)
    # box downsample 2x
    out = bytearray(W * W * 3)
    for y in range(W):
        for x in range(W):
            i = (y * W + x) * 3
            for ch in range(3):
                a = c.px[((2 * y) * S + 2 * x) * 3 + ch]
                b = c.px[((2 * y) * S + 2 * x + 1) * 3 + ch]
                d = c.px[((2 * y + 1) * S + 2 * x) * 3 + ch]
                e = c.px[((2 * y + 1) * S + 2 * x + 1) * 3 + ch]
                out[i + ch] = (a + b + d + e) // 4
    return out


def write_png(path, px):
    raw = bytearray()
    for y in range(W):
        raw.append(0)
        raw += px[y * W * 3:(y + 1) * W * 3]

    def chunk(tag, data):
        return (struct.pack(">I", len(data)) + tag + data
                + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF))

    png = (b"\x89PNG\r\n\x1a\n"
           + chunk(b"IHDR", struct.pack(">IIBBBBB", W, W, 8, 2, 0, 0, 0))
           + chunk(b"IDAT", zlib.compress(bytes(raw), 9))
           + chunk(b"IEND", b""))
    with open(path, "wb") as f:
        f.write(png)


def main():
    px = render()
    target = "/output/entry.png"
    if not os.path.isdir("/output"):
        target = "entry.png"
    write_png(target, px)


if __name__ == "__main__":
    main()
