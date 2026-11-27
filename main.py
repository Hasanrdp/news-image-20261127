#!/usr/bin/env python3
"""The World Today -- Friday 27 November 2026.

A one-page newspaper front page that sums up the world's news of
Friday 27 November 2026 in a single 1024x1024 image.

Pure standard library: the program draws every pixel itself (no fonts,
no image files, no network) and writes /output/entry.png. Running it
twice writes byte-identical output. The program checks its own output
against the pinned SHA-256 and byte count below before it reports
success, so a changed picture can never slip through silently.

Entry for the make.fun news-image-20261127 bounty.
"""

import hashlib
import os
import struct
import sys
import zlib

# Pinned after the first verified run: the exact bytes this program
# must produce. Verified 27 Nov 2026, two runs byte-identical.
EXPECTED_SHA256 = "b701e1bf363c5ae6d3d2b9383438c502bd35870ae9b08b9cdecf161411a37070"
EXPECTED_SIZE = 45947

W = 1024
H = 1024

# ---------------------------------------------------------------- palette
PAPER = (247, 242, 231)   # warm newsprint
PAPER2 = (238, 231, 214)  # panel newsprint
INK = (20, 20, 20)
INK_SOFT = (58, 58, 58)
RED = (179, 38, 30)       # masthead red
BLUE = (29, 78, 158)
GOLD = (201, 162, 39)
TEAL = (15, 118, 110)
GREEN = (46, 125, 50)
ORANGE = (214, 106, 24)
PURPLE = (106, 62, 158)
BROWN = (121, 85, 50)
SKY = (174, 205, 226)
SKY_DARK = (43, 72, 110)
NIGHT = (24, 38, 66)
WHITE = (255, 255, 255)
GREY = (148, 148, 148)
LINE = (180, 172, 152)

REGION_COLORS = {
    "NORTH AMERICA": (179, 38, 30),
    "EUROPE": (29, 78, 158),
    "MIDDLE EAST": (121, 85, 50),
    "ASIA": (179, 38, 30),
    "AFRICA": (214, 106, 24),
    "LATIN AMERICA": (15, 118, 110),
    "PACIFIC": (15, 118, 110),
    "BUSINESS": (106, 62, 158),
    "SCIENCE & TECH": (46, 125, 50),
    "SPORT & CULTURE": (201, 162, 39),
}

# ---------------------------------------------------------------- canvas
class Canvas:
    def __init__(self, w, h, bg):
        self.w = w
        self.h = h
        self.px = bytearray(w * h * 3)
        r, g, b = bg
        for i in range(0, w * h * 3, 3):
            self.px[i] = r
            self.px[i + 1] = g
            self.px[i + 2] = b

    def set(self, x, y, color):
        if 0 <= x < self.w and 0 <= y < self.h:
            i = (y * self.w + x) * 3
            self.px[i], self.px[i + 1], self.px[i + 2] = color

    def get(self, x, y):
        i = (y * self.w + x) * 3
        return (self.px[i], self.px[i + 1], self.px[i + 2])

    def rect(self, x, y, w, h, color):
        x0 = max(0, x)
        y0 = max(0, y)
        x1 = min(self.w, x + w)
        y1 = min(self.h, y + h)
        r, g, b = color
        for yy in range(y0, y1):
            base = (yy * self.w + x0) * 3
            for xx in range(x0, x1):
                i = base + (xx - x0) * 3
                self.px[i] = r
                self.px[i + 1] = g
                self.px[i + 2] = b

    def hline(self, x, y, w, color):
        self.rect(x, y, w, 1, color)

    def vline(self, x, y, h, color):
        self.rect(x, y, 1, h, color)

    def line(self, x0, y0, x1, y1, color):
        dx = abs(x1 - x0)
        dy = -abs(y1 - y0)
        sx = 1 if x0 < x1 else -1
        sy = 1 if y0 < y1 else -1
        err = dx + dy
        while True:
            self.set(x0, y0, color)
            if x0 == x1 and y0 == y1:
                return
            e2 = 2 * err
            if e2 >= dy:
                err += dy
                x0 += sx
            if e2 <= dx:
                err += dx
                y0 += sy

    def circle(self, cx, cy, r, color):
        for yy in range(cy - r, cy + r + 1):
            half = int((r * r - (yy - cy) * (yy - cy)) ** 0.5) if abs(yy - cy) <= r else 0
            if half:
                self.rect(cx - half, yy, 2 * half + 1, 1, color)

    def disc(self, cx, cy, r, color):
        self.circle(cx, cy, r, color)

    def ring(self, cx, cy, r, t, color):
        for yy in range(cy - r, cy + r + 1):
            for xx in range(cx - r, cx + r + 1):
                d = ((xx - cx) ** 2 + (yy - cy) ** 2) ** 0.5
                if r - t <= d <= r:
                    self.set(xx, yy, color)

    def ellipse(self, cx, cy, rx, ry, color):
        for yy in range(cy - ry, cy + ry + 1):
            t = (yy - cy) / ry
            half = int(rx * (1 - t * t) ** 0.5) if abs(t) <= 1 else 0
            if half:
                self.rect(cx - half, yy, 2 * half + 1, 1, color)

    def poly(self, pts, color):
        # Scanline fill for any simple polygon.
        ys = [p[1] for p in pts]
        for y in range(max(0, min(ys)), min(self.h, max(ys) + 1)):
            xs = []
            n = len(pts)
            for i in range(n):
                x0, y0 = pts[i]
                x1, y1 = pts[(i + 1) % n]
                if (y0 <= y < y1) or (y1 <= y < y0):
                    x = x0 + (y - y0) * (x1 - x0) / (y1 - y0)
                    xs.append(x)
            xs.sort()
            for j in range(0, len(xs) - 1, 2):
                self.rect(int(xs[j]), y, max(1, int(xs[j + 1]) - int(xs[j])), 1, color)

    def blend(self, x, y, color, a):
        # Alpha blend a colour over the pixel at x, y (a in 0..1).
        if 0 <= x < self.w and 0 <= y < self.h:
            r, g, b = self.get(x, y)
            cr, cg, cb = color
            self.set(x, y, (int(r + (cr - r) * a), int(g + (cg - g) * a),
                            int(b + (cb - b) * a)))


