#!/usr/bin/env python3
"""Deny Everything: The Cat on the Keyboard.

Pure-stdlib program that draws one 1024x1024 PNG: a big orange cat sitting
on a keyboard, caught mid-crime. The cat raises one paw in denial and
insists "I WAS ASLEEP." while the evidence collapses around it:

  * the glowing screen reads "EMAIL SENT 03:47 AM" over two huge lines
    of keyboard gibberish (ASDFGHJKL;;;; / QWERTYUIOP!!!!),
  * a red "SENT TO BOSS" stamp sits on the message,
  * paw prints trail across the desk to the keyboard,
  * the cat's other paw is still planted on the yellow ENTER key,
  * and the twist: its tail is pressing ENTER again, under a
    "SENT AGAIN!" burst, with keycaps flying off the board.

Everything is drawn with a small original rasterizer (rectangles,
ellipses, polygons, thick lines and a hand-built 5x7 bitmap font) at
2x supersampling, then box-downsampled and encoded as a PNG with zlib.
No randomness, no network, no third-party code: the output is
byte-identical on every run. The program self-checks the finished PNG
(signature, dimensions, size cap, and that the cat, the screen text
and the ENTER key actually rendered) and prints PASS lines.
"""

import hashlib
import math
import os
import struct
import sys
import zlib

OUT_W = 1024
OUT_H = 1024
SS = 2  # supersampling factor
W = OUT_W * SS
H = OUT_H * SS
MAX_BYTES = 1_048_576

# ---------------------------------------------------------------- palette
WALL_TOP = (24, 34, 52)
WALL_BOT = (38, 52, 74)
FRAME = (13, 18, 28)
SCREEN = (232, 247, 255)
TEAL = (13, 124, 134)
INK = (18, 44, 66)
GREY_INK = (96, 120, 140)
RED = (214, 64, 64)
DESK = (124, 79, 42)
DESK_LIGHT = (150, 104, 60)
DESK_DARK = (96, 60, 31)
KB_BASE = (35, 38, 45)
KB_EDGE = (58, 63, 74)
KEY = (232, 234, 240)
KEY_SHADE = (196, 202, 216)
ENTER_YEL = (255, 201, 60)
CAT = (246, 160, 60)
CAT_DARK = (217, 123, 38)
CAT_LINE = (146, 84, 30)
CREAM = (255, 241, 214)
PINK = (244, 154, 193)
PINK_DARK = (232, 110, 160)
WHITE = (255, 255, 255)
BLACK = (20, 20, 24)
YELLOW = (255, 214, 64)
PRINT_COL = (70, 44, 22)

# ------------------------------------------------------------------- font
# Original 5x7 bitmap glyphs, one string per row, '#' = ink.
FONT = {
    "A": ("01110", "10001", "10001", "11111", "10001", "10001", "10001"),
    "B": ("11110", "10001", "10001", "11110", "10001", "10001", "11110"),
    "C": ("01110", "10001", "10000", "10000", "10000", "10001", "01110"),
    "D": ("11100", "10010", "10001", "10001", "10001", "10010", "11100"),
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
    "W": ("10001", "10001", "10001", "10101", "10101", "10101", "01010"),
    "X": ("10001", "01010", "00100", "00100", "00100", "01010", "10001"),
    "Y": ("10001", "01010", "00100", "00100", "00100", "00100", "00100"),
    "Z": ("11111", "00001", "00010", "00100", "01000", "10000", "11111"),
    "0": ("01110", "10001", "10011", "10101", "11001", "10001", "01110"),
    "1": ("00100", "01100", "00100", "00100", "00100", "00100", "01110"),
    "2": ("01110", "10001", "00001", "00010", "00100", "01000", "11111"),
    "3": ("11111", "00010", "00100", "00010", "00001", "10001", "01110"),
    "4": ("00010", "00110", "01010", "10010", "11111", "00010", "00010"),
    "5": ("11111", "10000", "11110", "00001", "00001", "10001", "01110"),
    "6": ("00110", "01000", "10000", "11110", "10001", "10001", "01110"),
    "7": ("11111", "00001", "00010", "00100", "01000", "01000", "01000"),
    "8": ("01110", "10001", "10001", "01110", "10001", "10001", "01110"),
    "9": ("01110", "10001", "10001", "01111", "00001", "00010", "01100"),
    ":": ("00000", "00100", "00100", "00000", "00100", "00100", "00000"),
    ";": ("00000", "00100", "00100", "00000", "00100", "00100", "01000"),
    ".": ("00000", "00000", "00000", "00000", "00000", "00110", "00110"),
    "!": ("00100", "00100", "00100", "00100", "00100", "00000", "00100"),
    "-": ("00000", "00000", "00000", "01110", "00000", "00000", "00000"),
    " ": ("00000", "00000", "00000", "00000", "00000", "00000", "00000"),
}


