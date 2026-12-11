#!/usr/bin/env python3
"""One Image: The Fridge at 3 A.M.

Pure-stdlib rasterizer: draws the leftovers' secret 3 a.m. meeting
(cake pretending it was never touched, milk standing guard) and
writes a 1024x1024 PNG to /output/entry.png.
"""
import math
import os
import struct
import zlib

W = H = 1024
px = bytearray(W * H * 3)

INK = (24, 32, 54)
NIGHT = (13, 22, 48)
WALL = (214, 232, 240)
WALL2 = (188, 216, 230)
SHELF = (150, 188, 208)
CREAM = (255, 246, 224)
PINK = (244, 114, 152)
RED = (214, 48, 70)
YELLOW = (250, 196, 64)
ORANGE = (244, 128, 48)
GREEN = (74, 178, 96)
DGREEN = (34, 120, 66)
BLUE = (66, 140, 220)
WHITE = (255, 255, 255)
BROWN = (140, 84, 44)
PURPLE = (138, 96, 200)
TEAL = (48, 190, 190)


def setp(x, y, c):
    if 0 <= x < W and 0 <= y < H:
        i = (y * W + x) * 3
        px[i:i + 3] = bytes(c)


def rect(x0, y0, x1, y1, c):
    x0, x1 = max(0, int(x0)), min(W, int(x1))
    y0, y1 = max(0, int(y0)), min(H, int(y1))
    row = bytes(c) * max(0, x1 - x0)
    for y in range(y0, y1):
        i = (y * W + x0) * 3
        px[i:i + len(row)] = row


def rrect(x0, y0, x1, y1, r, c):
    rect(x0 + r, y0, x1 - r, y1, c)
    rect(x0, y0 + r, x1, y1 - r, c)
    for cx, cy in ((x0 + r, y0 + r), (x1 - r, y0 + r),
                   (x0 + r, y1 - r), (x1 - r, y1 - r)):
        circle(cx, cy, r, c)


def circle(cx, cy, r, c):
    for y in range(int(cy - r), int(cy + r) + 1):
        dx = math.sqrt(max(0.0, r * r - (y - cy) ** 2))
        rect(cx - dx, y, cx + dx, y + 1, c)


def ellipse(cx, cy, rx, ry, c):
    for y in range(int(cy - ry), int(cy + ry) + 1):
        t = 1.0 - ((y - cy) / ry) ** 2
        if t < 0:
            continue
        dx = rx * math.sqrt(t)
        rect(cx - dx, y, cx + dx, y + 1, c)


def ring(cx, cy, r, wdt, c):
    for y in range(int(cy - r), int(cy + r) + 1):
        for x in range(int(cx - r), int(cx + r) + 1):
            d = math.hypot(x - cx, y - cy)
            if r - wdt <= d <= r:
                setp(x, y, c)


def line(x0, y0, x1, y1, wdt, c):
    n = int(max(abs(x1 - x0), abs(y1 - y0))) + 1
    for i in range(n + 1):
        t = i / n
        circle(x0 + (x1 - x0) * t, y0 + (y1 - y0) * t, wdt / 2, c)


def poly(pts, c):
    ys = [p[1] for p in pts]
    for y in range(int(min(ys)), int(max(ys)) + 1):
        xs = []
        for (ax, ay), (bx, by) in zip(pts, pts[1:] + pts[:1]):
            if (ay <= y < by) or (by <= y < ay):
                xs.append(ax + (y - ay) * (bx - ax) / (by - ay))
        xs.sort()
        for i in range(0, len(xs) - 1, 2):
            rect(xs[i], y, xs[i + 1], y + 1, c)


def outline_poly(pts, wdt, c):
    for a, b in zip(pts, pts[1:] + pts[:1]):
        line(a[0], a[1], b[0], b[1], wdt, c)


def eyes(cx, cy, gap, r, look=0, sleepy=False):
    for s in (-1, 1):
        ex = cx + s * gap
        if sleepy:
            line(ex - r, cy, ex + r, cy + 3, 6, INK)
        else:
            circle(ex, cy, r, WHITE)
            circle(ex + look, cy, r * 0.48, INK)
            circle(ex + look + 3, cy - 4, r * 0.18, WHITE)


def arc(cx, cy, r, wdt, c, a0=180, a1=360):
    for a in range(a0, a1 + 1, 2):
        t = math.radians(a)
        circle(cx + r * math.cos(t), cy + r * math.sin(t), wdt / 2, c)


def smile(cx, cy, r, c=INK):
    for a in range(15, 166, 3):
        t = math.radians(a)
        circle(cx + r * math.cos(t), cy + r * 0.62 * math.sin(t), 4, c)


