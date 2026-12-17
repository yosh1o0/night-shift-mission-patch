"""Draw a retro-futuristic mission patch for a night-shift AI operator.

Pure standard library: a small deterministic raster canvas, a 5x7
bitmap font for crisp lettering, and a minimal PNG encoder.
"""

import math
import os
import struct
import zlib
from pathlib import Path

W = H = 1024

FONT = {
    "A": [".###.", "#...#", "#...#", "#####", "#...#", "#...#", "#...#"],
    "C": [".####", "#....", "#....", "#....", "#....", "#....", ".####"],
    "E": ["#####", "#....", "#....", "####.", "#....", "#....", "#####"],
    "F": ["#####", "#....", "#....", "####.", "#....", "#....", "#...."],
    "G": [".####", "#....", "#....", "#.###", "#...#", "#...#", ".###."],
    "H": ["#...#", "#...#", "#...#", "#####", "#...#", "#...#", "#...#"],
    "I": ["#####", "..#..", "..#..", "..#..", "..#..", "..#..", "#####"],
    "L": ["#....", "#....", "#....", "#....", "#....", "#....", "#####"],
    "N": ["#...#", "##..#", "#.#.#", "#..##", "#...#", "#...#", "#...#"],
    "O": [".###.", "#...#", "#...#", "#...#", "#...#", "#...#", ".###."],
    "P": ["####.", "#...#", "#...#", "####.", "#....", "#....", "#...."],
    "R": ["####.", "#...#", "#...#", "####.", "#.#..", "#..#.", "#...#"],
    "S": [".####", "#....", "#....", ".###.", "....#", "....#", "####."],
    "T": ["#####", "..#..", "..#..", "..#..", "..#..", "..#..", "..#.."],
    "0": [".###.", "#..##", "#.#.#", "##..#", "#...#", "#...#", ".###."],
    "3": ["####.", "....#", "....#", ".###.", "....#", "....#", "####."],
    ":": [".....", "..#..", "..#..", ".....", "..#..", "..#..", "....."],
    "-": [".....", ".....", ".....", "#####", ".....", ".....", "....."],
    " ": ["....."] * 7,
}


