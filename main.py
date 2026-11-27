#!/usr/bin/env python3
"""THE WORLD TODAY -- front page of Friday 27 November 2026.

Draws a 1024x1024 newspaper front page summing up the day's world news,
pure Python 3.13 standard library (zlib + struct for the PNG encoder, and a
hand-built 5x7 bitmap font). Writes exactly one deterministic file:
    <MAKEFUN_OUTPUT_DIR or /output>/entry.png
Run twice, the bytes are identical.
"""

import os
import struct
import zlib
from binascii import crc32

W, H = 1024, 1024

# ---------------------------------------------------------------- palette
PAPER = (246, 241, 227)
PANEL = (253, 251, 243)
INK = (20, 20, 20)
RED = (163, 22, 33)
BLUE = (31, 58, 95)
GREY = (90, 90, 88)
LIGHT = (120, 118, 110)

# ---------------------------------------------------------------- canvas
img = bytearray(W * H * 3)


def px(x, y, c):
    if 0 <= x < W and 0 <= y < H:
        i = (y * W + x) * 3
        img[i] = c[0]
        img[i + 1] = c[1]
        img[i + 2] = c[2]


def rect(x, y, w, h, c):
    x0 = max(0, x)
    y0 = max(0, y)
    x1 = min(W, x + w)
    y1 = min(H, y + h)
    for yy in range(y0, y1):
        base = yy * W * 3
        for xx in range(x0, x1):
            i = base + xx * 3
            img[i] = c[0]
            img[i + 1] = c[1]
            img[i + 2] = c[2]


def line(x0, y0, x1, y1, c):
    dx = abs(x1 - x0)
    dy = -abs(y1 - y0)
    sx = 1 if x0 < x1 else -1
    sy = 1 if y0 < y1 else -1
    err = dx + dy
    while True:
        px(x0, y0, c)
        if x0 == x1 and y0 == y1:
            break
        e2 = 2 * err
        if e2 >= dy:
            err += dy
            x0 += sx
        if e2 <= dx:
            err += dx
            y0 += sy


def disc(cx, cy, r, c):
    for yy in range(cy - r, cy + r + 1):
        dx = int((r * r - (yy - cy) ** 2) ** 0.5) if abs(yy - cy) <= r else 0
        for xx in range(cx - dx, cx + dx + 1):
            px(xx, yy, c)


def ring(cx, cy, r, c, t=2):
    for a in range(0, 360, 2):
        import math
        for k in range(t):
            px(cx + int((r - k) * math.cos(math.radians(a))),
               cy + int((r - k) * math.sin(math.radians(a))), c)


def poly(points, c):
    # scanline fill for a simple polygon
    ys = [p[1] for p in points]
    for y in range(min(ys), max(ys) + 1):
        xs = []
        n = len(points)
        for i in range(n):
            x0, y0 = points[i]
            x1, y1 = points[(i + 1) % n]
            if (y0 <= y < y1) or (y1 <= y < y0):
                xs.append(x0 + (y - y0) * (x1 - x0) / (y1 - y0))
        xs.sort()
        for j in range(0, len(xs) - 1, 2):
            for x in range(int(xs[j]), int(xs[j + 1]) + 1):
                px(x, y, c)


def lerp(a, b, t):
    return tuple(int(a[k] + (b[k] - a[k]) * t) for k in range(3))


def vgrad(x, y, w, h, top, bottom):
    for yy in range(h):
        rect(x, y + yy, w, 1, lerp(top, bottom, yy / max(1, h - 1)))