# ------------------------------------------------------------- rasterizer
class Canvas:
    def __init__(self):
        self.rows = [bytearray(W * 3) for _ in range(H)]

    def span(self, y, x0, x1, color):
        if y < 0 or y >= H:
            return
        if x0 < 0:
            x0 = 0
        if x1 > W:
            x1 = W
        if x1 <= x0:
            return
        self.rows[y][x0 * 3:x1 * 3] = bytes(color) * (x1 - x0)

    def rect(self, x, y, w, h, color):
        x, y, w, h = x * SS, y * SS, w * SS, h * SS
        for yy in range(y, y + h):
            self.span(yy, x, x + w, color)

    def ellipse(self, cx, cy, rx, ry, color):
        cx, cy, rx, ry = cx * SS, cy * SS, rx * SS, ry * SS
        if rx <= 0 or ry <= 0:
            return
        for dy in range(-ry, ry + 1):
            t = 1.0 - (dy * dy) / float(ry * ry)
            if t < 0:
                continue
            dx = int(rx * math.sqrt(t))
            self.span(cy + dy, cx - dx, cx + dx + 1, color)

    def circle(self, cx, cy, r, color):
        self.ellipse(cx, cy, r, r, color)

    def polygon(self, points, color):
        pts = [(x * SS, y * SS) for x, y in points]
        ys = [p[1] for p in pts]
        n = len(pts)
        for y in range(min(ys), max(ys) + 1):
            nodes = []
            for i in range(n):
                x0, y0 = pts[i]
                x1, y1 = pts[(i + 1) % n]
                if y0 == y1:
                    continue
                if (y0 <= y < y1) or (y1 <= y < y0):
                    nodes.append(x0 + (y - y0) * (x1 - x0) / float(y1 - y0))
            nodes.sort()
            for i in range(0, len(nodes) - 1, 2):
                self.span(y, int(nodes[i]), int(nodes[i + 1]) + 1, color)

    def thick_line(self, x0, y0, x1, y1, width, color):
        dist = math.hypot(x1 - x0, y1 - y0)
        steps = max(1, int(dist * SS / 2))
        r = max(1, width // 2)
        for i in range(steps + 1):
            t = i / float(steps)
            self.circle(int(x0 + (x1 - x0) * t), int(y0 + (y1 - y0) * t), r, color)

    def polyline(self, points, width, color):
        for i in range(len(points) - 1):
            self.thick_line(points[i][0], points[i][1],
                            points[i + 1][0], points[i + 1][1], width, color)

    def arc(self, cx, cy, rx, ry, a0, a1, width, color):
        steps = 24
        prev = None
        for i in range(steps + 1):
            a = a0 + (a1 - a0) * i / float(steps)
            p = (int(cx + rx * math.cos(a)), int(cy + ry * math.sin(a)))
            if prev is not None:
                self.thick_line(prev[0], prev[1], p[0], p[1], width, color)
            prev = p

    def rounded_rect(self, x, y, w, h, r, color):
        self.rect(x + r, y, w - 2 * r, h, color)
        self.rect(x, y + r, w, h - 2 * r, color)
        self.circle(x + r, y + r, r, color)
        self.circle(x + w - r - 1, y + r, r, color)
        self.circle(x + r, y + h - r - 1, r, color)
        self.circle(x + w - r - 1, y + h - r - 1, r, color)

    def text_width(self, s, scale):
        return len(s) * 6 * scale - scale

    def text(self, x, y, s, scale, color, bold=False):
        cx = x
        for ch in s:
            glyph = FONT.get(ch, FONT[" "])
            for gy, row in enumerate(glyph):
                for gx, bit in enumerate(row):
                    if bit == "1":
                        self.rect(cx + gx * scale, y + gy * scale, scale, scale, color)
                        if bold:
                            self.rect(cx + gx * scale + 1, y + gy * scale,
                                      scale, scale, color)
            cx += 6 * scale
        return cx

    def text_centered(self, cx, y, s, scale, color, bold=False):
        self.text(cx - self.text_width(s, scale) // 2, y, s, scale, color, bold)

    def downsample(self):
        out = []
        for oy in range(OUT_H):
            r0 = self.rows[oy * SS]
            r1 = self.rows[oy * SS + 1]
            row = bytearray(OUT_W * 3)
            for ox in range(OUT_W):
                i = ox * SS * 3
                j = ox * 3
                row[j] = (r0[i] + r0[i + 3] + r1[i] + r1[i + 3]) // 4
                row[j + 1] = (r0[i + 1] + r0[i + 4] + r1[i + 1] + r1[i + 4]) // 4
                row[j + 2] = (r0[i + 2] + r0[i + 5] + r1[i + 2] + r1[i + 5]) // 4
            out.append(bytes(row))
        return out


def encode_png(rows):
    raw = b"".join(b"\x00" + row for row in rows)

    def chunk(tag, data):
        c = struct.pack(">I", len(data)) + tag + data
        return c + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)

    ihdr = struct.pack(">IIBBBBB", OUT_W, OUT_H, 8, 2, 0, 0, 0)
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr)
            + chunk(b"IDAT", zlib.compress(raw, 9)) + chunk(b"IEND", b""))


