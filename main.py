#!/usr/bin/env python3
"""World's Worst Guard Dog: The Snack Heist.

A flat-vector cartoon drawn entirely with code: a proud, beaming guard
dog helpfully lifts a masked raccoon onto the kitchen counter so it can
reach the snacks.  Pure standard library -- the PNG is encoded by hand
with zlib + struct, so this runs anywhere Python 3 does.

Usage:  python3 main.py [output_path]     (default /output/entry.png)
"""

import math
import os
import struct
import sys
import zlib

W = H = 1024          # final image size
SS = 2                # supersampling factor for smooth edges
CW, CH = W * SS, H * SS

# ---------------------------------------------------------------- palette
INK = (58, 42, 38)            # warm near-black for outlines
WALL = (250, 232, 196)        # cream kitchen wall
WALL_SHADE = (243, 216, 170)
FLOOR = (214, 156, 96)        # warm wood floor
FLOOR_LINE = (188, 128, 72)
RUG = (94, 168, 160)          # teal rug
RUG_RING = (240, 200, 120)
CABINET = (62, 120, 128)      # teal cabinets
CABINET_DARK = (48, 98, 106)
COUNTERTOP = (246, 214, 160)
DOG = (232, 172, 104)         # golden-tan dog
DOG_DARK = (196, 128, 66)     # ears / patches
DOG_CREAM = (252, 236, 204)   # muzzle / belly / paws
COLLAR = (214, 64, 64)
GOLD = (246, 192, 64)
CAP = (52, 74, 120)           # guard cap navy
CAP_DARK = (38, 56, 94)
RACCOON = (150, 152, 160)     # grey raccoon
RACCOON_DARK = (84, 86, 98)   # mask / stripes
RACCOON_CREAM = (238, 238, 240)
PINK = (244, 150, 164)
COOKIE = (206, 142, 78)
COOKIE_DARK = (120, 72, 36)
CHEESE = (250, 200, 72)
CHEESE_DARK = (232, 168, 44)
GLASS = (196, 226, 232)
WHITE = (255, 252, 246)
HEART = (238, 110, 128)


def _chunk(tag, data):
    return (struct.pack(">I", len(data)) + tag + data
            + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF))


def write_png(path, width, height, rgb_rows):
    """Encode raw RGB rows (bytes per row, no filter byte) as a PNG."""
    raw = b"".join(b"\x00" + row for row in rgb_rows)
    png = (b"\x89PNG\r\n\x1a\n"
           + _chunk(b"IHDR", struct.pack(">IIBBBBB", width, height,
                                         8, 2, 0, 0, 0))
           + _chunk(b"IDAT", zlib.compress(raw, 9))
           + _chunk(b"IEND", b""))
    parent = os.path.dirname(os.path.abspath(path))
    os.makedirs(parent, exist_ok=True)
    with open(path, "wb") as fh:
        fh.write(png)
    return len(png)