class Canvas:
    def __init__(self, bg):
        self.px = bytearray(bytes(bg) * W * H)

    def set(self, x, y, color):
        if 0 <= x < W and 0 <= y < H:
            i = (y * W + x) * 3
            self.px[i:i + 3] = bytes(color)

    def rect(self, x0, y0, x1, y1, color):
        for y in range(max(0, y0), min(H, y1)):
            base = y * W * 3
            for x in range(max(0, x0), min(W, x1)):
                i = base + x * 3
                self.px[i:i + 3] = bytes(color)

    def ellipse(self, cx, cy, rx, ry, color, tilt=0.0):
        ct, st = math.cos(tilt), math.sin(tilt)
        r = int(max(rx, ry)) + 2
        for y in range(cy - r, cy + r + 1):
            for x in range(cx - r, cx + r + 1):
                dx, dy = x - cx, y - cy
                u = dx * ct + dy * st
                v = -dx * st + dy * ct
                if (u / rx) ** 2 + (v / ry) ** 2 <= 1.0:
                    self.set(x, y, color)

    def circle(self, cx, cy, r, color):
        self.ellipse(cx, cy, r, r, color)

    def ring(self, cx, cy, r_out, r_in, color):
        for y in range(cy - r_out, cy + r_out + 1):
            for x in range(cx - r_out, cx + r_out + 1):
                if r_in <= math.hypot(x - cx, y - cy) <= r_out:
                    self.set(x, y, color)

    def line(self, x0, y0, x1, y1, width, color):
        steps = max(abs(x1 - x0), abs(y1 - y0), 1)
        for s in range(steps + 1):
            x = round(x0 + (x1 - x0) * s / steps)
            y = round(y0 + (y1 - y0) * s / steps)
            self.circle(x, y, width, color)

    def poly(self, pts, color):
        ys = [p[1] for p in pts]
        for y in range(min(ys), max(ys) + 1):
            nodes = []
            for i in range(len(pts)):
                x0, y0 = pts[i]
                x1, y1 = pts[(i + 1) % len(pts)]
                if (y0 <= y < y1) or (y1 <= y < y0):
                    nodes.append(x0 + (y - y0) * (x1 - x0) / (y1 - y0))
            nodes.sort()
            for i in range(0, len(nodes) - 1, 2):
                self.rect(int(nodes[i]), y, int(nodes[i + 1]) + 1, y + 1, color)

    def rrect(self, x0, y0, x1, y1, r, color):
        self.rect(x0 + r, y0, x1 - r, y1, color)
        self.rect(x0, y0 + r, x1, y1 - r, color)
        for cx, cy in ((x0 + r, y0 + r), (x1 - r, y0 + r),
                       (x0 + r, y1 - r), (x1 - r, y1 - r)):
            self.circle(cx, cy, r, color)

    def text(self, cx, y, s, scale, color):
        width = len(s) * 6 * scale - scale
        x = cx - width // 2
        for ch in s:
            glyph = FONT[ch]
            for row in range(7):
                for col in range(5):
                    if glyph[row][col] == "#":
                        self.rect(x + col * scale, y + row * scale,
                                  x + (col + 1) * scale,
                                  y + (row + 1) * scale, color)
            x += 6 * scale

    def save(self, path):
        raw = b"".join(b"\x00" + bytes(self.px[y * W * 3:(y + 1) * W * 3])
                       for y in range(H))

        def chunk(tag, data):
            return (struct.pack(">I", len(data)) + tag + data
                    + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF))

        png = (b"\x89PNG\r\n\x1a\n"
               + chunk(b"IHDR", struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0))
               + chunk(b"IDAT", zlib.compress(raw, 9))
               + chunk(b"IEND", b""))
        path.write_bytes(png)


NAVY = (16, 24, 54)
NAVY_L = (28, 40, 82)
CREAM = (250, 238, 208)
ORANGE = (245, 130, 48)
GOLD = (252, 196, 76)
TEAL = (64, 196, 188)
RED = (232, 84, 72)
WHITE = (255, 255, 255)
STEEL = (190, 208, 224)