# ---------------------------------------------------------------- 5x7 font
# Each glyph: 7 rows of 5 cells, '#' = ink.
FONT = {
    'A': ("01110", "10001", "10001", "11111", "10001", "10001", "10001"),
    'B': ("11110", "10001", "10001", "11110", "10001", "10001", "11110"),
    'C': ("01110", "10001", "10000", "10000", "10000", "10001", "01110"),
    'D': ("11110", "10001", "10001", "10001", "10001", "10001", "11110"),
    'E': ("11111", "10000", "10000", "11110", "10000", "10000", "11111"),
    'F': ("11111", "10000", "10000", "11110", "10000", "10000", "10000"),
    'G': ("01110", "10001", "10000", "10111", "10001", "10001", "01111"),
    'H': ("10001", "10001", "10001", "11111", "10001", "10001", "10001"),
    'I': ("01110", "00100", "00100", "00100", "00100", "00100", "01110"),
    'J': ("00111", "00010", "00010", "00010", "00010", "10010", "01100"),
    'K': ("10001", "10010", "10100", "11000", "10100", "10010", "10001"),
    'L': ("10000", "10000", "10000", "10000", "10000", "10000", "11111"),
    'M': ("10001", "11011", "10101", "10101", "10001", "10001", "10001"),
    'N': ("10001", "11001", "10101", "10011", "10001", "10001", "10001"),
    'O': ("01110", "10001", "10001", "10001", "10001", "10001", "01110"),
    'P': ("11110", "10001", "10001", "11110", "10000", "10000", "10000"),
    'Q': ("01110", "10001", "10001", "10001", "10101", "10010", "01101"),
    'R': ("11110", "10001", "10001", "11110", "10100", "10010", "10001"),
    'S': ("01111", "10000", "10000", "01110", "00001", "00001", "11110"),
    'T': ("11111", "00100", "00100", "00100", "00100", "00100", "00100"),
    'U': ("10001", "10001", "10001", "10001", "10001", "10001", "01110"),
    'V': ("10001", "10001", "10001", "10001", "10001", "01010", "00100"),
    'W': ("10001", "10001", "10001", "10101", "10101", "11011", "10001"),
    'X': ("10001", "10001", "01010", "00100", "01010", "10001", "10001"),
    'Y': ("10001", "10001", "01010", "00100", "00100", "00100", "00100"),
    'Z': ("11111", "00001", "00010", "00100", "01000", "10000", "11111"),
    'a': ("00000", "00000", "01110", "00001", "01111", "10001", "01111"),
    'b': ("10000", "10000", "11110", "10001", "10001", "10001", "11110"),
    'c': ("00000", "00000", "01110", "10001", "10000", "10001", "01110"),
    'd': ("00001", "00001", "01111", "10001", "10001", "10001", "01111"),
    'e': ("00000", "00000", "01110", "10001", "11111", "10000", "01110"),
    'f': ("00110", "01001", "01000", "11110", "01000", "01000", "01000"),
    'g': ("00000", "01111", "10001", "10001", "01111", "00001", "01110"),
    'h': ("10000", "10000", "11110", "10001", "10001", "10001", "10001"),
    'i': ("00100", "00000", "01100", "00100", "00100", "00100", "01110"),
    'j': ("00010", "00000", "00110", "00010", "00010", "10010", "01100"),
    'k': ("10000", "10000", "10010", "10100", "11000", "10100", "10010"),
    'l': ("01100", "00100", "00100", "00100", "00100", "00100", "01110"),
    'm': ("00000", "00000", "11010", "10101", "10101", "10101", "10101"),
    'n': ("00000", "00000", "11110", "10001", "10001", "10001", "10001"),
    'o': ("00000", "00000", "01110", "10001", "10001", "10001", "01110"),
    'p': ("00000", "11110", "10001", "10001", "11110", "10000", "10000"),
    'q': ("00000", "01111", "10001", "10001", "01111", "00001", "00001"),
    'r': ("00000", "00000", "10110", "11001", "10000", "10000", "10000"),
    's': ("00000", "00000", "01111", "10000", "01110", "00001", "11110"),
    't': ("01000", "01000", "11110", "01000", "01000", "01000", "00110"),
    'u': ("00000", "00000", "10001", "10001", "10001", "10011", "01101"),
    'v': ("00000", "00000", "10001", "10001", "10001", "01010", "00100"),
    'w': ("00000", "00000", "10001", "10101", "10101", "10101", "01010"),
    'x': ("00000", "00000", "10001", "01010", "00100", "01010", "10001"),
    'y': ("00000", "00000", "10001", "10001", "01111", "00001", "01110"),
    'z': ("00000", "00000", "11111", "00010", "00100", "01000", "11111"),
    '0': ("01110", "10001", "10011", "10101", "11001", "10001", "01110"),
    '1': ("00100", "01100", "00100", "00100", "00100", "00100", "01110"),
    '2': ("01110", "10001", "00001", "00110", "01000", "10000", "11111"),
    '3': ("11111", "00010", "00100", "00010", "00001", "10001", "01110"),
    '4': ("00010", "00110", "01010", "10010", "11111", "00010", "00010"),
    '5': ("11111", "10000", "11110", "00001", "00001", "10001", "01110"),
    '6': ("00110", "01000", "10000", "11110", "10001", "10001", "01110"),
    '7': ("11111", "00001", "00010", "00100", "01000", "01000", "01000"),
    '8': ("01110", "10001", "10001", "01110", "10001", "10001", "01110"),
    '9': ("01110", "10001", "10001", "01111", "00001", "00010", "01100"),
    ' ': ("00000", "00000", "00000", "00000", "00000", "00000", "00000"),
    '.': ("00000", "00000", "00000", "00000", "00000", "01100", "01100"),
    ',': ("00000", "00000", "00000", "00000", "01100", "00100", "01000"),
    "'": ("00100", "00100", "01000", "00000", "00000", "00000", "00000"),
    ':': ("00000", "01100", "01100", "00000", "01100", "01100", "00000"),
    ';': ("00000", "01100", "01100", "00000", "01100", "00100", "01000"),
    '!': ("00100", "00100", "00100", "00100", "00100", "00000", "00100"),
    '?': ("01110", "10001", "00001", "00110", "00100", "00000", "00100"),
    '-': ("00000", "00000", "00000", "01110", "00000", "00000", "00000"),
    '(': ("00010", "00100", "01000", "01000", "01000", "00100", "00010"),
    ')': ("01000", "00100", "00010", "00010", "00010", "00100", "01000"),
    '/': ("00001", "00010", "00010", "00100", "01000", "01000", "10000"),
    '&': ("01100", "10010", "10100", "01000", "10101", "10010", "01101"),
    '%': ("11001", "11010", "00010", "00100", "01000", "01011", "10011"),
    '"': ("01010", "01010", "00000", "00000", "00000", "00000", "00000"),
    '+': ("00000", "00100", "00100", "01110", "00100", "00100", "00000"),
    '=': ("00000", "00000", "01110", "00000", "01110", "00000", "00000"),
    '*': ("00000", "10101", "01110", "11111", "01110", "10101", "00000"),
    '$': ("00100", "01111", "10100", "01110", "00101", "11110", "00100"),
    '#': ("01010", "01010", "11111", "01010", "11111", "01010", "01010"),
    '@': ("01110", "10001", "10111", "10101", "10110", "10000", "01110"),
    '_': ("00000", "00000", "00000", "00000", "00000", "00000", "11111"),
    '[': ("01110", "01000", "01000", "01000", "01000", "01000", "01110"),
    ']': ("01110", "00010", "00010", "00010", "00010", "00010", "01110"),
    '<': ("00010", "00100", "01000", "10000", "01000", "00100", "00010"),
    '>': ("01000", "00100", "00010", "00001", "00010", "00100", "01000"),
    '^': ("00100", "01010", "10001", "00000", "00000", "00000", "00000"),
    '~': ("00000", "00000", "01001", "10110", "00000", "00000", "00000"),
    '|': ("00100", "00100", "00100", "00100", "00100", "00100", "00100"),
    '\\': ("10000", "01000", "01000", "00100", "00010", "00010", "00001"),
    chr(8226): ("00000", "00000", "01100", "01100", "01100", "00000", "00000"),
}


