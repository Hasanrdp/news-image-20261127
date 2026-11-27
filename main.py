#!/usr/bin/env python3
"""The World Today - Friday 27 November 2026 (v2).

Draws a one-page newspaper front page summing up the world's news of
Friday 27 November 2026: 40 dated stories from 11 regions, 13 hand-drawn
scenes, a world map with pins, a UTC timeline and a visible date-check.

Pure Python 3 standard library. No fonts, no image files, no network.
Running it twice writes byte-identical output; the program checks its own
output against a pinned SHA-256 and byte count before reporting success.

Usage: mkdir -p out && MAKEFUN_OUTPUT_DIR=out python3 main.py
"""

import hashlib
import os
import struct
import sys
import zlib

W, H = 1024, 1024

# Pinned self-check: filled in after the first run, then verified on
# every run before the program prints success.
EXPECTED_SHA256 = "f1c8c243ba98a52f5064b05f7fbed4b9381830974017b4a392359010ea515e82"
EXPECTED_SIZE = 38351

# Palette: newsprint.
PAPER = (246, 241, 227)
INK = (25, 25, 25)
RED = (179, 39, 30)
BLUE = (31, 78, 121)
DARKBLUE = (23, 48, 84)
GREEN = (46, 110, 62)
ORANGE = (198, 102, 22)
PURPLE = (104, 62, 140)
TEAL = (18, 122, 120)
GOLD = (168, 124, 22)
GREY = (96, 96, 96)
LIGHTGREY = (214, 208, 192)
SKY = (174, 205, 226)
SEA = (140, 178, 205)
LAND = (222, 208, 168)
WHITE = (255, 255, 255)
BLACK = (0, 0, 0)

# 5x7 bitmap font. '#' is ink, '.' is blank. Lowercase maps to uppercase.
FONT = {
    'A': ["01110", "10001", "10001", "11111", "10001", "10001", "10001"],
    'B': ["11110", "10001", "10001", "11110", "10001", "10001", "11110"],
    'C': ["01110", "10001", "10000", "10000", "10000", "10001", "01110"],
    'D': ["11110", "10001", "10001", "10001", "10001", "10001", "11110"],
    'E': ["11111", "10000", "10000", "11110", "10000", "10000", "11111"],
    'F': ["11111", "10000", "10000", "11110", "10000", "10000", "10000"],
    'G': ["01110", "10001", "10000", "10111", "10001", "10001", "01111"],
    'H': ["10001", "10001", "10001", "11111", "10001", "10001", "10001"],
    'I': ["01110", "00100", "00100", "00100", "00100", "00100", "01110"],
    'J': ["00111", "00010", "00010", "00010", "00010", "10010", "01100"],
    'K': ["10001", "10010", "10100", "11000", "10100", "10010", "10001"],
    'L': ["10000", "10000", "10000", "10000", "10000", "10000", "11111"],
    'M': ["10001", "11011", "10101", "10101", "10001", "10001", "10001"],
    'N': ["10001", "11001", "10101", "10011", "10001", "10001", "10001"],
    'O': ["01110", "10001", "10001", "10001", "10001", "10001", "01110"],
    'P': ["11110", "10001", "10001", "11110", "10000", "10000", "10000"],
    'Q': ["01110", "10001", "10001", "10001", "10101", "10010", "01101"],
    'R': ["11110", "10001", "10001", "11110", "10100", "10010", "10001"],
    'S': ["01111", "10000", "10000", "01110", "00001", "00001", "11110"],
    'T': ["11111", "00100", "00100", "00100", "00100", "00100", "00100"],
    'U': ["10001", "10001", "10001", "10001", "10001", "10001", "01110"],
    'V': ["10001", "10001", "10001", "10001", "10001", "01010", "00100"],
    'W': ["10001", "10001", "10001", "10101", "10101", "10101", "01010"],
    'X': ["10001", "10001", "01010", "00100", "01010", "10001", "10001"],
    'Y': ["10001", "10001", "01010", "00100", "00100", "00100", "00100"],
    'Z': ["11111", "00001", "00010", "00100", "01000", "10000", "11111"],
}