# ------------------------------------------------------------------ scene
def paw_print(cv, x, y, s, color):
    cv.ellipse(x, y, int(17 * s), int(13 * s), color)
    cv.circle(x - int(15 * s), y - int(14 * s), int(6 * s), color)
    cv.circle(x, y - int(18 * s), int(6 * s), color)
    cv.circle(x + int(15 * s), y - int(14 * s), int(6 * s), color)


def draw():
    cv = Canvas()

    # wall: two-tone bands, darker at the top
    for band in range(16):
        t = band / 15.0
        col = tuple(int(WALL_TOP[i] + (WALL_BOT[i] - WALL_TOP[i]) * t)
                    for i in range(3))
        cv.rect(0, band * 32, 1024, 32, col)

    # ------------------------------------------------------------ monitor
    cv.rounded_rect(72, 30, 880, 378, 18, FRAME)
    cv.rect(92, 50, 840, 338, SCREEN)
    cv.rect(92, 50, 840, 60, TEAL)
    cv.text_centered(512, 65, "EMAIL SENT 03:47 AM", 6, WHITE, bold=True)
    # the gibberish the cat typed, huge enough to read at thumbnail size
    cv.text_centered(512, 128, "ASDFGHJKL;;;;", 9, INK, bold=True)
    cv.text_centered(512, 202, "QWERTYUIOP!!!!", 8, INK, bold=True)
    cv.text(120, 270, "ZZZZZZZZZ", 5, GREY_INK, bold=True)
    cv.rect(120 + cv.text_width("ZZZZZZZZZ", 5) + 12, 270, 20, 35, TEAL)
    # red stamp: where the gibberish went
    cv.rect(660, 256, 265, 88, SCREEN)
    for t in range(5):
        cv.rect(660 + t, 256 + t, 265 - 2 * t, 2, RED)
        cv.rect(660 + t, 342 - t, 265 - 2 * t, 2, RED)
        cv.rect(660 + t, 256 + t, 2, 88 - 2 * t, RED)
        cv.rect(923 - t, 256 + t, 2, 88 - 2 * t, RED)
    cv.text_centered(792, 266, "SENT", 5, RED, bold=True)
    cv.text_centered(792, 304, "TO BOSS", 4, RED, bold=True)
    # stand
    cv.rect(472, 408, 80, 40, FRAME)
    cv.rounded_rect(392, 448, 240, 16, 8, FRAME)

    # --------------------------------------------------------------- desk
    cv.rect(0, 500, 1024, 524, DESK)
    cv.rect(0, 500, 1024, 24, DESK_LIGHT)
    cv.rect(0, 968, 1024, 56, DESK_DARK)
    # paw-print trail across the desk, heading for the keyboard
    paw_print(cv, 58, 512, 0.9, PRINT_COL)
    paw_print(cv, 104, 544, 1.0, PRINT_COL)
    paw_print(cv, 58, 578, 0.9, PRINT_COL)

    # ----------------------------------------------------------- keyboard
    cv.polygon([(60, 760), (964, 760), (1010, 1002), (14, 1002)], KB_BASE)
    cv.thick_line(60, 762, 964, 762, 5, KB_EDGE)
    key_rows = [(778, 40), (828, 42), (880, 44), (934, 46)]
    for row_y, row_h in key_rows:
        x = 84
        while x < 940:
            kw = 58
            cv.rounded_rect(x, row_y, kw, row_h, 7, KEY_SHADE)
            cv.rounded_rect(x, row_y - 3, kw, row_h, 7, KEY)
            x += kw + 10
    cv.rounded_rect(300, 938, 424, 44, 9, KEY_SHADE)
    cv.rounded_rect(300, 935, 424, 44, 9, KEY)
    # letters on the keys that stay visible beside the cat
    for lx, ch in [(96, "Q"), (164, "W"), (232, "E"), (860, "P")]:
        cv.text(lx, 788, ch, 3, INK, bold=True)
    for lx, ch in [(96, "A"), (164, "S"), (880, "L")]:
        cv.text(lx, 838, ch, 3, INK, bold=True)
    # ------------------------------------------------- tail (behind body)
    # a striped tail curling up on the right, tip heading for ENTER
    cv.polyline([(785, 760), (875, 712), (938, 732), (962, 792)], 29, CAT)
    cv.thick_line(862, 714, 880, 716, 31, CAT_DARK)
    cv.thick_line(922, 730, 938, 744, 31, CAT_DARK)

    # ---------------------------------------------------------------- cat
    # loaf body sitting squarely on the keys, front rows left visible
    cv.ellipse(512, 752, 300, 168, KB_EDGE)     # contact shadow on keys
    cv.ellipse(512, 738, 292, 162, CAT)
    cv.ellipse(512, 772, 180, 104, CREAM)
    cv.thick_line(252, 700, 286, 724, 11, CAT_DARK)   # flank stripes
    cv.thick_line(246, 736, 282, 756, 11, CAT_DARK)
    cv.thick_line(772, 700, 738, 724, 11, CAT_DARK)
    cv.thick_line(778, 736, 742, 756, 11, CAT_DARK)
    # raised left arm, paw up in denial
    cv.thick_line(335, 645, 208, 438, 66, CAT)
    cv.ellipse(196, 406, 56, 66, CAT)
    cv.ellipse(196, 424, 22, 17, PINK)          # main pad
    cv.circle(168, 392, 10, PINK)               # toe beans
    cv.circle(196, 384, 10, PINK)
    cv.circle(224, 392, 10, PINK)
    # "no no" motion arcs beside the raised paw
    cv.arc(196, 406, 92, 92, 2.5, 3.6, 7, (140, 200, 220))
    cv.arc(196, 406, 118, 118, 2.6, 3.5, 7, (140, 200, 220))
    # right arm reaching down to ENTER
    cv.thick_line(685, 700, 838, 800, 58, CAT)

    # ears (drawn before the head so they tuck behind it)
    cv.polygon([(365, 365), (405, 228), (478, 325)], CAT)
    cv.polygon([(382, 345), (408, 262), (452, 322)], PINK)
    cv.polygon([(548, 325), (622, 228), (662, 365)], CAT)
    cv.polygon([(575, 322), (620, 262), (645, 345)], PINK)
    # head
    cv.circle(512, 480, 205, CAT)
    cv.ellipse(512, 562, 145, 92, CREAM)        # muzzle / cheeks
    cv.ellipse(512, 645, 118, 72, CREAM)        # chest bib
    # forehead stripes
    cv.thick_line(466, 300, 460, 348, 11, CAT_DARK)
    cv.thick_line(512, 292, 512, 344, 11, CAT_DARK)
    cv.thick_line(558, 300, 564, 348, 11, CAT_DARK)
    # huge innocent eyes, pupils slid up-left toward the viewer
    cv.ellipse(430, 475, 50, 66, WHITE)
    cv.ellipse(595, 475, 50, 66, WHITE)
    cv.ellipse(414, 452, 25, 36, BLACK)
    cv.ellipse(579, 452, 25, 36, BLACK)
    cv.circle(406, 440, 10, WHITE)
    cv.circle(571, 440, 10, WHITE)
    cv.circle(422, 464, 5, WHITE)
    cv.circle(587, 464, 5, WHITE)
    # raised worried brows: the denying face
    cv.arc(430, 408, 52, 30, 3.5, 5.9, 9, CAT_LINE)
    cv.arc(595, 408, 52, 30, 3.5, 5.9, 9, CAT_LINE)
    # nose and a small flat wavy mouth
    cv.polygon([(496, 534), (528, 534), (512, 554)], PINK_DARK)
    cv.thick_line(512, 554, 512, 562, 5, CAT_LINE)
    cv.polyline([(480, 568), (496, 580), (512, 568), (528, 580), (544, 568)],
                7, CAT_LINE)
    # whiskers
    cv.thick_line(372, 532, 262, 512, 5, WHITE)
    cv.thick_line(372, 552, 268, 556, 5, WHITE)
    cv.thick_line(378, 572, 282, 596, 5, WHITE)
    cv.thick_line(652, 532, 748, 514, 5, WHITE)
    cv.thick_line(652, 552, 742, 556, 5, WHITE)
    cv.thick_line(646, 572, 728, 594, 5, WHITE)
    # caught-in-the-act exclamation marks flanking the monitor
    cv.text(20, 118, "!", 7, YELLOW, bold=True)
    cv.text(966, 118, "!", 7, YELLOW, bold=True)

    # little feet planted on the front keys: sitting ON the keyboard
    for fx in (385, 640):
        cv.ellipse(fx, 878, 52, 30, CAT_LINE)
        cv.ellipse(fx, 874, 52, 30, CAT)
        cv.thick_line(fx - 18, 856, fx - 18, 870, 5, CAT_LINE)
        cv.thick_line(fx + 2, 852, fx + 2, 868, 5, CAT_LINE)
        cv.thick_line(fx + 22, 856, fx + 22, 870, 5, CAT_LINE)

    # the big yellow ENTER key, drawn in front of the body shadow
    cv.rounded_rect(720, 806, 235, 98, 12, CAT_LINE)
    cv.rounded_rect(720, 800, 235, 98, 12, ENTER_YEL)
    cv.text(738, 814, "ENTER", 5, INK, bold=True)

    # planted paw on ENTER, outlined so it reads against the arm
    cv.ellipse(852, 862, 52, 36, CAT_LINE)
    cv.ellipse(852, 858, 52, 36, CAT)
    cv.thick_line(828, 840, 828, 856, 5, CAT_LINE)
    cv.thick_line(852, 836, 852, 854, 5, CAT_LINE)
    cv.thick_line(876, 840, 876, 856, 5, CAT_LINE)

    # the twist: the striped tail tip presses ENTER a second time
    cv.polyline([(962, 792), (958, 830), (940, 858)], 28, CAT)
    cv.thick_line(952, 824, 946, 840, 30, CAT_DARK)
    cv.ellipse(936, 864, 26, 19, CAT)
    cv.thick_line(918, 838, 908, 826, 5, INK)   # click marks at the tip
    cv.thick_line(950, 834, 962, 824, 5, INK)

    # starburst announcing the second send
    burst = []
    for i in range(24):
        a = i * math.pi / 12.0
        r = 84 if i % 2 == 0 else 60
        burst.append((int(858 + r * math.cos(a)), int(588 + r * math.sin(a))))
    cv.polygon(burst, RED)
    burst_in = []
    for i in range(24):
        a = i * math.pi / 12.0
        r = 72 if i % 2 == 0 else 50
        burst_in.append((int(858 + r * math.cos(a)), int(588 + r * math.sin(a))))
    cv.polygon(burst_in, WHITE)
    cv.text_centered(858, 566, "SENT", 4, RED, bold=True)
    cv.text_centered(858, 598, "AGAIN!", 3, RED, bold=True)

    # keycaps flying off the board, up by the screen, clear of the face
    for kx, ky, ch in [(762, 428, "A"), (838, 384, "S"), (698, 372, "D")]:
        cv.rounded_rect(kx, ky, 46, 46, 8, KEY_SHADE)
        cv.rounded_rect(kx, ky - 3, 46, 46, 8, KEY)
        cv.text(kx + 13, ky + 8, ch, 4, INK, bold=True)
        cv.thick_line(kx + 8, ky + 58, kx + 2, ky + 78, 5, INK)
        cv.thick_line(kx + 32, ky + 58, kx + 38, ky + 78, 5, INK)

    # ------------------------------------------------------- speech bubble
    cv.polygon([(298, 598), (452, 566), (332, 648)], BLACK)
    cv.polygon([(302, 602), (446, 570), (334, 642)], WHITE)
    cv.rounded_rect(14, 581, 323, 153, 28, BLACK)
    cv.rounded_rect(20, 587, 311, 141, 24, WHITE)
    cv.text(48, 612, "I WAS", 6, BLACK, bold=True)
    cv.text(48, 662, "ASLEEP.", 6, BLACK, bold=True)

    return cv