FONT = {
    "A": "01110 10001 10001 11111 10001 10001 10001",
    "C": "01110 10001 10000 10000 10000 10001 01110",
    "E": "11111 10000 10000 11110 10000 10000 11111",
    "H": "10001 10001 10001 11111 10001 10001 10001",
    "I": "01110 00100 00100 00100 00100 00100 01110",
    "M": "10001 11011 10101 10101 10001 10001 10001",
    "N": "10001 11001 10101 10011 10001 10001 10001",
    "O": "01110 10001 10001 10001 10001 10001 01110",
    "S": "01111 10000 10000 01110 00001 00001 11110",
    "U": "10001 10001 10001 10001 10001 10001 01110",
    "Z": "11111 00001 00010 00100 01000 10000 11111",
    "0": "01110 10001 10011 10101 11001 10001 01110",
    "3": "11110 00001 00001 01110 00001 00001 11110",
    ":": "00000 00100 00100 00000 00100 00100 00000",
    "!": "00100 00100 00100 00100 00100 00000 00100",
    " ": "00000 00000 00000 00000 00000 00000 00000",
}


def text(s, x, y, scale, c):
    for ch in s:
        glyph = FONT.get(ch, FONT[" "]).split()
        for gy, row in enumerate(glyph):
            for gx, bit in enumerate(row):
                if bit == "1":
                    rect(x + gx * scale, y + gy * scale,
                         x + (gx + 1) * scale, y + (gy + 1) * scale, c)
        x += 6 * scale
    return x