def tw(s, sc):
    return len(s) * 6 * sc - sc if s else 0


def draw_text(x, y, s, sc, c, align="l"):
    if align == "c":
        x -= tw(s, sc) // 2
    elif align == "r":
        x -= tw(s, sc)
    cx = x
    for ch in s:
        g = FONT.get(ch, FONT["?"])
        for r, row in enumerate(g):
            for col, bit in enumerate(row):
                if bit == "1":
                    rect(cx + col * sc, y + r * sc, sc, sc, c)
        cx += 6 * sc
    return cx


def wrap(text, maxw, sc):
    lines = []
    for word in text.split(" "):
        if not lines:
            lines.append(word)
        elif tw(lines[-1] + " " + word, sc) <= maxw:
            lines[-1] += " " + word
        else:
            lines.append(word)
    return lines


def para(x, y, text, maxw, sc, c, leading=None):
    if leading is None:
        leading = 7 * sc + 4
    for ln in wrap(text, maxw, sc):
        draw_text(x, y, ln, sc, c)
        y += leading
    return y


def panel(x, y, w, h):
    rect(x, y, w, h, PANEL)
    rect(x, y, w, 2, INK)
    rect(x, y + h - 2, w, 2, INK)
    rect(x, y, 2, h, INK)
    rect(x + w - 2, y, 2, h, INK)