class Canvas:
    """Tiny RGB rasteriser working in final-image coordinates."""

    def __init__(self):
        self.buf = bytearray(CW * CH * 3)

    # -- low level -----------------------------------------------------
    def _px(self, x, y, color):
        if 0 <= x < CW and 0 <= y < CH:
            i = (y * CW + x) * 3
            self.buf[i:i + 3] = bytes(color)

    def _span(self, y, x0, x1, color):
        if y < 0 or y >= CH:
            return
        x0 = max(0, x0)
        x1 = min(CW - 1, x1)
        if x1 < x0:
            return
        row = y * CW * 3
        self.buf[row + x0 * 3:row + (x1 + 1) * 3] = bytes(color) * (x1 - x0 + 1)

    # -- shapes (coordinates in 1024-space, scaled internally) ---------
    def rect(self, x, y, w, h, color):
        x0, y0 = int(x * SS), int(y * SS)
        x1, y1 = int((x + w) * SS) - 1, int((y + h) * SS) - 1
        for yy in range(y0, y1 + 1):
            self._span(yy, x0, x1, color)

    def ellipse(self, cx, cy, rx, ry, color):
        cx, cy, rx, ry = cx * SS, cy * SS, rx * SS, ry * SS
        for yy in range(int(cy - ry), int(cy + ry) + 1):
            t = (yy - cy) / ry
            if abs(t) > 1:
                continue
            dx = rx * math.sqrt(1 - t * t)
            self._span(yy, int(cx - dx), int(cx + dx), color)

    def circle(self, cx, cy, r, color):
        self.ellipse(cx, cy, r, r, color)

    def polygon(self, points, color):
        pts = [(x * SS, y * SS) for x, y in points]
        ys = [p[1] for p in pts]
        for yy in range(int(min(ys)), int(max(ys)) + 1):
            nodes = []
            for i in range(len(pts)):
                x0, y0 = pts[i]
                x1, y1 = pts[(i + 1) % len(pts)]
                if (y0 <= yy < y1) or (y1 <= yy < y0):
                    nodes.append(x0 + (yy - y0) * (x1 - x0) / (y1 - y0))
            nodes.sort()
            for i in range(0, len(nodes) - 1, 2):
                self._span(yy, int(nodes[i]), int(nodes[i + 1]), color)

    def capsule(self, x0, y0, x1, y1, width, color):
        """Thick round-ended line segment."""
        r = width / 2.0
        steps = max(2, int(math.hypot(x1 - x0, y1 - y0) * SS / 2))
        for i in range(steps + 1):
            t = i / steps
            self.circle(x0 + (x1 - x0) * t, y0 + (y1 - y0) * t, r, color)

    def polyline(self, points, width, color):
        for i in range(len(points) - 1):
            self.capsule(points[i][0], points[i][1],
                         points[i + 1][0], points[i + 1][1], width, color)

    def arc(self, cx, cy, rx, ry, a0, a1, width, color):
        """Elliptical arc; angles in degrees, 0 = right, clockwise."""
        steps = 48
        pts = []
        for i in range(steps + 1):
            a = math.radians(a0 + (a1 - a0) * i / steps)
            pts.append((cx + rx * math.cos(a), cy + ry * math.sin(a)))
        self.polyline(pts, width, color)

    def rounded_rect(self, x, y, w, h, r, color):
        self.rect(x + r, y, w - 2 * r, h, color)
        self.rect(x, y + r, w, h - 2 * r, color)
        for cx, cy in ((x + r, y + r), (x + w - r, y + r),
                       (x + r, y + h - r), (x + w - r, y + h - r)):
            self.circle(cx, cy, r, color)

    # -- outlined helpers ----------------------------------------------
    def o_ellipse(self, cx, cy, rx, ry, fill, line=7):
        self.ellipse(cx, cy, rx + line / 2, ry + line / 2, INK)
        self.ellipse(cx, cy, rx - line / 2, ry - line / 2, fill)

    def o_circle(self, cx, cy, r, fill, line=7):
        self.o_ellipse(cx, cy, r, r, fill, line)

    def o_polygon(self, points, fill, line=7):
        self.polygon(points, fill)
        self.polyline(points + [points[0]], line, INK)

    def o_capsule(self, x0, y0, x1, y1, width, fill, line=7):
        self.capsule(x0, y0, x1, y1, width + line, INK)
        self.capsule(x0, y0, x1, y1, width - line, fill)

    def star(self, cx, cy, r_out, r_in, color, rot=-90):
        pts = []
        for i in range(10):
            r = r_out if i % 2 == 0 else r_in
            a = math.radians(rot + i * 36)
            pts.append((cx + r * math.cos(a), cy + r * math.sin(a)))
        self.o_polygon(pts, color, 5)

    def heart(self, cx, cy, s, color):
        self.circle(cx - s * 0.52, cy - s * 0.28, s * 0.55, color)
        self.circle(cx + s * 0.52, cy - s * 0.28, s * 0.55, color)
        self.polygon([(cx - s * 1.02, cy - s * 0.05),
                      (cx + s * 1.02, cy - s * 0.05),
                      (cx, cy + s * 1.15)], color)

    def sparkle(self, cx, cy, s, color):
        self.polygon([(cx, cy - s), (cx + s * 0.28, cy - s * 0.28),
                      (cx + s, cy), (cx + s * 0.28, cy + s * 0.28),
                      (cx, cy + s), (cx - s * 0.28, cy + s * 0.28),
                      (cx - s, cy), (cx - s * 0.28, cy - s * 0.28)], color)

    # -- output ----------------------------------------------------------
    def downsample_rows(self):
        rows = []
        src = self.buf
        for y in range(H):
            row = bytearray(W * 3)
            for x in range(W):
                acc0 = acc1 = acc2 = 0
                for dy in range(SS):
                    base = ((y * SS + dy) * CW + x * SS) * 3
                    for dx in range(SS):
                        i = base + dx * 3
                        acc0 += src[i]
                        acc1 += src[i + 1]
                        acc2 += src[i + 2]
                n = SS * SS
                j = x * 3
                row[j], row[j + 1], row[j + 2] = acc0 // n, acc1 // n, acc2 // n
            rows.append(bytes(row))
        return rows