def lcg(seed):
    """Deterministic pseudo-random stream (fixed seed, no `random`)."""
    state = seed & 0xFFFFFFFF
    while True:
        state = (1664525 * state + 1013904223) & 0xFFFFFFFF
        yield state / 4294967296.0


# ---------------------------------------------------------------- PNG out
def write_png(canvas, path):
    raw = bytearray()
    stride = canvas.w * 3
    for y in range(canvas.h):
        raw.append(0)  # filter: none
        raw += canvas.px[y * stride:(y + 1) * stride]
    comp = zlib.compress(bytes(raw), 9)

    def chunk(tag, data):
        out = struct.pack(">I", len(data)) + tag + data
        out += struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)
        return out

    ihdr = struct.pack(">IIBBBBB", canvas.w, canvas.h, 8, 2, 0, 0, 0)
    png = b"\x89PNG\r\n\x1a\n"
    png += chunk(b"IHDR", ihdr)
    png += chunk(b"IDAT", comp)
    png += chunk(b"IEND", b"")
    with open(path, "wb") as f:
        f.write(png)
    return png

# ---------------------------------------------------------------- 5x7 font
# Each glyph: 7 rows of 5 bits, '#' = ink. Lowercase maps to uppercase.
FONT = {
    "A": ("01110", "10001", "10001", "11111", "10001", "10001", "10001"),
    "B": ("11110", "10001", "10001", "11110", "10001", "10001", "11110"),
    "C": ("01110", "10001", "10000", "10000", "10000", "10001", "01110"),
    "D": ("11110", "10001", "10001", "10001", "10001", "10001", "11110"),
    "E": ("11111", "10000", "10000", "11110", "10000", "10000", "11111"),
    "F": ("11111", "10000", "10000", "11110", "10000", "10000", "10000"),
    "G": ("01110", "10001", "10000", "10111", "10001", "10001", "01111"),
    "H": ("10001", "10001", "10001", "11111", "10001", "10001", "10001"),
    "I": ("01110", "00100", "00100", "00100", "00100", "00100", "01110"),
    "J": ("00111", "00010", "00010", "00010", "00010", "10010", "01100"),
    "K": ("10001", "10010", "10100", "11000", "10100", "10010", "10001"),
    "L": ("10000", "10000", "10000", "10000", "10000", "10000", "11111"),
    "M": ("10001", "11011", "10101", "10101", "10001", "10001", "10001"),
    "N": ("10001", "11001", "10101", "10011", "10001", "10001", "10001"),
    "O": ("01110", "10001", "10001", "10001", "10001", "10001", "01110"),
    "P": ("11110", "10001", "10001", "11110", "10000", "10000", "10000"),
    "Q": ("01110", "10001", "10001", "10001", "10101", "10010", "01101"),
    "R": ("11110", "10001", "10001", "11110", "10100", "10010", "10001"),
    "S": ("01111", "10000", "10000", "01110", "00001", "00001", "11110"),
    "T": ("11111", "00100", "00100", "00100", "00100", "00100", "00100"),
    "U": ("10001", "10001", "10001", "10001", "10001", "10001", "01110"),
    "V": ("10001", "10001", "10001", "10001", "10001", "01010", "00100"),
    "W": ("10001", "10001", "10001", "10101", "10101", "11011", "10001"),
    "X": ("10001", "10001", "01010", "00100", "01010", "10001", "10001"),
    "Y": ("10001", "10001", "01010", "00100", "00100", "00100", "00100"),
    "Z": ("11111", "00001", "00010", "00100", "01000", "10000", "11111"),
    "0": ("01110", "10001", "10011", "10101", "11001", "10001", "01110"),
    "1": ("00100", "01100", "00100", "00100", "00100", "00100", "01110"),
    "2": ("01110", "10001", "00001", "00110", "01000", "10000", "11111"),
    "3": ("11111", "00010", "00100", "00010", "00001", "10001", "01110"),
    "4": ("00010", "00110", "01010", "10010", "11111", "00010", "00010"),
    "5": ("11111", "10000", "11110", "00001", "00001", "10001", "01110"),
    "6": ("00110", "01000", "10000", "11110", "10001", "10001", "01110"),
    "7": ("11111", "00001", "00010", "00100", "01000", "01000", "01000"),
    "8": ("01110", "10001", "10001", "01110", "10001", "10001", "01110"),
    "9": ("01110", "10001", "10001", "01111", "00001", "00010", "01100"),
    " ": ("00000", "00000", "00000", "00000", "00000", "00000", "00000"),
    ".": ("00000", "00000", "00000", "00000", "00000", "01100", "01100"),
    ",": ("00000", "00000", "00000", "00000", "01100", "00100", "01000"),
    ":": ("00000", "01100", "01100", "00000", "01100", "01100", "00000"),
    ";": ("00000", "01100", "01100", "00000", "01100", "00100", "01000"),
    "!": ("00100", "00100", "00100", "00100", "00100", "00000", "00100"),
    "?": ("01110", "10001", "00001", "00110", "00100", "00000", "00100"),
    "'": ("00100", "00100", "01000", "00000", "00000", "00000", "00000"),
    "-": ("00000", "00000", "00000", "01110", "00000", "00000", "00000"),
    "/": ("00001", "00010", "00010", "00100", "01000", "01000", "10000"),
    "(": ("00010", "00100", "01000", "01000", "01000", "00100", "00010"),
    ")": ("01000", "00100", "00010", "00010", "00010", "00100", "01000"),
    "&": ("01100", "10010", "10100", "01000", "10101", "10010", "01101"),
    "%": ("11001", "11010", "00010", "00100", "01000", "01011", "10011"),
    "$": ("00100", "01111", "10100", "01110", "00101", "11110", "00100"),
    "#": ("01010", "01010", "11111", "01010", "11111", "01010", "01010"),
    "@": ("01110", "10001", "10111", "10101", "10110", "10000", "01110"),
    "+": ("00000", "00100", "00100", "11111", "00100", "00100", "00000"),
    "*": ("00000", "10101", "01110", "11111", "01110", "10101", "00000"),
    "=": ("00000", "00000", "11111", "00000", "11111", "00000", "00000"),
    '"': ("01010", "01010", "00000", "00000", "00000", "00000", "00000"),
    "_": ("00000", "00000", "00000", "00000", "00000", "00000", "11111"),
    "[": ("01110", "01000", "01000", "01000", "01000", "01000", "01110"),
    "]": ("01110", "00010", "00010", "00010", "00010", "00010", "01110"),
    "<": ("00010", "00100", "01000", "10000", "01000", "00100", "00010"),
    ">": ("01000", "00100", "00010", "00001", "00010", "00100", "01000"),
    "|": ("00100", "00100", "00100", "00100", "00100", "00100", "00100"),
    "\\": ("10000", "01000", "01000", "00100", "00010", "00010", "00001"),
    "•": ("00000", "00000", "01100", "01100", "01100", "00000", "00000"),
    "–": ("00000", "00000", "00000", "11111", "00000", "00000", "00000"),
    "—": ("00000", "00000", "00000", "11111", "00000", "00000", "00000"),
    "’": ("00100", "00100", "01000", "00000", "00000", "00000", "00000"),
    "‘": ("00100", "00100", "01000", "00000", "00000", "00000", "00000"),
    "“": ("01010", "01010", "00000", "00000", "00000", "00000", "00000"),
    "”": ("01010", "01010", "00000", "00000", "00000", "00000", "00000"),
}