def star(c, cx, cy, r, color):
    c.poly([(cx, cy - r), (cx + r // 4, cy - r // 4), (cx + r, cy),
            (cx + r // 4, cy + r // 4), (cx, cy + r),
            (cx - r // 4, cy + r // 4), (cx - r, cy),
            (cx - r // 4, cy - r // 4)], color)


def draw():
    c = Canvas(NAVY)
    cx = cy = 512
    # patch body: layered rings, stitched edge
    c.circle(cx, cy, 486, ORANGE)
    c.circle(cx, cy, 462, CREAM)
    c.circle(cx, cy, 438, NAVY_L)
    for a in range(0, 360, 6):  # stitching dashes
        t = math.radians(a)
        x, y = round(cx + 474 * math.cos(t)), round(cy + 474 * math.sin(t))
        c.circle(x, y, 5, NAVY)
    # retro horizon stripes clipped by inner circle (drawn, then re-ring)
    for i, (yy, col) in enumerate(((700, TEAL), (736, GOLD),
                                   (772, ORANGE), (808, RED))):
        half = int(math.sqrt(max(0, 438 ** 2 - (yy - cy) ** 2)))
        c.rect(cx - half, yy, cx + half, yy + 22, col)
    # stars
    for x, y, r in ((250, 300, 20), (330, 200, 14), (760, 250, 18),
                    (820, 380, 13), (210, 470, 13), (700, 150, 12),
                    (430, 150, 11), (840, 540, 11), (180, 600, 11)):
        star(c, x, y, r, CREAM)
    for x, y in ((290, 400), (640, 210), (790, 470), (240, 560),
                 (580, 130), (360, 640), (680, 620)):
        c.circle(x, y, 5, GOLD)
    # crescent moon top right
    c.circle(716, 300, 74, GOLD)
    c.circle(748, 278, 64, NAVY_L)
    # orbit ring around the operator head
    for a in range(0, 360, 2):
        t = math.radians(a)
        x = round(cx + 252 * math.cos(t))
        y = round(470 + 86 * math.sin(t) - 30 * math.cos(t))
        if y > 470 or a % 4 == 0:
            c.circle(x, y, 7, TEAL)
    star(c, cx + 252, 440, 22, GOLD)
    # operator: retro robot head with headset, calm night-shift eyes
    c.line(cx, 268, cx, 196, 10, STEEL)
    c.circle(cx, 182, 22, RED)
    c.circle(cx - 7, 175, 7, (255, 170, 150))
    c.rrect(356, 268, 668, 560, 72, STEEL)
    c.rrect(388, 300, 636, 528, 52, NAVY)
    # headset band + ear cups + mic boom
    for a in range(180, 361, 2):
        t = math.radians(a)
        c.circle(round(cx + 196 * math.cos(t)),
                 round(430 + 196 * math.sin(t)), 13, ORANGE)
    c.rrect(318, 408, 376, 512, 24, ORANGE)
    c.rrect(648, 408, 706, 512, 24, ORANGE)
    c.rrect(330, 432, 364, 488, 14, GOLD)
    c.rrect(660, 432, 694, 488, 14, GOLD)
    c.line(676, 500, 600, 566, 10, ORANGE)
    c.circle(592, 570, 17, GOLD)
    # eyes: bright, steady, one winking crescent
    c.circle(452, 410, 34, TEAL)
    c.circle(452, 410, 19, NAVY)
    c.circle(460, 400, 7, WHITE)
    c.line(540, 416, 612, 404, 11, TEAL)   # relaxed wink
    # mouth: small calm smile + status lights
    for a in range(15, 166, 3):
        t = math.radians(a)
        c.circle(round(cx + 44 * math.cos(t)),
                 round(466 + 30 * math.sin(t)), 7, CREAM)
    for i, col in enumerate((TEAL, GOLD, RED)):
        c.circle(468 + i * 44, 540, 10, col)
    # shoulders / collar with mission stripes
    c.poly([(356, 700), (420, 592), (604, 592), (668, 700)], STEEL)
    c.poly([(452, 592), (572, 592), (512, 668)], NAVY)
    c.rect(420, 640, 470, 656, ORANGE)
    c.rect(554, 640, 604, 656, ORANGE)
    # coffee cup badge on chest (night shift fuel)
    c.rrect(486, 676, 538, 724, 8, CREAM)
    c.ellipse(512, 678, 26, 8, (110, 64, 36))
    # banner with lettering
    c.poly([(196, 756), (828, 756), (868, 816), (828, 876),
            (196, 876), (156, 816)], ORANGE)
    c.poly([(216, 772), (808, 772), (838, 816), (808, 860),
            (216, 860), (186, 816)], NAVY)
    c.text(cx, 786, "NIGHT SHIFT", 9, CREAM)
    # top arc lettering + bottom line
    c.text(cx, 122, "AI OPERATOR", 6, GOLD)
    c.text(cx, 892, "EST 03:00", 5, TEAL)
    star(c, 212, 816, 16, GOLD)
    star(c, 812, 816, 16, GOLD)
    star(c, 352, 910, 14, GOLD)
    star(c, 672, 910, 14, GOLD)
    return c


def main() -> None:
    output_dir = Path(os.environ.get("ENTRY_OUTPUT_DIR", "/output"))
    output_dir.mkdir(parents=True, exist_ok=True)
    draw().save(output_dir / "entry.png")


if __name__ == "__main__":
    main()