# ------------------------------------------------------------------- snacks
def cookie(c, cx, cy, r):
    c.o_circle(cx, cy, r, COOKIE, 6)
    for dx, dy, s in ((-0.38, -0.30, 0.16), (0.30, -0.42, 0.13),
                      (0.05, 0.08, 0.18), (-0.42, 0.36, 0.12),
                      (0.44, 0.34, 0.15), (-0.05, -0.62, 0.10)):
        c.circle(cx + dx * r, cy + dy * r, max(3.0, s * r), COOKIE_DARK)


def donut(c, cx, cy, r):
    c.o_circle(cx, cy, r, (226, 168, 104), 6)
    # wobbly pink frosting
    pts = []
    for i in range(40):
        a = 2 * math.pi * i / 40
        rr = r * (0.82 + 0.10 * math.sin(5 * a + 1.2))
        pts.append((cx + rr * math.cos(a), cy + rr * math.sin(a)))
    c.polygon(pts, PINK)
    for dx, dy, ang, col in ((-0.45, -0.35, 30, WHITE), (0.1, -0.55, -20, GOLD),
                             (0.5, -0.15, 55, RUG), (-0.2, 0.25, 10, CAP),
                             (0.35, 0.45, -40, WHITE), (-0.55, 0.35, 70, GOLD)):
        x, y = cx + dx * r, cy + dy * r
        a = math.radians(ang)
        c.capsule(x - 7 * math.cos(a), y - 7 * math.sin(a),
                  x + 7 * math.cos(a), y + 7 * math.sin(a), 5, col)
    c.o_circle(cx, cy, r * 0.34, (226, 168, 104), 6)


def cheese(c, cx, cy, s, flip=1):
    pts = [(cx - flip * s, cy + s * 0.55), (cx + flip * s, cy + s * 0.55),
           (cx + flip * s, cy - s * 0.55)]
    c.o_polygon(pts, CHEESE, 6)
    for dx, dy, r in ((0.45, 0.18, 0.20), (0.72, -0.22, 0.13),
                      (0.05, 0.34, 0.11)):
        c.circle(cx + flip * dx * s, cy + dy * s, r * s, CHEESE_DARK)


def tipped_jar(c, cx, cy):
    """Cookie jar knocked on its side, mouth facing left, spilling."""
    # body: a fat rounded shape lying horizontally
    c.o_ellipse(cx, cy, 74, 54, GLASS, 7)
    c.ellipse(cx + 14, cy + 6, 52, 38, (222, 240, 244))
    # cookies visible inside
    cookie(c, cx + 30, cy + 14, 25)
    cookie(c, cx - 8, cy - 16, 21)
    # rim at the mouth (left end)
    c.o_ellipse(cx - 70, cy, 16, 47, (168, 208, 218), 7)
    c.ellipse(cx - 70, cy, 8, 36, (120, 168, 184))
    # lid popped off, leaning nearby on the counter
    c.o_ellipse(cx - 6, cy + 58, 38, 13, COLLAR, 6)
    c.o_circle(cx - 6, cy + 46, 11, COLLAR, 5)
    # a cookie tumbling out of the mouth
    cookie(c, cx - 108, cy + 26, 22)