def kicker(x, y, s):
    draw_text(x, y, s, 2, RED)


# ---------------------------------------------------------------- scenes
def scene_kuwait(x, y, w, h):
    vgrad(x, y, w, h, (35, 47, 71), (224, 138, 62))
    ground = y + h - 34
    rect(x, ground, w, 34, (23, 22, 28))
    # skyline silhouettes
    sil = (28, 26, 32)
    heights = [46, 70, 52, 88, 60, 96, 44, 78, 58, 66, 84, 50]
    bw = w // len(heights)
    for i, hh in enumerate(heights):
        bx = x + i * bw + 2
        rect(bx, ground - hh, bw - 4, hh, sil)
        rect(bx + 4, ground - hh - 6, 6, 6, sil)
    # Kuwait Towers: three stalks with spheres
    for sx, sh, sr in ((x + 400, 118, 15), (x + 448, 148, 18), (x + 500, 104, 12)):
        rect(sx - 4, ground - sh, 8, sh, (30, 32, 40))
        disc(sx, ground - sh - 6, sr, (38, 96, 110))
        disc(sx - sr // 3, ground - sh - 6 - sr // 3, sr // 3, (96, 155, 170))
    # explosion glow at a building base
    ex, ey = x + 250, ground - 4
    disc(ex, ey, 22, (232, 106, 28))
    disc(ex, ey, 14, (245, 166, 35))
    disc(ex, ey, 7, (255, 224, 138))
    for k in range(6):
        import math
        a = math.radians(k * 60 + 15)
        line(ex, ey, ex + int(30 * math.cos(a)), ey + int(30 * math.sin(a)),
             (245, 166, 35))
    # smoke column rising from the blast
    for sx, sy, sr, c in ((x + 240, ground - 48, 15, (110, 108, 105)),
                           (x + 260, ground - 74, 19, (128, 126, 122)),
                           (x + 242, ground - 100, 22, (146, 144, 140)),
                           (x + 264, ground - 124, 16, (110, 108, 105))):
        disc(sx, sy, sr, c)
    # drone silhouette, top right
    dx, dy = x + 520, y + 34
    rect(dx - 16, dy - 3, 32, 6, (16, 16, 24))
    rect(dx - 4, dy - 9, 8, 6, (16, 16, 24))
    line(dx - 26, dy - 10, dx - 6, dy - 10, (16, 16, 24))
    line(dx + 6, dy - 10, dx + 26, dy - 10, (16, 16, 24))
    line(dx - 30, dy - 13, dx - 2, dy - 7, (16, 16, 24))
    line(dx + 2, dy - 7, dx + 30, dy - 13, (16, 16, 24))
    disc(dx, dy + 12, 2, (232, 106, 28))


def scene_storm(x, y, w, h):
    vgrad(x, y, w, h, (58, 62, 74), (110, 116, 128))
    # storm clouds
    for cx, cy, rx, ry in ((x + 60, y + 22, 62, 16), (x + 190, y + 14, 80, 18),
                           (x + 300, y + 26, 56, 14)):
        for dx in range(-rx, rx + 1, 4):
            dy = int(ry * (1 - (dx / rx) ** 2) ** 0.5)
            rect(cx + dx, cy - dy, 4, dy * 2, (48, 50, 60))
    # parade balloon: big striped balloon with basket
    bx, by = x + 120, y + 58
    disc(bx, by, 40, (179, 39, 30))
    disc(bx - 12, by - 6, 26, (217, 79, 48))
    disc(bx + 14, by + 8, 18, (217, 79, 48))
    line(bx - 24, by + 32, bx - 10, by + 54, INK)
    line(bx + 24, by + 32, bx + 10, by + 54, INK)
    rect(bx - 11, by + 54, 22, 14, (90, 60, 30))
    # rain, deterministic slashes, plus wind streaks
    for i in range(26):
        rx = x + (i * 37 + 11) % w
        ry = y + (i * 53 + 7) % (h - 20)
        line(rx, ry, rx - 6, ry + 12, (174, 191, 216))
    for wx, wy, wl in ((x + 230, y + 30, 46), (x + 250, y + 48, 34),
                       (x + 210, y + 66, 40)):
        line(wx, wy, wx + wl, wy + 4, (200, 208, 222))
    rect(x, y + h - 12, w, 12, (38, 38, 44))


def scene_chess(x, y, w, h):
    rect(x, y, w, h, (217, 201, 163))
    sq = 11
    bx, by = x + 18, y + 8
    for r in range(8):
        for c in range(8):
            col = (240, 217, 181) if (r + c) % 2 == 0 else (181, 136, 99)
            rect(bx + c * sq, by + r * sq, sq, sq, col)
    # pieces: white king, black queen, pawns (drawn large, centred on squares)
    def piece(cx, cy, col, crown):
        disc(cx, cy, 6, col)
        rect(cx - 6, cy + 4, 12, 3, col)
        if crown:
            rect(cx - 1, cy - 11, 2, 5, col)
            line(cx - 5, cy - 7, cx + 5, cy - 7, col)
    piece(bx + 4 * sq + 5, by + 7 * sq + 5, (250, 248, 240), True)   # white king
    piece(bx + 3 * sq + 5, by + 0 * sq + 5, (30, 28, 26), True)     # black queen
    piece(bx + 4 * sq + 5, by + 6 * sq + 5, (250, 248, 240), False)  # white pawn
    piece(bx + 2 * sq + 5, by + 1 * sq + 5, (30, 28, 26), False)    # black pawn
    # chess clock at the right
    cx0, cy0 = x + w - 96, y + 22
    rect(cx0, cy0, 78, 44, (40, 38, 34))
    disc(cx0 + 20, cy0 + 24, 13, (245, 243, 235))
    disc(cx0 + 58, cy0 + 24, 13, (245, 243, 235))
    line(cx0 + 20, cy0 + 24, cx0 + 20, cy0 + 15, INK)
    line(cx0 + 20, cy0 + 24, cx0 + 27, cy0 + 24, INK)
    line(cx0 + 58, cy0 + 24, cx0 + 58, cy0 + 15, INK)
    line(cx0 + 58, cy0 + 24, cx0 + 51, cy0 + 24, INK)
    rect(cx0 + 8, cy0 - 6, 22, 6, (120, 40, 30))
    rect(cx0 + 48, cy0 - 6, 22, 6, (60, 58, 54))


def scene_gaza(x, y, w, h):
    vgrad(x, y, w, h, (217, 200, 168), (190, 168, 132))
    ground = y + h - 26
    rect(x, ground, w, 26, (74, 66, 56))
    # broken skyline: rubble blocks with jagged, shattered tops
    rub = (58, 52, 46)
    poly([(x + 8, ground), (x + 8, ground - 52), (x + 20, ground - 64),
          (x + 30, ground - 50), (x + 44, ground - 66), (x + 60, ground - 52),
          (x + 60, ground)], rub)
    rect(x + 70, ground - 34, 44, 34, rub)
    poly([(x + 124, ground), (x + 124, ground - 66), (x + 138, ground - 80),
          (x + 150, ground - 62), (x + 164, ground - 78), (x + 180, ground - 64),
          (x + 180, ground)], (70, 63, 55))
    rect(x + 190, ground - 44, 48, 44, rub)
    poly([(x + 248, ground), (x + 248, ground - 56), (x + 262, ground - 70),
          (x + 274, ground - 54), (x + 288, ground - 66), (x + 304, ground - 56),
          (x + 304, ground)], (70, 63, 55))
    # smoke hugging the shattered roofs
    for sx, sy, sr in ((x + 150, ground - 92, 14), (x + 130, ground - 108, 11),
                       (x + 170, ground - 106, 9)):
        disc(sx, sy, sr, (150, 146, 138))
    # fallen rubble chunk on the right
    poly([(x + 262, ground), (x + 268, ground - 16), (x + 282, ground - 20),
          (x + 296, ground - 8), (x + 298, ground)], (88, 80, 68))
    # small window holes in the standing wall
    rect(x + 136, ground - 56, 8, 10, (30, 28, 24))
    rect(x + 160, ground - 56, 8, 10, (30, 28, 24))


def scene_uk(x, y, w, h):
    rect(x, y, w, h, (242, 237, 224))
    base = y + h - 30
    # bars: migration falling year by year
    vals = [92, 80, 68, 56, 44, 30]
    bw, gap = 30, 12
    bx = x + 26
    for i, v in enumerate(vals):
        col = RED if i == len(vals) - 1 else BLUE
        rect(bx + i * (bw + gap), base - v, bw, v, col)
    # axes
    rect(x + 16, base, w - 32, 2, INK)
    rect(x + 16, y + 12, 2, base - y - 12, INK)
    # red down arrow across the bars
    line(bx - 6, y + 34, bx + 6 * (bw + gap) - 6, base - 34, RED)
    line(bx + 6 * (bw + gap) - 6, base - 34, bx + 6 * (bw + gap) - 26, base - 34, RED)
    line(bx + 6 * (bw + gap) - 6, base - 34, bx + 6 * (bw + gap) - 8, base - 52, RED)
    draw_text(x + 22, base + 8, "1997", 1, GREY)
    draw_text(x + w - 52, base + 8, "2026", 1, GREY)


def scene_court(x, y, w, h):
    vgrad(x, y, w, h, (207, 214, 221), (226, 222, 210))
    ground = y + h - 22
    cx = x + w // 2
    # pediment + entablature
    poly([(cx - 120, y + 52), (cx + 120, y + 52), (cx, y + 16)], (232, 226, 210))
    rect(cx - 120, y + 52, 240, 12, (232, 226, 210))
    rect(cx - 120, y + 52, 240, 2, INK)
    # four columns
    for i in range(4):
        colx = cx - 102 + i * 62
        rect(colx, y + 64, 18, 62, (245, 242, 232))
        rect(colx - 3, y + 64, 24, 5, (245, 242, 232))
        rect(colx - 3, y + 121, 24, 5, (245, 242, 232))
        rect(colx, y + 64, 2, 62, (200, 196, 184))
    # dark door
    rect(cx - 16, y + 96, 32, 30, (52, 48, 44))
    # steps
    rect(x + 30, ground - 4, w - 60, 4, (185, 178, 160))
    rect(x + 18, ground, w - 36, 4, (170, 163, 145))
    rect(x, ground + 4, w, 18, (155, 148, 130))


# ---------------------------------------------------------------- build page
def build():
    rect(0, 0, W, H, PAPER)

    # masthead: small globe at left, big name, red rule, dateline
    ring(58, 52, 26, INK, 3)
    line(32, 52, 84, 52, INK)
    line(58, 26, 58, 78, INK)
    for dx in (-13, 13):
        line(58 + dx, 30, 58 + dx, 74, INK)
    draw_text(112, 18, "THE WORLD TODAY", 9, INK)
    rect(20, 90, 984, 5, RED)
    rect(20, 99, 984, 2, INK)
    date = "FRIDAY 27 NOVEMBER 2026"
    dw = tw(date, 3)
    draw_text((W - dw) // 2, 108, date, 3, INK)
    line(20, 116, (W - dw) // 2 - 16, 116, INK)
    line((W + dw) // 2 + 16, 116, 1004, 116, INK)
    rect(20, 132, 984, 2, INK)

    # ---- lead story: Kuwait drone strike
    panel(20, 140, 620, 430)
    scene_kuwait(22, 142, 616, 220)
    kicker(32, 372, "MIDDLE EAST - LEAD STORY")
    para(32, 392, "DRONE STRIKE IN KUWAIT KILLS TWO ITALIANS", 580, 4, INK)
    para(32, 462, "Kuwait blames an Iranian drone for the attack on "
         "workers; Tehran denies any role as Gulf tensions flare.",
         580, 2, INK)
    draw_text(32, 540, "KUWAIT CITY - 27 NOV", 2, GREY)

    # ---- right column: storm, then chess
    panel(656, 140, 348, 212)
    scene_storm(658, 142, 344, 96)
    kicker(668, 246, "UNITED STATES")
    para(668, 264, "STORM HALTS 100TH MACY'S PARADE", 316, 3, INK)
    para(668, 312, "First postponement ever; 500,000 lose power.",
         316, 2, INK)

    panel(656, 364, 348, 206)
    scene_chess(658, 366, 344, 88)
    kicker(668, 462, "SPORT - CHESS")
    para(668, 480, "GUKESH, SINDAROV DRAW MARATHON GAME 3", 316, 3, INK)
    draw_text(668, 548, "Nothing to separate them.", 2, INK)

    # ---- bottom row: Gaza, UK migration, Depardieu
    panel(20, 586, 320, 342)
    scene_gaza(22, 588, 316, 150)
    kicker(32, 748, "GAZA")
    para(32, 766, "HAMAS WEIGHS RESPONSE AS ISRAEL KILLS 10", 304, 3, INK)
    para(32, 846, "Ten killed in Gaza strikes; mediators push to hold "
         "the ceasefire.", 304, 2, INK)

    panel(352, 586, 320, 342)
    scene_uk(354, 588, 316, 150)
    kicker(364, 748, "BRITAIN")
    para(364, 766, "UK NET MIGRATION AT LOWEST SINCE 1997", 304, 3, INK)
    para(364, 846, "Lowest in nearly 30 years, excluding the pandemic, "
         "figures show.", 304, 2, INK)

    panel(684, 586, 320, 342)
    scene_court(686, 588, 316, 150)
    kicker(696, 748, "FRANCE")
    para(696, 766, "DEPARDIEU TO FACE TRIAL OVER ALLEGED 2018 RAPE",
         304, 3, INK)
    para(696, 846, "French court orders trial of the actor over an "
         "alleged 2018 rape.", 304, 2, INK)

    # ---- footer ticker + sign-off
    rect(20, 936, 984, 2, INK)
    para(20, 946, "ALSO TODAY: ECB picks Hernandez de Cos as president - "
         "Tanker capsizes off Ibiza, one dead - FIFA confirms cyberattack "
         "- Trump seeks probe into 'fake' GDP data", 984, 2, INK)
    draw_text(512, 992, "THE WORLD TODAY - FRIDAY 27 NOVEMBER 2026", 2,
              GREY, align="c")


# ---------------------------------------------------------------- PNG writer
def png_bytes():
    raw = b"".join(b"\x00" + bytes(img[y * W * 3:(y + 1) * W * 3])
                   for y in range(H))
    comp = zlib.compress(raw, 9)

    def chunk(typ, data):
        body = typ + data
        return (struct.pack(">I", len(data)) + body +
                struct.pack(">I", crc32(body) & 0xFFFFFFFF))

    return (b"\x89PNG\r\n\x1a\n" +
            chunk(b"IHDR", struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0)) +
            chunk(b"IDAT", comp) +
            chunk(b"IEND", b""))


def main():
    build()
    outdir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    os.makedirs(outdir, exist_ok=True)
    path = os.path.join(outdir, "entry.png")
    with open(path, "wb") as f:
        f.write(png_bytes())
    os.chmod(path, 0o644)


if __name__ == "__main__":
    main()