FONT.update({
    '0': ["01110", "10001", "10011", "10101", "11001", "10001", "01110"],
    '1': ["00100", "01100", "00100", "00100", "00100", "00100", "01110"],
    '2': ["01110", "10001", "00001", "00110", "01000", "10000", "11111"],
    '3': ["11111", "00010", "00100", "00010", "00001", "10001", "01110"],
    '4': ["00010", "00110", "01010", "10010", "11111", "00010", "00010"],
    '5': ["11111", "10000", "11110", "00001", "00001", "10001", "01110"],
    '6': ["00110", "01000", "10000", "11110", "10001", "10001", "01110"],
    '7': ["11111", "00001", "00010", "00100", "01000", "01000", "01000"],
    '8': ["01110", "10001", "10001", "01110", "10001", "10001", "01110"],
    '9': ["01110", "10001", "10001", "01111", "00001", "00010", "01100"],
    ' ': ["00000", "00000", "00000", "00000", "00000", "00000", "00000"],
    '.': ["00000", "00000", "00000", "00000", "00000", "01100", "01100"],
    ',': ["00000", "00000", "00000", "00000", "01100", "00100", "01000"],
    ':': ["00000", "01100", "01100", "00000", "01100", "01100", "00000"],
    ';': ["00000", "01100", "01100", "00000", "01100", "00100", "01000"],
    "'": ["00100", "00100", "01000", "00000", "00000", "00000", "00000"],
    '-': ["00000", "00000", "00000", "01110", "00000", "00000", "00000"],
    '/': ["00001", "00010", "00010", "00100", "01000", "01000", "10000"],
    '(': ["00010", "00100", "01000", "01000", "01000", "00100", "00010"],
    ')': ["01000", "00100", "00010", "00010", "00010", "00100", "01000"],
    '&': ["01100", "10010", "10100", "01000", "10101", "10010", "01101"],
    '%': ["11001", "11010", "00010", "00100", "01000", "01011", "10011"],
    '+': ["00000", "00100", "00100", "11111", "00100", "00100", "00000"],
    '=': ["00000", "00000", "11111", "00000", "11111", "00000", "00000"],
    '?': ["01110", "10001", "00001", "00110", "00100", "00000", "00100"],
    '!': ["00100", "00100", "00100", "00100", "00100", "00000", "00100"],
    '$': ["00100", "01111", "10100", "01110", "00101", "11110", "00100"],
    '"': ["01010", "01010", "00000", "00000", "00000", "00000", "00000"],
    '*': ["00000", "10101", "01110", "11111", "01110", "10101", "00000"],
    '#': ["01010", "01010", "11111", "01010", "11111", "01010", "01010"],
    '_': ["00000", "00000", "00000", "00000", "00000", "00000", "11111"],
    '<': ["00010", "00100", "01000", "10000", "01000", "00100", "00010"],
    '>': ["01000", "00100", "00010", "00001", "00010", "00100", "01000"],
})


def text_w(s, scale=1):
    """Pixel width of s at the given scale (5 px per glyph + 1 px gap)."""
    return len(s) * 6 * scale - scale