# ------------------------------------------------------------------- scene
def draw_background(c):
    c.rect(0, 0, W, H, WALL)
    # soft wall panels / tiles behind the counter
    for x in range(560, 1024, 92):
        c.rect(x, 60, 4, 470, WALL_SHADE)
    for y in range(60, 540, 92):
        c.rect(560, y, 464, 4, WALL_SHADE)
    # hanging pendant lamp, top right
    c.capsule(872, 0, 872, 92, 7, INK)
    c.o_polygon([(812, 168), (932, 168), (898, 92), (846, 92)], GOLD, 7)
    c.circle(872, 176, 17, (255, 240, 180))
    # little round window, top left
    c.o_circle(128, 132, 74, (188, 222, 238), 9)
    c.capsule(54, 132, 202, 132, 8, WHITE)
    c.capsule(128, 58, 128, 206, 8, WHITE)
    c.circle(96, 100, 16, WHITE)
    c.circle(118, 92, 20, WHITE)
    # floor + rug
    c.rect(0, 856, W, H - 856, FLOOR)
    for x in range(-80, 1100, 150):
        c.capsule(x, 856, x - 60, 1024, 5, FLOOR_LINE)
    c.rect(0, 850, W, 8, FLOOR_LINE)
    c.ellipse(430, 946, 360, 62, RUG)
    c.ellipse(430, 946, 322, 48, RUG_RING)
    c.ellipse(430, 946, 288, 38, RUG)


def draw_counter(c):
    """Kitchen counter on the right; its top is at y = 566."""
    # cabinet body
    c.rect(596, 566, 428, 330, CABINET)
    c.rect(596, 566, 428, 330, CABINET)
    for x in (612, 756, 900):
        c.rounded_rect(x, 612, 112, 150, 14, CABINET_DARK)
        c.rounded_rect(x + 9, 621, 94, 132, 10, CABINET)
        c.capsule(x + 34, 640, x + 78, 640, 9, GOLD)
    c.rect(596, 800, 428, 96, CABINET_DARK)
    for x in (612, 756, 900):
        c.rounded_rect(x, 816, 112, 62, 12, CABINET)
    # countertop slab with a front lip
    c.rounded_rect(576, 536, 448, 44, 16, COUNTERTOP)
    c.polyline([(592, 536), (1008, 536)], 7, INK)
    c.polyline([(576, 564), (576, 580), (1024, 580)], 7, INK)
    c.capsule(596, 566, 596, 896, 7, INK)
    # (counter kept clear so the raccoon and jar read at a glance)