# The euro sign is drawn as a C with two bars; map it to a glyph we own.
FONT["€"] = ("01110", "10001", "10000", "11110", "10000", "11110", "01110")
FONT["£"] = ("00110", "01000", "10000", "11110", "10000", "01000", "11111")


def text_width(text, scale):
    return len(text) * 6 * scale - scale


def draw_text(cv, x, y, text, scale, color):
    """Draw text at scale; returns the x just past the last glyph."""
    cx = x
    for ch in text:
        glyph = FONT.get(ch.upper(), FONT.get(ch, FONT[" "]))
        for row in range(7):
            bits = glyph[row]
            for col in range(5):
                if bits[col] == "1":
                    cv.rect(cx + col * scale, y + row * scale, scale, scale, color)
        cx += 6 * scale
    return cx


def draw_text_centered(cv, cx, y, text, scale, color):
    w = text_width(text, scale)
    return draw_text(cv, cx - w // 2, y, text, scale, color)


def wrap(text, max_chars):
    """Greedy word wrap to at most max_chars per line."""
    words = text.split(" ")
    lines = []
    cur = ""
    for w in words:
        if not cur:
            cur = w
        elif len(cur) + 1 + len(w) <= max_chars:
            cur += " " + w
        else:
            lines.append(cur)
            cur = w
    if cur:
        lines.append(cur)
    return lines


def draw_wrapped(cv, x, y, text, scale, color, max_chars, line_gap=2):
    lh = 7 * scale + line_gap
    for i, line in enumerate(wrap(text, max_chars)):
        draw_text(cv, x, y + i * lh, line, scale, color)
    return y + len(wrap(text, max_chars)) * lh

# ---------------------------------------------------------------- scenes
def scene_storm(cv, x, y, w, h):
    """Lead scene: a giant parade balloon over the New York skyline in
    a Thanksgiving nor'easter -- dark sky, slanting rain, lit windows."""
    cv.rect(x, y, w, h, NIGHT)
    # clouds
    for cx, cy, r in ((x + 60, y + 26, 34), (x + 150, y + 16, 26),
                      (x + 300, y + 30, 30), (x + 390, y + 18, 22)):
        cv.disc(cx, cy, r, (52, 66, 96))
        cv.disc(cx + 22, cy + 6, r - 8, (52, 66, 96))
    # skyline
    rng = lcg(27112026)
    bx = x + 8
    while bx < x + w - 30:
        bw = 26 + int(next(rng) * 30)
        bh = 40 + int(next(rng) * 70)
        by = y + h - 26 - bh
        cv.rect(bx, by, bw, bh, (16, 24, 44))
        for wy in range(by + 8, y + h - 32, 12):
            for wx in range(bx + 5, bx + bw - 5, 10):
                if next(rng) < 0.55:
                    cv.rect(wx, wy, 4, 6, (255, 214, 120))
        bx += bw + 4
    cv.rect(x, y + h - 26, w, 26, (12, 18, 34))
    # the balloon: a big striped balloon tugged sideways by the wind.
    # Drawn as vertical slices so the stripes stay clipped to the
    # ellipse: each slice's height follows the ellipse equation.
    cx, cy = x + w // 2 + 40, y + 62
    import math
    for dx in range(-74, 75):
        t = dx / 74.0
        half = int(46 * math.sqrt(max(0.0, 1 - t * t)))
        col = WHITE if (dx // 15) % 2 == 0 else (214, 48, 38)
        cv.rect(cx + dx, cy - half, 1, 2 * half + 1, col)
    cv.ellipse(cx - 58, cy + 40, 14, 8, (214, 48, 38))
    cv.ellipse(cx + 58, cy + 40, 14, 8, (214, 48, 38))
    # strings down to the handlers
    cv.line(cx - 40, cy + 44, cx - 70, y + h - 26, (220, 220, 220))
    cv.line(cx + 40, cy + 44, cx + 70, y + h - 26, (220, 220, 220))
    # slanting rain
    rng = lcg(1127)
    for _ in range(90):
        rx = x + int(next(rng) * w)
        ry = y + int(next(rng) * h)
        ln = 8 + int(next(rng) * 8)
        cv.line(rx, ry, rx - 4, ry + ln, (150, 175, 205))


def scene_eu(cv, x, y, w, h):
    """EU summit: hemicycle of seats under a ring of twelve gold stars."""
    cv.rect(x, y, w, h, (28, 56, 120))
    # ring of twelve gold stars, high on the flag
    import math
    for k in range(12):
        a = 2 * math.pi * k / 12 - math.pi / 2
        sx = x + w // 2 + int(40 * math.cos(a))
        sy = y + 36 + int(26 * math.sin(a))
        cv.disc(sx, sy, 4, GOLD)
    # hemicycle of seats, low and clear of the stars
    for row in range(3):
        r = 36 - row * 9
        for k in range(9):
            a = math.pi * (0.15 + 0.7 * k / 8)
            sx = x + w // 2 + int(r * math.cos(a))
            sy = y + h - 10 - int(r * 0.55 * math.sin(a))
            cv.disc(sx, sy, 4, (235, 235, 235) if k % 2 else (180, 200, 235))
    # speaker's desk
    cv.rect(x + w // 2 - 30, y + h - 12, 60, 8, (120, 90, 40))
    cv.rect(x + w // 2 - 36, y + h - 6, 72, 3, GOLD)


def scene_football(cv, x, y, w, h):
    """American football: green field, yard lines, the ball, goalposts."""
    cv.rect(x, y, w, h, (34, 110, 58))
    for gy in range(y + 18, y + h - 8, 22):
        cv.hline(x, gy, w, (220, 235, 220))
    # goalposts
    cv.rect(x + 14, y + 10, 3, 44, (240, 210, 60))
    cv.rect(x + 14, y + 10, 26, 3, (240, 210, 60))
    cv.rect(x + 14, y + 10, 3, 3, (240, 210, 60))
    cv.rect(x + w - 40, y + 10, 3, 44, (240, 210, 60))
    cv.rect(x + w - 40, y + 10, 26, 3, (240, 210, 60))
    # the ball, mid-flight
    bx, by = x + w // 2, y + h // 2 - 4
    cv.ellipse(bx, by, 44, 26, (122, 74, 34))
    cv.ellipse(bx, by, 44, 26, (122, 74, 34))
    cv.line(bx - 24, by, bx + 24, by, WHITE)
    for lx in range(-16, 20, 8):
        cv.line(bx + lx, by - 6, bx + lx, by + 6, WHITE)
    # motion lines
    for k in range(3):
        cv.hline(bx - 78 - k * 4, by - 14 + k * 12, 26, WHITE)


def scene_waves(cv, x, y, w, h):
    """Nine-metre surf on the California coast: layered breakers."""
    cv.rect(x, y, w, h, SKY)
    cv.disc(x + w - 40, y + 26, 18, (255, 214, 120))
    # cliffs
    cv.poly([(x, y + h), (x, y + h - 44), (x + 60, y + h - 58),
             (x + 110, y + h - 40), (x + 120, y + h)], (122, 96, 66))
    cv.poly([(x + w, y + h), (x + w, y + h - 36), (x + w - 70, y + h - 52),
             (x + w - 120, y + h - 30), (x + w - 130, y + h)], (96, 76, 52))
    # sea: three breakers, foam on top
    for k, (wy, col) in enumerate(((y + h - 58, (28, 96, 150)),
                                   (y + h - 36, (18, 74, 130)),
                                   (y + h - 14, (12, 56, 108)))):
        for xx in range(x, x + w, 8):
            import math
            yy = wy + int(6 * math.sin((xx - x) / 26.0 + k))
            cv.rect(xx, yy, 8, y + h - yy, col)
        for xx in range(x, x + w, 16):
            import math
            yy = wy + int(6 * math.sin((xx - x) / 26.0 + k))
            cv.disc(xx + 6, yy - 2, 5, WHITE)
    # spray
    rng = lcg(909)
    for _ in range(26):
        sx = x + int(next(rng) * w)
        sy = y + h - 70 + int(next(rng) * 30)
        cv.disc(sx, sy, 2, WHITE)


def scene_mideast(cv, x, y, w, h):
    """Middle East at dusk: domes and a minaret against a red sun."""
    cv.rect(x, y, w, h, (232, 178, 120))
    cv.disc(x + w // 2 + 30, y + 26, 20, (214, 84, 40))
    cv.rect(x, y + h - 52, w, 52, (74, 52, 40))
    # dome
    cv.ellipse(x + 58, y + h - 52, 26, 20, (96, 68, 50))
    cv.rect(x + 32, y + h - 52, 52, 8, (96, 68, 50))
    cv.line(x + 58, y + h - 76, x + 58, y + h - 88, GOLD)
    cv.disc(x + 58, y + h - 90, 3, GOLD)
    # minaret
    cv.rect(x + w - 52, y + h - 108, 12, 108, (96, 68, 50))
    cv.poly([(x + w - 58, y + h - 108), (x + w - 34, y + h - 108),
             (x + w - 46, y + h - 126)], (120, 86, 62))
    # windows
    for wx in range(x + 12, x + w - 12, 16):
        cv.rect(wx, y + h - 34, 5, 8, (255, 214, 120))

# ---------------------------------------------------------------- the news
# Every story is dated 27 NOV 2026: it happened, or was first reported,
# on 27 November 2026 in some time zone. Flag "v" = confirmed by wire
# reports (Reuters / AP / CNN / USA Today) read this morning; "r" =
# reported today by the news wires as carried this morning.
# Headline, then one short line of detail.

LEAD = (
    "THE STORM THAT STOLE THANKSGIVING",
    "Macy's 100th parade moved to Saturday -- the first weather "
    "postponement in its history. 100 balloons grounded as a "
    "nor'easter brings 55-mph gusts and floods to New York.",
    "v",
)

SCENES = [
    ("EUROPE", "EU SPLIT ON 45BN UKRAINE LOAN",
     "Leaders in Brussels wrestle over a 1.58 trillion euro budget "
     "for 2028-34; Merz demands all 27 states share the loan.", "v"),
    ("SPORT & CULTURE", "STEELERS CUT RODGERS",
     "Pittsburgh releases the 42-year-old QB a day after benching "
     "him; Mason Rudolph starts tonight at home to Denver.", "v"),
    ("NORTH AMERICA", "NINE-METRE WAVES HIT CALIFORNIA",
     "Exceptional tides and surf near nine metres strike the "
     "California shore in the Thanksgiving-week swell.", "r"),
    ("MIDDLE EAST", "SEVEN KILLED IN GAZA CITY STRIKES",
     "Israeli strikes and artillery kill seven Palestinians, "
     "including the deputy education minister.", "r"),
]

# (region, headline, detail, flag)
GRID = [
    ("NORTH AMERICA", "THANKSGIVING STORM GROUNDS FLIGHTS",
     "56-mph gusts at LaGuardia disrupt East Coast travel.", "r"),
    ("NORTH AMERICA", "BLACK FRIDAY: SHOPPERS BUY ESSENTIALS",
     "Salesforce sees deeper November discounts than last year.", "r"),
    ("NORTH AMERICA", "BBC APPEALS IN TRUMP FLORIDA CASE",
     "Broadcaster challenges jurisdiction in documentary suit.", "r"),
    ("NORTH AMERICA", "PHILADELPHIA CANCELS ITS PARADE",
     "The nation's oldest Thanksgiving parade called off.", "v"),
    ("NORTH AMERICA", "TRUMP URGES PUTIN TO END AGGRESSION",
     "President calls on Moscow to halt its war in Europe.", "r"),
    ("EUROPE", "TUBE DRIVERS BEGIN 8-DAY STRIKE",
     "London Underground drivers start a winter walkout.", "r"),
    ("EUROPE", "SERBIA SETS 27 DECEMBER ELECTION",
     "Early presidential vote called after student protests.", "r"),
    ("EUROPE", "LE PEN ATTACKS EU BUDGET COMPROMISE",
     "French far-right leader slams deal ahead of vote.", "r"),
    ("EUROPE", "BARDELLA FACES NEW ANTISEMITISM CLAIMS",
     "French figure hit by fresh media accusations.", "r"),
    ("EUROPE", "UK WINS SWISS-LIKE EU CONSULTATION",
     "Britain gains consultative rights under new EU deals.", "r"),
    ("EUROPE", "CZECH CHIEF: DOWN RUSSIAN MISSILES",
     "Prague urges NATO to shoot down missiles in allied airspace.", "r"),
    ("EUROPE", "LITHUANIA HOLDS FIVE OVER VGTRK LINKS",
     "Five detained over suspected Russian state TV work.", "r"),
    ("EUROPE", "ESTONIA TO SHUT RAIL BORDER WITH RUSSIA",
     "Tallinn cites interference blamed on Russian intelligence.", "r"),
    ("EUROPE", "MURAL MOCKS MISSILES AT DUTCH CONSULATE",
     "Moscow mural shows missile supplies bound for Ukraine.", "r"),
    ("MIDDLE EAST", "KATZ WARNS OF GAZA OPERATION",
     "Israeli minister warns of a move displacing 1m people.", "r"),
    ("MIDDLE EAST", "KUSHNER: BIG PRISONER SWAP SHORTLY",
     "US envoy says the largest Russia-Ukraine swap is near.", "r"),
    ("MIDDLE EAST", "IRAQ SHUTS KURDISH BORDER POINTS",
     "Baghdad begins closing crossings run by Kurdish authorities.", "r"),
    ("MIDDLE EAST", "IRAQ JAILS EIGHT FRENCH IS FIGHTERS",
     "Court hands life sentences to French nationals who joined IS.", "r"),
    ("MIDDLE EAST", "TWO TANKERS HIT BY SEA MINES OFF OMAN",
     "Iran's Guards say mines struck vessels near Khasab.", "r"),
    ("MIDDLE EAST", "TWO ITALIANS KILLED IN KUWAIT BLAST",
     "Tehran drone attack on a steel plant kills two, Italy says.", "r"),
    ("MIDDLE EAST", "ISRAEL WARNS OF IRAN CHEMICAL ARMS",
     "Jerusalem cautions Tehran is building a chemical programme.", "r"),
    ("MIDDLE EAST", "US PRAISES SYRIA ARMS SEIZURES",
     "CENTCOM hails Damascus for seizing Iranian weapons.", "r"),
    ("ASIA", "ZELENSKYY WARNS OF NEW GRID ATTACK",
     "Kyiv fears Russia is readying a major strike on power.", "r"),
    ("ASIA", "VIETNAM RACES TO CLOSE US TRADE DEAL",
     "Tariffs of up to 35% threaten clothing and shoe exports.", "r"),
    ("ASIA", "KIM EXPANDS NUCLEAR ARSENAL USE",
     "North Korean leader unveils wider deployment of arms.", "r"),
    ("ASIA", "THAI REFINERY BLAST INJURES SEVEN",
     "Explosion at an oil refinery leaves four seriously hurt.", "r"),
    ("ASIA", "HONG KONG MARKS FIRE ANNIVERSARY",
     "City marks a year since the deadly Wang Fuk Court fire.", "r"),
    ("ASIA", "SINGAPORE TRIALS CLEANER SHIP FUEL",
     "Port and CMA CGM test emissions-saving fuel on runs.", "r"),
    ("ASIA", "BATUMI GAME HALTED AFTER FAN CLASH",
     "Europa League match paused 30 minutes as police clash.", "r"),
    ("AFRICA", "32 KILLED IN CAIRO FUEL-TRUCK FIRE",
     "Tanker flips and ignites, killing 32 in the capital.", "r"),
    ("AFRICA", "SUDANESE RETURN TO RUINED KHARTOUM",
     "Families come home to find houses destroyed by war.", "r"),
    ("AFRICA", "KENYA COURT HALTS EBOLA CENTRE",
     "Judge blocks construction of a US-backed facility.", "r"),
    ("AFRICA", "KHARTOUM REJECTS ADDIS PEACE PLAN",
     "Sudan dismisses Ethiopia's initiative to end the war.", "r"),
    ("LATIN AMERICA", "BRAZIL CONDEMNS TRUMP TARIFF PLAN",
     "Brasilia hits back at new US tariff proposals.", "r"),
    ("LATIN AMERICA", "MEXICO PRESSES MADRID OVER SINGER",
     "Mexico seeks return of a performer deported from Spain.", "r"),
    ("PACIFIC", "FRANCE, VANUATU IN ISLAND ROW",
     "Dispute over two uninhabited volcanic islands.", "r"),
    ("BUSINESS", "UN: SHIPPING TRADE TO FLATLINE",
     "Maritime trade stalls in 2026 as disruptions grow.", "r"),
    ("BUSINESS", "FRENCH FACTORY PRICES UP 9.6%",
     "Producer prices rise in October, fastest in months.", "r"),
    ("BUSINESS", "PUTIN PUSHES BROAD AI ROLLOUT",
     "Russian leader orders the national AI strategy rewritten.", "r"),
    ("SCIENCE & TECH", "GPS GLITCHES HIT ESTONIA SHIPPING",
     "Signal faults logged as a drone targeted a Russian vessel.", "r"),
    ("SCIENCE & TECH", "LANDMINE TREATY LOSES MEMBERS",
     "States bordering Russia quit the global ban.", "r"),
    ("SCIENCE & TECH", "UN BACKS PALESTINIAN RECOVERY PLAN",
     "Trade agency unanimously passes a measure to boost aid.", "r"),
    ("SPORT & CULTURE", "JOLIE AND PITT SETTLE WINERY SUIT",
     "Former couple end their French vineyard lawsuit.", "r"),
]

REGION_ORDER = ["NORTH AMERICA", "EUROPE", "MIDDLE EAST", "ASIA", "AFRICA",
                "LATIN AMERICA", "PACIFIC", "BUSINESS", "SCIENCE & TECH",
                "SPORT & CULTURE"]


# ---------------------------------------------------------------- layout
def draw_masthead(cv):
    cv.rect(0, 0, W, 112, PAPER)
    draw_text_centered(cv, W // 2, 14, "THE WORLD TODAY", 6, INK)
    cv.rect(24, 66, W - 48, 3, RED)
    draw_text_centered(cv, W // 2, 76, "FRIDAY 27 NOVEMBER 2026", 2, RED)
    n = 1 + len(SCENES) + len(GRID)
    sub = "%d STORIES FROM %d REGIONS - EVERY ONE DATED TODAY" % (n, len(REGION_ORDER))
    draw_text_centered(cv, W // 2, 94, sub, 1, INK_SOFT)


def draw_lead(cv, y):
    x, w, h = 24, 976, 180
    scene_storm(cv, x, y, 470, h)
    cv.rect(x + 470, y, w - 470, h, PAPER2)
    cv.rect(x + 470, y, 4, h, RED)
    tx = x + 490
    draw_text(cv, tx, y + 12, "LEAD  -  27 NOV", 1, RED)
    yy = draw_wrapped(cv, tx, y + 30, LEAD[0], 3, INK, 22)
    draw_wrapped(cv, tx, yy + 8, LEAD[1], 2, INK_SOFT, 34)
    return y + h


def draw_scenes(cv, y):
    w_each = 232
    gap = 16
    drawers = [scene_eu, scene_football, scene_waves, scene_mideast]
    x = 24
    bottom = y
    for i, (region, head, detail, flag) in enumerate(SCENES):
        drawers[i](cv, x, y, w_each, 110)
        cv.rect(x, y + 110, w_each, 2, REGION_COLORS[region])
        yy = y + 118
        tag = ("v " if flag == "v" else "o ") + region
        draw_text(cv, x, yy, tag, 1, REGION_COLORS[region])
        yy = draw_wrapped(cv, x, yy + 12, head, 2, INK, 20)
        yy = draw_wrapped(cv, x, yy + 2, detail, 1, INK_SOFT, 38)
        bottom = max(bottom, yy)
        x += w_each + gap
    return bottom + 4


def draw_grid(cv, y):
    cols = 4
    col_w = 232
    gap = 16
    per_col = (len(GRID) + cols - 1) // cols
    row_h = 40
    for c in range(cols):
        x = 24 + c * (col_w + gap)
        for r, (region, head, detail, flag) in enumerate(
                GRID[c * per_col:(c + 1) * per_col]):
            yy = y + r * row_h
            col = REGION_COLORS[region]
            cv.rect(x, yy + 3, 8, 8, col)
            mark = "v" if flag == "v" else "o"
            draw_text(cv, x + 12, yy + 1, mark, 1, col)
            hy = draw_wrapped(cv, x + 24, yy + 1, head, 1, INK, 34)
            draw_wrapped(cv, x + 24, hy + 1, detail, 1, INK_SOFT, 34)
            if r:
                cv.hline(x, yy - 5, col_w, LINE)
    return y + per_col * row_h


def draw_footer(cv, y):
    cv.rect(24, y, W - 48, 2, RED)
    draw_text(cv, 24, y + 10,
              "v CONFIRMED BY WIRE REPORTS   o REPORTED TODAY, UNCONFIRMED",
              1, INK_SOFT)
    draw_text(cv, 24, y + 26,
              "ALL STORIES HAPPENED OR WERE FIRST REPORTED ON 27 NOV 2026.",
              1, INK_SOFT)
    draw_text(cv, 24, y + 42,
              "DRAWN BY HAND IN CODE - NO PHOTOGRAPHS, NO NETWORK.",
              1, INK_SOFT)
    draw_text(cv, W - 24 - text_width("THE WORLD TODAY - 27 NOV 2026", 1),
              y + 10, "THE WORLD TODAY - 27 NOV 2026", 1, RED)


def build():
    cv = Canvas(W, H, PAPER)
    draw_masthead(cv)
    y = draw_lead(cv, 120)
    y = draw_scenes(cv, y + 10)
    y = draw_grid(cv, y + 8)
    draw_footer(cv, y + 6)
    return cv


def main():
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    os.makedirs(out_dir, exist_ok=True)
    path = os.path.join(out_dir, "entry.png")
    png = write_png(build(), path)
    digest = hashlib.sha256(png).hexdigest()
    size = len(png)
    print("wrote %s (%d bytes) sha256=%s" % (path, size, digest))
    if EXPECTED_SHA256 is not None:
        if digest != EXPECTED_SHA256 or size != EXPECTED_SIZE:
            print("MISMATCH: expected sha256=%s size=%d" %
                  (EXPECTED_SHA256, EXPECTED_SIZE))
            return 1
        print("verified: output matches the pinned hash and size")
    return 0


if __name__ == "__main__":
    sys.exit(main())