def self_check(png, rows):
    problems = []
    if not png.startswith(b"\x89PNG\r\n\x1a\n"):
        problems.append("missing PNG signature")
    w, h = struct.unpack(">II", png[16:24])
    if (w, h) != (OUT_W, OUT_H):
        problems.append("dimensions %dx%d, want %dx%d" % (w, h, OUT_W, OUT_H))
    if len(png) > MAX_BYTES:
        problems.append("size %d over cap %d" % (len(png), MAX_BYTES))

    def count(pred, x0, y0, x1, y1):
        n = 0
        for y in range(y0, y1):
            row = rows[y]
            for x in range(x0, x1):
                if pred(row[x * 3], row[x * 3 + 1], row[x * 3 + 2]):
                    n += 1
        return n

    orange = count(lambda r, g, b: r > 200 and 110 < g < 200 and b < 110,
                   300, 270, 730, 700)
    if orange < 40000:
        problems.append("cat face too small: %d orange px" % orange)
    ink = count(lambda r, g, b: r < 60 and g < 90 and b < 130, 92, 110, 932, 265)
    if ink < 6000:
        problems.append("screen gibberish too faint: %d ink px" % ink)
    yellow = count(lambda r, g, b: r > 230 and g > 170 and b < 110,
                   740, 780, 960, 890)
    if yellow < 3000:
        problems.append("ENTER key too faint: %d yellow px" % yellow)
    return problems


def main():
    cv = draw()
    rows = cv.downsample()
    png = encode_png(rows)
    problems = self_check(png, rows)
    if encode_png(rows) != png:
        problems.append("encoding is not deterministic")
    if problems:
        for p in problems:
            print("FAIL: " + p)
        return 1

    out = "/output/entry.png" if os.path.isdir("/output") else "entry.png"
    parent = os.path.dirname(out)
    if parent:
        os.makedirs(parent, exist_ok=True)
    with open(out, "wb") as fh:
        fh.write(png)
    print("PASS: wrote %s (%d bytes, %dx%d)" % (out, len(png), OUT_W, OUT_H))
    print("PASS: sha256 %s" % hashlib.sha256(png).hexdigest())
    print("PASS: cat on keyboard, paw on ENTER, gibberish sent 03:47, "
          "tail sends again")
    return 0


if __name__ == "__main__":
    sys.exit(main())