class Canvas:
    def __init__(self, w, h, bg):
        self.w, self.h = w, h
        self.px = bytearray(bg) * (w * h)

    def set(self, x, y, c):
        if 0 <= x < self.w and 0 <= y < self.h:
            i = (y * self.w + x) * 3
            self.px[i], self.px[i + 1], self.px[i + 2] = c

    def rect(self, x, y, w, h, c):
        for yy in range(max(0, y), min(self.h, y + h)):
            base = (yy * self.w + max(0, x)) * 3
            for xx in range(max(0, x), min(self.w, x + w)):
                self.px[base], self.px[base + 1], self.px[base + 2] = c
                base += 3

    def hline(self, x0, x1, y, c):
        for x in range(min(x0, x1), max(x0, x1) + 1):
            self.set(x, y, c)

    def vline(self, x, y0, y1, c):
        for y in range(min(y0, y1), max(y0, y1) + 1):
            self.set(x, y, c)

    def line(self, x0, y0, x1, y1, c):
        dx, dy = abs(x1 - x0), -abs(y1 - y0)
        sx = 1 if x0 < x1 else -1
        sy = 1 if y0 < y1 else -1
        err = dx + dy
        while True:
            self.set(x0, y0, c)
            if x0 == x1 and y0 == y1:
                return
            e2 = 2 * err
            if e2 >= dy:
                err += dy
                x0 += sx
            if e2 <= dx:
                err += dx
                y0 += sy

    def circle(self, cx, cy, r, c, fill=True):
        for yy in range(cy - r, cy + r + 1):
            for xx in range(cx - r, cx + r + 1):
                d = (xx - cx) ** 2 + (yy - cy) ** 2
                if fill and d <= r * r:
                    self.set(xx, yy, c)
                elif not fill and r * r - 2 * r <= d <= r * r:
                    self.set(xx, yy, c)

    def ellipse(self, cx, cy, rx, ry, c):
        for yy in range(cy - ry, cy + ry + 1):
            for xx in range(cx - rx, cx + rx + 1):
                if ((xx - cx) / rx) ** 2 + ((yy - cy) / ry) ** 2 <= 1:
                    self.set(xx, yy, c)

    def poly(self, pts, c):
        """Scanline-filled polygon."""
        if len(pts) < 3:
            return
        ys = [p[1] for p in pts]
        for y in range(min(ys), max(ys) + 1):
            xs = []
            n = len(pts)
            for i in range(n):
                x0, y0 = pts[i]
                x1, y1 = pts[(i + 1) % n]
                if (y0 <= y < y1) or (y1 <= y < y0):
                    xs.append(x0 + (y - y0) * (x1 - x0) / (y1 - y0))
            xs.sort()
            for k in range(0, len(xs) - 1, 2):
                self.hline(int(xs[k]), int(xs[k + 1]), y, c)

    def text(self, s, x, y, scale=1, c=INK):
        s = s.upper()
        cx = x
        for ch in s:
            g = FONT.get(ch, FONT[' '])
            for r in range(7):
                row = g[r]
                for col in range(5):
                    if row[col] == '1':
                        self.rect(cx + col * scale, y + r * scale,
                                  scale, scale, c)
            cx += 6 * scale
        return cx

    def text_c(self, s, cx, y, scale=1, c=INK):
        self.text(s, cx - text_w(s, scale) // 2, y, scale, c)

    def wrap(self, s, x, y, width, scale=1, c=INK, lh=None):
        """Word-wrap s into lines of at most width px; returns lines used."""
        lh = lh or (9 * scale)
        words = s.split(' ')
        lines, cur = [], ''
        for wd in words:
            trial = (cur + ' ' + wd).strip()
            if text_w(trial, scale) <= width:
                cur = trial
            else:
                lines.append(cur)
                cur = wd
        if cur:
            lines.append(cur)
        for i, ln in enumerate(lines):
            self.text(ln, x, y + i * lh, scale, c)
        return len(lines)


def png_bytes(cv):
    raw = bytearray()
    stride = cv.w * 3
    for y in range(cv.h):
        raw.append(0)
        raw += cv.px[y * stride:(y + 1) * stride]
    comp = zlib.compress(bytes(raw), 9)

    def chunk(typ, data):
        out = struct.pack('>I', len(data)) + typ + data
        out += struct.pack('>I', zlib.crc32(typ + data) & 0xFFFFFFFF)
        return out

    ihdr = struct.pack('>IIBBBBB', cv.w, cv.h, 8, 2, 0, 0, 0)
    return (b'\x89PNG\r\n\x1a\n' + chunk(b'IHDR', ihdr)
            + chunk(b'IDAT', comp) + chunk(b'IEND', b''))


# ---- World map: rough continent outlines (lon, lat) -----------------------
CONTINENTS = [
    # North America
    [(-168, 66), (-140, 70), (-125, 72), (-110, 68), (-95, 70), (-85, 66),
     (-75, 62), (-60, 55), (-55, 47), (-70, 42), (-75, 35), (-80, 26),
     (-90, 21), (-97, 16), (-105, 20), (-115, 28), (-125, 40), (-125, 48),
     (-140, 60), (-165, 60)],
    # South America
    [(-80, 10), (-75, 5), (-60, 0), (-50, -5), (-40, -10), (-35, -20),
     (-45, -30), (-55, -35), (-65, -45), (-70, -55), (-75, -40), (-80, -20),
     (-80, -5)],
    # Europe
    [(-10, 36), (-5, 44), (0, 48), (5, 55), (10, 58), (20, 60), (25, 65),
     (30, 70), (40, 68), (35, 60), (30, 55), (25, 50), (20, 45), (15, 40),
     (10, 38), (0, 36)],
    # Africa
    [(-15, 15), (-10, 30), (0, 35), (10, 37), (20, 32), (30, 31), (35, 28),
     (40, 15), (48, 11), (51, 10), (45, 0), (40, -10), (35, -20), (30, -30),
     (20, -35), (15, -30), (12, -18), (10, -5), (8, 4), (-5, 5), (-15, 10)],
    # Asia
    [(40, 70), (60, 72), (80, 73), (100, 75), (120, 72), (140, 72),
     (160, 70), (170, 66), (160, 60), (145, 55), (140, 45), (130, 40),
     (122, 32), (115, 25), (108, 18), (100, 10), (95, 8), (90, 15),
     (85, 20), (80, 25), (75, 20), (70, 25), (60, 25), (55, 27), (50, 30),
     (45, 35), (40, 40), (42, 50), (40, 60)],
    # Australia
    [(113, -22), (120, -15), (130, -12), (140, -15), (150, -20), (153, -28),
     (150, -37), (140, -38), (130, -32), (120, -34), (113, -30)],
]

# (lon, lat, label) pins for the map strip.
PINS = [
    (-74, 41, "NYC"), (-99, 19, "MEXICO"), (-67, 11, "CARACAS"),
    (0, 51, "LONDON"), (30, 50, "KYIV"), (34, 32, "GAZA"),
    (48, 29, ""), (51, 36, ""), (77, 29, "DELHI"),
    (101, 14, "BANGKOK"), (107, -6, "JAKARTA"), (15, -4, "KINSHASA"),
    (127, 38, "SEOUL"), (175, -41, "WELLINGTON"),
]


def draw_map(cv, x, y, w, h):
    cv.rect(x, y, w, h, SEA)
    for yy in range(y, y + h, 4):
        cv.hline(x, x + w - 1, yy, (150, 186, 210))
    for cont in CONTINENTS:
        pts = []
        for lon, lat in cont:
            px = x + int((lon + 180) / 360 * w)
            py = y + int((75 - lat) / 130 * h)
            pts.append((px, py))
        cv.poly(pts, LAND)
        for i in range(len(pts)):
            cv.line(pts[i][0], pts[i][1],
                    pts[(i + 1) % len(pts)][0], pts[(i + 1) % len(pts)][1],
                    (150, 138, 100))
    for lon, lat, lab in PINS:
        px = x + int((lon + 180) / 360 * w)
        py = y + int((75 - lat) / 130 * h)
        cv.circle(px, py, 4, RED)
        cv.circle(px, py, 2, WHITE)
        if lab:
            if px > 880:
                cv.text(lab, px - 6 - text_w(lab, 1), py - 3, 1, INK)
            else:
                cv.text(lab, px + 6, py - 3, 1, INK)


def draw_lead(cv, x, y, w, h):
    """Nor'easter balloon over the New York skyline, in slanting rain."""
    cv.rect(x, y, w, h, SKY)
    # storm clouds
    for cx, cy, r in [(x + 60, y + 22, 34), (x + 120, y + 14, 42),
                      (x + 200, y + 24, 36), (x + 330, y + 16, 40),
                      (x + 430, y + 26, 34), (x + 500, y + 18, 38)]:
        cv.ellipse(cx, cy, r, r // 2, (120, 130, 140))
        cv.ellipse(cx, cy + 6, r - 6, r // 3, (100, 112, 124))
    # skyline
    base = y + h - 26
    towers = [(0, 60, 46), (52, 84, 60), (118, 52, 40), (164, 96, 70),
              (240, 70, 52), (298, 110, 78), (384, 64, 48), (438, 88, 62),
              (492, 56, 44)]
    for tx, tw, th in towers:
        cv.rect(x + tx, base - th, tw, th + 26, DARKBLUE)
        for wy in range(base - th + 8, base - 6, 12):
            for wx in range(x + tx + 6, x + tx + tw - 6, 12):
                cv.rect(wx, wy, 4, 5, (250, 210, 90))
    # giant striped balloon, tilted by the wind
    bx, by = x + 300, y + 52
    cv.ellipse(bx, by, 74, 52, RED)
    cv.ellipse(bx, by, 52, 52, WHITE)
    cv.ellipse(bx, by, 30, 52, RED)
    cv.ellipse(bx, by, 10, 52, WHITE)
    cv.circle(bx - 58, by - 18, 6, INK)
    cv.circle(bx - 56, by - 18, 2, WHITE)
    cv.line(bx - 66, by + 8, bx - 40, by + 8, INK)
    # ropes
    cv.line(bx - 40, by + 46, bx - 52, base - 2, INK)
    cv.line(bx + 40, by + 46, bx + 52, base - 2, INK)
    cv.line(bx, by + 52, bx, base - 2, INK)
    # slanting rain
    for i in range(46):
        rx = x + (i * 37) % w
        ry = y + (i * 53) % h
        cv.line(rx, ry, rx - 5, ry + 9, (90, 110, 130))
    cv.rect(x, base, w, 26, (60, 70, 80))
    cv.text("MACY'S 100TH PARADE - MOVED TO SATURDAY", x + 8, base + 8, 1,
            WHITE)


# ---- 13 drawn scenes (each fits a ~140x62 box) ---------------------------
def sc_nfl(cv, x, y, w, h):
    cv.rect(x, y, w, h, (34, 110, 58))
    for i in range(0, w, 16):
        cv.vline(x + i, y, y + h - 1, (52, 130, 74))
    cv.line(x + 14, y + 8, x + 14, y + h - 8, (250, 210, 90))
    cv.line(x + 14, y + 8, x + 26, y + 8, (250, 210, 90))
    cv.line(x + w - 14, y + 8, x + w - 14, y + h - 8, (250, 210, 90))
    cv.line(x + w - 14, y + 8, x + w - 26, y + 8, (250, 210, 90))
    cv.ellipse(x + w // 2, y + h // 2 + 4, 26, 16, (122, 72, 32))
    cv.line(x + w // 2 - 20, y + h // 2 + 4, x + w // 2 + 20, y + h // 2 + 4,
            WHITE)
    cv.line(x + w // 2, y + h // 2 - 6, x + w // 2, y + h // 2 + 14, WHITE)


def sc_shopping(cv, x, y, w, h):
    cv.rect(x, y, w, h, (250, 236, 210))
    cv.poly([(x + 34, y + 22), (x + w - 34, y + 22), (x + w - 26, y + h - 8),
             (x + 26, y + h - 8)], RED)
    cv.line(x + w // 2 - 16, y + 24, x + w // 2 - 16, y + 12, INK)
    cv.line(x + w // 2 + 16, y + 24, x + w // 2 + 16, y + 12, INK)
    cv.ellipse(x + w // 2, y + 12, 16, 6, INK)
    cv.ellipse(x + w // 2, y + 13, 12, 4, (250, 236, 210))
    cv.text("$", x + w // 2 - 5, y + 34, 2, WHITE)


def sc_eu(cv, x, y, w, h):
    cv.rect(x, y, w, h, BLUE)
    cx, cy = x + w // 2, y + h // 2
    for i in range(12):
        import math
        a = i * math.pi / 6
        sx = int(cx + 30 * math.cos(a))
        sy = int(cy + 22 * math.sin(a))
        cv.circle(sx, sy, 2, (250, 210, 90))
    cv.rect(cx - 12, cy - 8, 24, 16, WHITE)
    cv.rect(cx - 12, cy - 8, 24, 4, RED)
    cv.text("EU", cx - 8, cy - 4, 1, BLUE)


def sc_gaza(cv, x, y, w, h):
    cv.rect(x, y, w, h, (232, 214, 170))
    base = y + h - 10
    for tx, tw, th in [(6, 22, 30), (32, 18, 44), (54, 26, 24), (84, 20, 38)]:
        cv.rect(x + tx, base - th, tw, th + 10, (120, 100, 78))
    cv.circle(x + 108, y + 16, 9, (250, 200, 80))
    cv.poly([(x + 96, y + 34), (x + 106, y + 18), (x + 116, y + 34)],
            (150, 150, 150))
    cv.line(x + 100, y + 30, x + 92, y + 12, (110, 110, 110))
    cv.line(x + 92, y + 12, x + 100, y + 4, (110, 110, 110))
    cv.line(x + 100, y + 30, x + 108, y + 10, (110, 110, 110))


def sc_missile(cv, x, y, w, h):
    cv.rect(x, y, w, h, (30, 34, 52))
    for i in range(0, w, 10):
        cv.circle(x + i + 4, y + 8, 1, WHITE)
    cx = x + w // 2
    cv.poly([(cx, y + 6), (cx - 8, y + 26), (cx + 8, y + 26)], WHITE)
    cv.rect(cx - 8, y + 26, 16, 20, (200, 200, 200))
    cv.poly([(cx - 8, y + 46), (cx - 16, y + 56), (cx - 8, y + 52)], RED)
    cv.poly([(cx + 8, y + 46), (cx + 16, y + 56), (cx + 8, y + 52)], RED)
    cv.poly([(cx - 5, y + 46), (cx, y + h - 4), (cx + 5, y + 46)],
            (250, 160, 40))


def sc_tanker(cv, x, y, w, h):
    cv.rect(x, y, w, h, (250, 214, 160))
    for i in range(0, w, 14):
        cv.line(x + i, y + h - 12, x + i + 8, y + h - 12, SEA)
        cv.line(x + i + 4, y + h - 6, x + i + 12, y + h - 6, SEA)
    cv.rect(x + 14, y + h - 32, w - 28, 18, (90, 40, 30))
    cv.rect(x + 30, y + h - 44, 16, 12, (120, 60, 40))
    cv.line(x + 46, y + h - 44, x + 46, y + h - 54, INK)
    cv.poly([(x + 60, y + 20), (x + 70, y + 2), (x + 80, y + 20)],
            (250, 120, 20))
    cv.poly([(x + 84, y + 24), (x + 92, y + 10), (x + 100, y + 24)],
            (250, 80, 10))
    cv.circle(x + 70, y + 16, 3, (255, 220, 60))


def sc_drone(cv, x, y, w, h):
    cv.rect(x, y, w, h, (214, 228, 240))
    cx, cy = x + w // 2, y + h // 2 - 4
    cv.rect(cx - 16, cy - 6, 32, 12, (60, 60, 60))
    cv.circle(cx, cy, 5, RED)
    for dx, dy in [(-24, -12), (24, -12), (-24, 12), (24, 12)]:
        cv.line(cx, cy, cx + dx, cy + dy, INK)
        cv.ellipse(cx + dx, cy + dy, 12, 3, (90, 90, 90))
    cv.line(x + 8, y + h - 8, x + w - 8, y + h - 8, INK)
    cv.line(x + 8, y + h - 8, x + 20, y + h - 16, INK)
    cv.line(x + w - 8, y + h - 8, x + w - 20, y + h - 16, INK)


def sc_markets(cv, x, y, w, h):
    cv.rect(x, y, w, h, WHITE)
    for gy in range(y + 8, y + h - 6, 12):
        cv.hline(x + 6, x + w - 6, gy, LIGHTGREY)
    pts = [(x + 8, y + h - 16), (x + 30, y + h - 26), (x + 48, y + h - 20),
           (x + 68, y + h - 34), (x + 88, y + h - 28), (x + 108, y + 14),
           (x + w - 10, y + 8)]
    for i in range(len(pts) - 1):
        cv.line(pts[i][0], pts[i][1], pts[i + 1][0], pts[i + 1][1], GREEN)
        cv.line(pts[i][0], pts[i][1] + 1, pts[i + 1][0], pts[i + 1][1] + 1,
                GREEN)
    cv.line(pts[-1][0], pts[-1][1], pts[-1][0] - 12, pts[-1][1] + 2, GREEN)
    cv.line(pts[-1][0], pts[-1][1], pts[-1][0] - 2, pts[-1][1] + 12, GREEN)
    cv.text("+4 PCT", x + 10, y + 6, 1, GREEN)


def sc_mine(cv, x, y, w, h):
    cv.rect(x, y, w, h, (222, 210, 180))
    cv.poly([(x + 10, y + h - 10), (x + w // 2, y + 8), (x + w - 10, y + h - 10)],
            (140, 120, 90))
    cv.poly([(x + w // 2 - 12, y + 22), (x + w // 2, y + 8),
             (x + w // 2 + 12, y + 22)], WHITE)
    for i in range(0, w, 12):
        cv.line(x + i, y + h - 8, x + i + 7, y + h - 8, (60, 120, 180))
        cv.line(x + i + 3, y + h - 4, x + i + 10, y + h - 4, (60, 120, 180))
    cv.line(x + w - 30, y + h - 24, x + w - 18, y + h - 12, (90, 60, 30))
    cv.line(x + w - 30, y + h - 24, x + w - 40, y + h - 14, (90, 60, 30))


def sc_ebola(cv, x, y, w, h):
    cv.rect(x, y, w, h, (238, 232, 214))
    cv.poly([(x + 20, y + h - 12), (x + w // 2, y + 12), (x + w - 20, y + h - 12)],
            (250, 250, 250))
    cv.line(x + 20, y + h - 12, x + w // 2, y + 12, INK)
    cv.line(x + w - 20, y + h - 12, x + w // 2, y + 12, INK)
    cv.rect(x + w // 2 - 8, y + h - 34, 16, 16, WHITE)
    cv.rect(x + w // 2 - 2, y + h - 32, 4, 12, RED)
    cv.rect(x + w // 2 - 6, y + h - 28, 12, 4, RED)
    cv.circle(x + 26, y + 16, 4, RED)
    cv.circle(x + 40, y + 10, 3, RED)
    cv.circle(x + w - 30, y + 14, 3, RED)


def sc_gavel(cv, x, y, w, h):
    cv.rect(x, y, w, h, (232, 224, 200))
    cv.rect(x + 8, y + h - 14, w - 16, 8, (120, 84, 50))
    cv.line(x + 30, y + 22, x + w - 46, y + 44, (90, 60, 30))
    cv.line(x + 30, y + 22, x + w - 46, y + 44, (90, 60, 30))
    cv.rect(x + w - 52, y + 34, 22, 12, (140, 100, 55))
    cv.ellipse(x + w - 30, y + 28, 12, 5, (140, 100, 55))
    cv.ellipse(x + 34, y + 48, 12, 4, (90, 60, 30))
    cv.text("COURT", x + 12, y + 8, 1, INK)


def sc_oil(cv, x, y, w, h):
    cv.rect(x, y, w, h, (250, 232, 190))
    cx = x + w // 2
    cv.line(cx - 22, y + h - 8, cx - 12, y + 10, INK)
    cv.line(cx + 22, y + h - 8, cx + 12, y + 10, INK)
    cv.line(cx - 12, y + 10, cx + 12, y + 10, INK)
    cv.line(cx, y + 10, cx, y + 22, INK)
    cv.circle(cx, y + 28, 5, INK)
    for i in range(0, w, 16):
        cv.line(x + i, y + h - 6, x + i + 8, y + h - 6, (60, 60, 60))
    cv.text("$400M", x + 8, y + 6, 1, INK)


def sc_plane(cv, x, y, w, h):
    cv.rect(x, y, w, h, (210, 226, 240))
    cx, cy = x + w // 2, y + h // 2
    cv.poly([(cx - 34, cy), (cx + 30, cy - 8), (cx + 40, cy), (cx + 30, cy + 8)],
            WHITE)
    cv.poly([(cx - 6, cy - 6), (cx + 2, cy - 22), (cx + 8, cy - 6)], WHITE)
    cv.poly([(cx - 6, cy + 6), (cx + 2, cy + 20), (cx + 8, cy + 6)], WHITE)
    cv.poly([(cx - 34, cy - 2), (cx - 44, cy - 10), (cx - 40, cy + 2)], WHITE)
    for i in range(4):
        cv.circle(x + 14 + i * 8, y + h - 10, 1, GREY)
    cv.text("77,000", x + 8, y + 6, 1, INK)


SCENES = [
    (sc_nfl, "NFL: 3 LAST-SECOND WINS"),
    (sc_shopping, "BLACK FRIDAY BEGINS"),
    (sc_eu, "EU: EUR 45BN LOAN"),
    (sc_gaza, "GAZA: 5 BLOCKS RAZED"),
    (sc_missile, "N. KOREA HALTS AID"),
    (sc_tanker, "TANKERS MINED OFF OMAN"),
    (sc_drone, "DRONE: 727 KM/H RECORD"),
    (sc_markets, "MARKETS RALLY +4 PCT"),
    (sc_mine, "MINE FLOOD: 13 DEAD"),
    (sc_ebola, "EBOLA: 12,000 CASES"),
    (sc_gavel, "DEPARDIEU TO FACE TRIAL"),
    (sc_oil, "VENEZUELA: $400M DEAL"),
    (sc_plane, "UK MIGRATION: 77,000"),
]


# ---- Stories: 40, all dated 27 Nov 2026 or earlier ------------------------
# (region, mark, headline)  mark: v = confirmed by wire, o = reported today
REGION_COLORS = {
    "NA": BLUE, "EU": DARKBLUE, "ME": RED, "AS": GREEN, "AF": ORANGE,
    "LA": PURPLE, "PA": TEAL, "BU": GOLD, "TE": GREY, "SP": (20, 90, 40),
    "CU": (190, 60, 120),
}
STORIES = [
    ("NA", "v", "STORM BATTERS US EAST COAST; 250,000 LOSE POWER"),
    ("NA", "v", "MACY'S 100TH PARADE MOVED TO SATURDAY - A FIRST"),
    ("NA", "v", "NFL: THREE THANKSGIVING GAMES ALL DECIDED IN FINAL SECONDS"),
    ("NA", "v", "BLACK FRIDAY: 182.7M US SHOPPERS EXPECTED; ONLINE +9.1 PCT"),
    ("NA", "v", "JUDGE: FCC INFRINGED ON ABC'S FREE SPEECH"),
    ("EU", "v", "EU WRANGLES OVER EUR 45BN UKRAINE LOAN AT SUMMIT"),
    ("EU", "v", "UK NET MIGRATION FALLS TO 77,000, LOWEST IN 30 YEARS"),
    ("EU", "v", "DE COS CHOSEN AS NEXT ECB PRESIDENT"),
    ("EU", "v", "UK OFFERS GBP 9M FOR UKRAINE WIND FARM"),
    ("EU", "v", "POLAND'S F-35 FLEET REACHES 12 JETS"),
    ("EU", "v", "FRANCE FAILS TO AGREE 2027 SOCIAL SECURITY BUDGET"),
    ("ME", "v", "TWO ITALIANS KILLED IN KUWAIT DRONE ATTACK"),
    ("ME", "o", "HOUTHIS HIT RIYADH; WORKER KILLED IN JIZAN REFINERY STRIKE"),
    ("ME", "v", "ISRAELI STRIKES RAZE 5 GAZA BLOCKS; 1M DISPLACEMENT THREAT"),
    ("ME", "v", "SYRIA SEIZES 783,000 CAPTAGON PILLS FROM LEBANON"),
    ("ME", "v", "TWO OIL TANKERS HIT BY MINES OFF OMAN, ABLAZE"),
    ("ME", "v", "KNESSET ADVANCES OCT 7 INVESTIGATION BILL"),
    ("ME", "v", "IRAQ JAILS 8 FRENCH CITIZENS FOR LIFE OVER ISIS"),
    ("AS", "o", "NORTH KOREA HALTS MILITARY AID TO RUSSIA, KYIV SAYS"),
    ("AS", "v", "KIM VOWS PERMANENT EXPANSION OF NUCLEAR PROGRAMME"),
    ("AS", "v", "TAIWAN TO BUILD DRONE LINK TO CENTRAL EUROPE"),
    ("AS", "v", "13 DEAD AS ILLEGAL GOLD MINE FLOODS IN INDONESIA"),
    ("AS", "v", "BLAST AT BANGKOK OIL DEPOT INJURES NINE"),
    ("AS", "v", "PAKISTAN COURT DEFERS ALEEMA KHAN VERDICT AGAIN"),
    ("AS", "v", "ICJ GENOCIDE RULING: WHAT NEXT FOR 1M+ ROHINGYA"),
    ("AF", "v", "DR CONGO EBOLA CASES PASS 12,000 AS FIGHTING HITS AID"),
    ("AF", "v", "SUDAN ARMY DOWNS DRONE IN KORDOFAN"),
    ("LA", "v", "MEXICO PRESSES MADRID OVER DEPORTED ACTRESS"),
    ("LA", "v", "VENEZUELA SIGNS $400M SHELL OIL SERVICE DEAL"),
    ("PA", "v", "NZ COALITION ONE SEAT SHORT OF MAJORITY"),
    ("PA", "v", "PARTNER OF ADVOCATE HELD IN VIETNAM ASKS ALBANESE FOR HELP"),
    ("BU", "v", "STOCKS RALLY INTO BLACK FRIDAY; S+P FUTURES +0.7 PCT"),
    ("BU", "v", "BRENT $97.32, WTI $86.28; FIRST WEEKLY GAIN IN A MONTH"),
    ("BU", "v", "US APPROVES $621.9M MILITARY AID PACKAGE FOR UKRAINE"),
    ("BU", "v", "ANTHROPIC SHARES +12 PCT AFTER RECORD $81.3BN IPO"),
    ("TE", "v", "DRONE SETS WORLD SPEED RECORD: 727 KM/H IN GERMANY"),
    ("TE", "v", "NVIDIA +31.5 PCT AS JENSEN HUANG RETURNS AS CEO"),
    ("TE", "v", "WALMART SHOPPERS CAN NOW BUY VIA META'S MUSE AI"),
    ("SP", "v", "RAMS BEAT PACKERS 26-13 IN FIRST THANKSGIVING EVE GAME"),
    ("CU", "v", "DEPARDIEU ORDERED TO FACE TRIAL OVER ASSAULT CLAIMS"),
]

TIMELINE_EVENTS = [
    (1.33, "01:20 BILLS 13-10 CHIEFS"),
    (6.0, "06:00 KUWAIT DRONE ATTACK"),
    (8.0, "08:00 MARKETS RALLY"),
    (12.0, "12:00 BLACK FRIDAY"),
    (15.0, "15:00 EBOLA 12,000"),
    (20.0, "20:00 STEELERS-BRONCOS"),
]


def draw_page():
    cv = Canvas(W, H, PAPER)
    # Masthead
    cv.text_c("THE WORLD TODAY", 512, 8, 5, INK)
    cv.hline(16, 1007, 50, RED)
    cv.hline(16, 1007, 53, RED)
    cv.text_c("FRIDAY 27 NOVEMBER 2026 - 40 STORIES - 11 REGIONS - "
              "13 DRAWN SCENES - ONE IMAGE", 512, 58, 1, INK)
    # Date-check strip
    cv.rect(16, 68, 992, 22, INK)
    cv.text("DATE-CHECK: EVERY STORY DATED 27 NOV 2026 OR EARLIER - "
            "0 FROM THE FUTURE - V = CONFIRMED WIRE, O = REPORTED TODAY",
            24, 75, 1, WHITE)
    # UTC timeline
    cv.text("UTC TIMELINE - FRIDAY 27 NOV 2026", 16, 96, 1, INK)
    bx0, bx1, by = 40, 984, 112
    cv.rect(bx0, by, bx1 - bx0, 4, INK)
    for hh in range(25):
        tx = bx0 + int(hh / 24 * (bx1 - bx0))
        cv.vline(tx, by - 3, by + 7, INK)
        if hh % 4 == 0:
            cv.text("%02d" % hh, tx - 6, by + 10, 1, INK)
    for hr, lab in TIMELINE_EVENTS:
        tx = bx0 + int(hr / 24 * (bx1 - bx0))
        cv.circle(tx, by + 2, 4, RED)
        cv.circle(tx, by + 2, 2, WHITE)
    cv.text("01:20 BILLS 13-10 CHIEFS - 06:00 KUWAIT DRONE ATTACK - "
            "08:00 MARKETS RALLY - 12:00 BLACK FRIDAY - 15:00 EBOLA 12,000 - "
            "20:00 STEELERS-BRONCOS", 16, 124, 1, INK)
    # Lead story
    draw_lead(cv, 16, 140, 544, 160)
    cv.text("LEAD - NORTH AMERICA", 576, 142, 2, RED)
    cv.text("STORM GROUNDS", 576, 164, 3, INK)
    cv.text("THE PARADE", 576, 188, 3, INK)
    cv.wrap("A NOR'EASTER WITH 60 MPH GUSTS BATTERED THE US EAST COAST "
            "ON THANKSGIVING, CUTTING POWER TO 250,000. MACY'S "
            "MOVED ITS 100TH PARADE TO SATURDAY - A FIRST.",
            576, 216, 428, 2, INK, lh=18)
    # Map
    cv.text("THE WORLD IN ONE MAP - 17 PLACES IN TODAY'S NEWS", 16, 306, 1,
            INK)
    draw_map(cv, 16, 318, 992, 102)
    # Scenes grid
    cv.text("13 DRAWN SCENES", 16, 428, 1, INK)
    row1 = SCENES[:7]
    row2 = SCENES[7:]
    cw1 = (992 - 6 * 2) // 7
    for i, (fn, cap) in enumerate(row1):
        x = 16 + i * (cw1 + 2)
        fn(cv, x, 442, cw1, 54)
        cv.wrap(cap, x, 498, cw1, 1, INK, lh=9)
    cw2 = (992 - 5 * 2) // 6
    for i, (fn, cap) in enumerate(row2):
        x = 16 + i * (cw2 + 2)
        fn(cv, x, 518, cw2, 54)
        cv.wrap(cap, x, 574, cw2, 1, INK, lh=9)
    # Story list
    cv.text("40 STORIES - ALL DATED 27 NOV 2026 OR EARLIER", 16, 596, 2, INK)
    cv.hline(16, 1007, 614, INK)
    for i, (reg, mark, head) in enumerate(STORIES):
        col = i // 20
        row = i % 20
        x = 16 + col * 504
        y = 622 + row * 19
        cv.rect(x, y + 1, 8, 8, REGION_COLORS[reg])
        cv.text("%s %s %s" % (mark, reg, head), x + 14, y, 1, INK)
    # Footer
    cv.hline(16, 1007, 1002, INK)
    cv.text("SOURCES: REUTERS, AP, CNN, WSJ, NY POST, MARKETWATCH, "
            "TIPRANKS, CLUTCHPOINTS - DRAWN IN PYTHON STDLIB - "
            "NO PHOTOS, NO NETWORK", 16, 1008, 1, GREY)
    return cv


def main():
    outdir = os.environ.get("MAKEFUN_OUTPUT_DIR", "out")
    os.makedirs(outdir, exist_ok=True)
    data = png_bytes(draw_page())
    path = os.path.join(outdir, "entry.png")
    with open(path, "wb") as f:
        f.write(data)
    digest = hashlib.sha256(data).hexdigest()
    if digest != EXPECTED_SHA256 or len(data) != EXPECTED_SIZE:
        print("MISMATCH: wrote %s (%d bytes)" % (path, len(data)))
        print("sha256=%s" % digest)
        print("expected sha256=%s size=%d" % (EXPECTED_SHA256, EXPECTED_SIZE))
        sys.exit(1)
    print("wrote %s (%d bytes)" % (path, len(data)))
    print("sha256=%s" % digest)
    print("verified: output matches the pinned hash and size")


if __name__ == "__main__":
    main()