def draw():
    rect(0, 0, W, H, NIGHT)
    # stars / cold sparkle outside the fridge door frame
    for i in range(90):
        x = (i * 173 + 41) % W
        y = (i * 271 + 17) % H
        if x < 70 or x > 954 or y < 46 or y > 978:
            circle(x, y, 3, (170, 205, 255))
    # fridge cabinet
    rrect(72, 44, 952, 984, 42, (120, 168, 196))
    rrect(96, 68, 928, 960, 34, WALL)
    rect(96, 68, 928, 150, WALL2)
    # fridge light + cone
    rrect(452, 84, 572, 122, 16, YELLOW)
    poly([(470, 122), (554, 122), (760, 560), (264, 560)], (255, 240, 180))
    # clock: 3:00
    circle(176, 176, 66, WHITE)
    ring(176, 176, 66, 9, INK)
    line(176, 176, 176, 128, 10, INK)
    line(176, 176, 214, 176, 10, INK)
    circle(176, 176, 9, RED)
    text("3:00", 132, 258, 7, INK)
    # sticky note
    poly([(792, 96), (902, 112), (890, 216), (782, 200)], YELLOW)
    outline_poly([(792, 96), (902, 112), (890, 216), (782, 200)], 5, INK)
    text("NO", 812, 124, 6, INK)
    text("HUMANS", 792, 172, 5, INK)

    # ---- shelf 1 ----
    rect(110, 428, 914, 452, SHELF)
    rect(110, 428, 914, 438, WHITE)
    # cake with a slice missing, pretending nothing happened
    ellipse(330, 420, 168, 34, (170, 200, 220))
    rect(196, 300, 464, 420, CREAM)
    rect(196, 300, 464, 344, PINK)
    for x in range(216, 460, 44):
        circle(x, 348, 20, PINK)
    # missing wedge (wall-coloured) + bite crumbs
    poly([(464, 300), (464, 420), (372, 420)], WALL)
    outline_poly([(464, 300), (372, 420), (464, 420)], 6, BROWN)
    for x, y in ((486, 414), (512, 424), (470, 430)):
        circle(x, y, 7, BROWN)
    eyes(292, 378, 42, 21, look=10)
    ellipse(238, 402, 18, 10, (250, 178, 196))  # guilty blush
    ellipse(356, 402, 18, 10, (250, 178, 196))
    line(300, 408, 344, 402, 7, INK)  # guilty flat mouth
    circle(262, 282, 26, RED)          # cherry hat
    line(262, 258, 292, 232, 7, DGREEN)
    # fork hiding behind the cake
    line(508, 330, 548, 424, 10, (150, 160, 175))
    for dx in (-14, 0, 14):
        line(508 + dx, 330, 500 + dx, 292, 7, (150, 160, 175))
    # milk carton standing guard, sunglasses + flashlight
    poly([(612, 238), (676, 196), (740, 238), (740, 428), (612, 428)], WHITE)
    outline_poly([(612, 238), (676, 196), (740, 238), (740, 428),
                  (612, 428)], 7, INK)
    rect(612, 300, 740, 348, BLUE)
    text("MILK", 630, 310, 5, WHITE)
    rrect(626, 252, 668, 282, 10, INK)
    rrect(686, 252, 728, 282, 10, INK)
    line(668, 264, 686, 264, 7, INK)
    line(652, 392, 700, 392, 8, INK)
    line(740, 360, 792, 392, 14, INK)          # arm
    poly([(792, 378), (792, 408), (910, 452), (910, 340)],
         (255, 236, 150))                       # flashlight beam
    rrect(778, 376, 806, 412, 6, RED)
    # eggs in party hats
    for i, (ex, hat) in enumerate(((812, PURPLE), (868, TEAL))):
        ellipse(ex, 384, 34, 46, CREAM)
        poly([(ex - 26, 352), (ex + 26, 352), (ex, 292)], hat)
        circle(ex, 290, 10, YELLOW)
        eyes(ex, 384, 14, 9, look=-3)
        smile(ex, 398, 12)

    # ---- shelf 2: the leftovers' meeting ----
    rect(110, 724, 914, 748, SHELF)
    rect(110, 724, 914, 734, WHITE)
    # pickle jar = meeting table
    rrect(428, 540, 596, 724, 22, (196, 232, 196))
    rect(428, 540, 596, 578, DGREEN)
    for x, y in ((470, 640), (520, 612), (556, 664), (492, 688)):
        ellipse(x, y, 20, 44, GREEN)
        circle(x - 6, y - 14, 5, DGREEN)
        circle(x + 7, y + 10, 5, DGREEN)
    eyes(512, 606, 30, 15, look=0)
    # speech bubble
    rrect(596, 452, 772, 530, 24, WHITE)
    poly([(620, 526), (588, 566), (656, 530)], WHITE)
    text("SHHH!", 624, 476, 7, INK)
    # leftover containers around the jar
    for cx, lid, body, look in ((250, RED, (255, 224, 196), 8),
                                (348, TEAL, (220, 244, 240), 8),
                                (676, PURPLE, (238, 226, 252), -8),
                                (800, ORANGE, (255, 236, 204), -8)):
        rrect(cx - 62, 596, cx + 62, 724, 16, body)
        rrect(cx - 68, 566, cx + 68, 604, 14, lid)
        eyes(cx, 648, 26, 16, look=look)
        smile(cx, 672, 20)
        line(cx - 58, 686, cx - 92, 640, 12, INK)   # raised arms
        line(cx + 58, 686, cx + 92, 640, 12, INK)
    # cheese DJ at the left end
    poly([(140, 724), (140, 640), (226, 724)], YELLOW)
    outline_poly([(140, 724), (140, 640), (226, 724)], 6, ORANGE)
    for x, y, r in ((168, 696, 13), (196, 712, 9), (158, 668, 8)):
        circle(x, y, r, ORANGE)
    arc(176, 688, 42, 10, INK)               # headphone band over the top
    rect(128, 660, 150, 700, INK)
    rect(202, 660, 224, 700, INK)

    # ---- bottom shelf: carrot dancer + sleeping watermelon ----
    rect(110, 936, 914, 960, SHELF)
    # carrot mid-dance
    poly([(238, 760), (322, 760), (282, 936)], ORANGE)
    outline_poly([(238, 760), (322, 760), (282, 936)], 6, (196, 92, 28))
    for dx, dy in ((-38, -58), (0, -74), (38, -58)):
        line(280, 762, 280 + dx, 762 + dy, 13, GREEN)
    eyes(280, 812, 24, 15, look=6)
    smile(280, 830, 22)
    line(246, 846, 188, 796, 12, INK)
    line(316, 846, 376, 800, 12, INK)
    # watermelon slice asleep
    for r, c in ((150, DGREEN), (132, CREAM), (116, (240, 90, 110))):
        for y in range(786, 936):
            t = 1.0 - ((y - 786) / r) ** 2
            if t >= 0:
                dx = r * math.sqrt(t)
                rect(640 - dx, y, 640 + dx, y + 1, c)
    for x, y in ((580, 846), (640, 872), (700, 846), (610, 902), (672, 902)):
        ellipse(x, y, 7, 11, INK)
    eyes(640, 826, 34, 16, sleepy=True)
    text("Z", 792, 776, 8, BLUE)
    text("Z", 838, 736, 6, BLUE)
    # soda can lookout on the right
    rrect(852, 792, 912, 936, 14, RED)
    rect(852, 792, 912, 822, (200, 208, 220))
    eyes(882, 858, 16, 11, look=-4)
    line(866, 892, 898, 892, 7, WHITE)
    # cold mist
    for cx, cy, r in ((180, 500, 46), (860, 520, 52), (470, 790, 40)):
        ellipse(cx, cy, r, r * 0.36, (226, 242, 250))


def write_png(path):
    raw = bytearray()
    stride = W * 3
    for y in range(H):
        raw.append(0)
        raw += px[y * stride:(y + 1) * stride]

    def chunk(tag, data):
        return (struct.pack(">I", len(data)) + tag + data
                + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF))

    png = (b"\x89PNG\r\n\x1a\n"
           + chunk(b"IHDR", struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0))
           + chunk(b"IDAT", zlib.compress(bytes(raw), 9))
           + chunk(b"IEND", b""))
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "wb") as f:
        f.write(png)


if __name__ == "__main__":
    draw()
    write_png("/output/entry.png")