def draw_dog(c):
    """Big friendly guard dog, beaming with pride, arms raised as a lift.

    His paws end under the raccoon at about (700, 520), just above the
    countertop -- he is hoisting his little friend up to snack height.
    """
    # wagging tail (behind body, sweeping out to the left) + motion arcs
    c.o_capsule(238, 720, 118, 612, 54, DOG, 7)
    c.o_circle(112, 606, 34, DOG_CREAM, 7)
    c.arc(150, 660, 96, 96, 150, 215, 9, DOG_DARK)
    c.arc(150, 660, 132, 132, 155, 208, 9, DOG_DARK)
    # far arm first (behind raccoon), reaching up-right
    c.o_capsule(470, 560, 648, 470, 62, DOG, 7)
    # legs and big feet
    c.o_capsule(322, 800, 306, 902, 84, DOG, 7)
    c.o_capsule(472, 800, 492, 902, 84, DOG, 7)
    c.o_ellipse(292, 922, 76, 34, DOG_CREAM, 7)
    c.o_ellipse(512, 922, 76, 34, DOG_CREAM, 7)
    for fx in (262, 296, 482, 516):
        c.capsule(fx, 902, fx, 928, 6, DOG_DARK)
    # chunky body + cream belly
    c.o_ellipse(398, 668, 188, 216, DOG, 8)
    c.ellipse(412, 712, 118, 152, DOG_CREAM)
    # guard badge star on the chest
    c.star(316, 612, 34, 15, GOLD)
    # near arm, raised high, paw flat like an elevator platform
    c.o_capsule(500, 610, 676, 516, 68, DOG, 7)
    # floppy ears behind the head
    c.o_ellipse(206, 330, 62, 138, DOG_DARK, 8)
    c.o_ellipse(560, 322, 58, 126, DOG_DARK, 8)
    # head
    c.o_circle(384, 330, 182, DOG, 8)
    # cream muzzle
    c.o_ellipse(404, 412, 112, 78, DOG_CREAM, 7)
    # proud closed eyes: happy upward arcs
    c.arc(300, 330, 44, 40, 180, 360, 13, INK)
    c.arc(468, 330, 44, 40, 180, 360, 13, INK)
    # raised proud brows
    c.arc(300, 282, 46, 30, 200, 340, 9, DOG_DARK)
    c.arc(468, 282, 46, 30, 200, 340, 9, DOG_DARK)
    # big nose + beaming open grin with tongue
    c.o_ellipse(404, 372, 42, 30, INK, 5)
    c.ellipse(390, 362, 14, 9, (120, 104, 100))
    c.arc(404, 404, 66, 52, 15, 165, 11, INK)
    c.o_ellipse(404, 468, 34, 26, PINK, 6)          # tongue lolling out
    c.capsule(404, 448, 404, 486, 6, (214, 110, 128))
    # rosy cheeks
    c.ellipse(248, 408, 34, 22, (246, 168, 140))
    c.ellipse(528, 408, 34, 22, (246, 168, 140))
    # guard cap, tilted jauntily
    c.o_polygon([(252, 212), (268, 128), (356, 88), (478, 104),
                 (532, 168), (520, 214)], CAP, 8)
    c.o_ellipse(398, 216, 150, 30, CAP_DARK, 7)     # brim band
    c.o_ellipse(520, 226, 74, 20, CAP_DARK, 7)       # peak sticking right
    c.star(398, 152, 30, 13, GOLD)                   # cap badge
    # red collar with a round gold tag (no lettering, just shine)
    c.arc(398, 470, 138, 92, 18, 162, 30, COLLAR)
    c.o_circle(398, 556, 26, GOLD, 6)
    c.circle(390, 548, 8, (255, 230, 150))
    # paws cupped under the raccoon (drawn last, in front)
    c.o_ellipse(664, 478, 46, 30, DOG_CREAM, 7)
    c.o_ellipse(700, 528, 52, 30, DOG_CREAM, 7)
    for fx in (676, 700, 724):
        c.capsule(fx, 510, fx, 534, 6, DOG_DARK)



def draw_raccoon(c):
    """Masked raccoon perched at counter height, cheeks stuffed, hugging
    an armful of snacks.  Seat of the body rests near y = 536."""
    # big striped tail curling up on the right
    c.o_capsule(838, 500, 922, 424, 64, RACCOON, 7)
    c.o_capsule(922, 424, 930, 330, 60, RACCOON, 7)
    for x, y, ang in ((882, 460, -50), (918, 392, -12), (929, 330, 8)):
        a = math.radians(ang)
        c.capsule(x - 24 * math.cos(a), y - 24 * math.sin(a),
                  x + 24 * math.cos(a), y + 24 * math.sin(a),
                  17, RACCOON_DARK)
    c.o_circle(932, 308, 29, RACCOON, 7)
    c.capsule(912, 298, 952, 308, 14, RACCOON_DARK)
    # feet dangling over the counter edge
    c.o_ellipse(700, 540, 40, 24, RACCOON_DARK, 6)
    c.o_ellipse(812, 540, 40, 24, RACCOON_DARK, 6)
    # round body + pale belly
    c.o_ellipse(756, 442, 104, 108, RACCOON, 8)
    c.ellipse(756, 472, 66, 72, RACCOON_CREAM)
    # ears with pale inners
    c.o_polygon([(676, 262), (664, 184), (736, 222)], RACCOON, 7)
    c.o_polygon([(836, 262), (848, 184), (776, 222)], RACCOON, 7)
    c.polygon([(688, 240), (682, 204), (718, 226)], PINK)
    c.polygon([(824, 240), (830, 204), (794, 226)], PINK)
    # head
    c.o_circle(756, 308, 102, RACCOON, 8)
    # bulging stuffed cheeks
    c.o_circle(682, 356, 46, RACCOON_CREAM, 6)
    c.o_circle(830, 356, 46, RACCOON_CREAM, 6)
    c.ellipse(668, 366, 20, 13, (246, 178, 168))
    c.ellipse(844, 366, 20, 13, (246, 178, 168))
    # the bandit mask across the eyes
    c.o_ellipse(756, 296, 100, 42, RACCOON_DARK, 6)
    c.polygon([(656, 296), (620, 272), (628, 322)], RACCOON_DARK)
    c.polygon([(856, 296), (892, 272), (884, 322)], RACCOON_DARK)
    # gleeful eyes inside the mask, glancing at the loot
    c.o_circle(716, 296, 19, WHITE, 5)
    c.o_circle(796, 296, 19, WHITE, 5)
    c.circle(722, 300, 9, INK)
    c.circle(802, 300, 9, INK)
    c.circle(725, 296, 3.5, WHITE)
    c.circle(805, 296, 3.5, WHITE)
    # muzzle, nose, chewing mouth with crumbs
    c.o_ellipse(756, 368, 44, 34, RACCOON_CREAM, 6)
    c.o_ellipse(756, 350, 17, 12, INK, 4)
    c.arc(756, 366, 22, 16, 20, 160, 8, INK)
    for x, y in ((724, 392), (756, 402), (788, 390)):
        c.circle(x, y, 5, COOKIE)
    # the armful of loot, hugged to the belly
    cheese(c, 740, 424, 44)
    cookie(c, 692, 482, 42)
    donut(c, 792, 484, 44)
    # arms wrapped around the pile, paws gripping
    c.o_capsule(664, 428, 700, 502, 36, RACCOON, 7)
    c.o_capsule(848, 428, 812, 504, 36, RACCOON, 7)
    c.o_circle(702, 508, 23, RACCOON_DARK, 6)
    c.o_circle(810, 510, 23, RACCOON_DARK, 6)


def draw_scene(c):
    draw_background(c)
    draw_counter(c)
    draw_dog(c)                 # arms reach up behind the raccoon
    draw_raccoon(c)
    tipped_jar(c, 932, 474)     # knocked-over jar on the counter
    # the dog's near paw, cupped under the raccoon like a lift platform
    c.o_ellipse(672, 538, 52, 27, DOG_CREAM, 7)
    for fx in (650, 676, 700):
        c.capsule(fx, 522, fx, 544, 6, DOG_DARK)
    # snacks scattered on the counter and floor
    cookie(c, 858, 530, 20)
    cookie(c, 648, 936, 30)
    cheese(c, 742, 952, 38)
    donut(c, 168, 952, 32)
    cookie(c, 884, 946, 26)
    # affection + sparkle accents (no words anywhere)
    c.heart(150, 330, 26, HEART)
    c.heart(96, 420, 18, HEART)
    c.heart(588, 150, 20, HEART)
    c.sparkle(628, 268, 26, GOLD)
    c.sparkle(918, 196, 22, GOLD)
    c.sparkle(560, 330, 18, GOLD)
    c.sparkle(982, 330, 16, GOLD)


def main(argv):
    out = argv[1] if len(argv) > 1 else "/output/entry.png"
    canvas = Canvas()
    draw_scene(canvas)
    size = write_png(out, W, H, canvas.downsample_rows())
    print(f"wrote {out} ({W}x{H}, {size} bytes)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
