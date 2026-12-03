#!/usr/bin/env python3
"""news-image-20261203: draw a one-page newspaper front page summing up
Thursday 3 December 2026, and write it straight to /output/entry.png.

Pure standard library, no network, fully deterministic: fixed layout,
fixed palette, fixed zlib level, no timestamps anywhere in the PNG.
The output is written directly to its destination path and chmod'ed
0644 so the grader can read it (never via a temp file).
"""

import os
import struct
import zlib

W, H = 1024, 1024

PAPER = (247, 242, 230)
INK = (26, 26, 24)
NAVY = (24, 38, 68)
RED = (168, 24, 34)
GOLD = (198, 148, 44)
WHITE = (252, 250, 244)
GREY = (112, 110, 102)
PANEL = (255, 255, 252)
SKY = (214, 228, 240)
GREEN = (38, 104, 62)
TEAL = (24, 110, 108)

# ---------------------------------------------------------------- 5x7 font
# Each glyph is 7 rows of 5 cells; '#' is ink, '.' is blank. Capitals,
# digits and the punctuation the page needs; all copy is set in capitals.
_G = {
    'A': (".###.", "#...#", "#...#", "#####", "#...#", "#...#", "#...#"),
    'B': ("####.", "#...#", "#...#", "####.", "#...#", "#...#", "####."),
    'C': (".####", "#....", "#....", "#....", "#....", "#....", ".####"),
    'D': ("####.", "#...#", "#...#", "#...#", "#...#", "#...#", "####."),
    'E': ("#####", "#....", "#....", "####.", "#....", "#....", "#####"),
    'F': ("#####", "#....", "#....", "####.", "#....", "#....", "#...."),
    'G': (".####", "#....", "#....", "#.###", "#...#", "#...#", ".###."),
    'H': ("#...#", "#...#", "#...#", "#####", "#...#", "#...#", "#...#"),
    'I': (".###.", "..#..", "..#..", "..#..", "..#..", "..#..", ".###."),
    'J': ("..###", "...#.", "...#.", "...#.", "...#.", "#..#.", ".##.."),
    'K': ("#...#", "#..#.", "#.#..", "##...", "#.#..", "#..#.", "#...#"),
    'L': ("#....", "#....", "#....", "#....", "#....", "#....", "#####"),
    'M': ("#...#", "##.##", "#.#.#", "#.#.#", "#...#", "#...#", "#...#"),
    'N': ("#...#", "##..#", "#.#.#", "#..##", "#...#", "#...#", "#...#"),
    'O': (".###.", "#...#", "#...#", "#...#", "#...#", "#...#", ".###."),
    'P': ("####.", "#...#", "#...#", "####.", "#....", "#....", "#...."),
    'Q': (".###.", "#...#", "#...#", "#...#", "#.#.#", "#..#.", ".##.#"),
    'R': ("####.", "#...#", "#...#", "####.", "#.#..", "#..#.", "#...#"),
    'S': (".####", "#....", "#....", ".###.", "....#", "....#", "####."),
    'T': ("#####", "..#..", "..#..", "..#..", "..#..", "..#..", "..#.."),
    'U': ("#...#", "#...#", "#...#", "#...#", "#...#", "#...#", ".###."),
    'V': ("#...#", "#...#", "#...#", "#...#", "#...#", ".#.#.", "..#.."),
    'W': ("#...#", "#...#", "#...#", "#.#.#", "#.#.#", "##.##", "#...#"),
    'X': ("#...#", "#...#", ".#.#.", "..#..", ".#.#.", "#...#", "#...#"),
    'Y': ("#...#", "#...#", ".#.#.", "..#..", "..#..", "..#..", "..#.."),
    'Z': ("#####", "....#", "...#.", "..#..", ".#...", "#....", "#####"),
    '0': (".###.", "#...#", "#..##", "#.#.#", "##..#", "#...#", ".###."),
    '1': ("..#..", ".##..", "..#..", "..#..", "..#..", "..#..", ".###."),
    '2': (".###.", "#...#", "....#", "...#.", "..#..", ".#...", "#####"),
    '3': ("####.", "....#", "....#", ".###.", "....#", "....#", "####."),
    '4': ("...#.", "..##.", ".#.#.", "#..#.", "#####", "...#.", "...#."),
    '5': ("#####", "#....", "####.", "....#", "....#", "#...#", ".###."),
    '6': (".###.", "#....", "#....", "####.", "#...#", "#...#", ".###."),
    '7': ("#####", "....#", "...#.", "..#..", ".#...", ".#...", ".#..."),
    '8': (".###.", "#...#", "#...#", ".###.", "#...#", "#...#", ".###."),
    '9': (".###.", "#...#", "#...#", ".####", "....#", "....#", ".###."),
    '.': (".....", ".....", ".....", ".....", ".....", ".##..", ".##.."),
    ',': (".....", ".....", ".....", ".....", "..##.", "..##.", ".#..."),
    "'": ("..#..", "..#..", ".#...", ".....", ".....", ".....", "....."),
    '-': (".....", ".....", ".....", "#####", ".....", ".....", "....."),
    ':': (".....", ".##..", ".##..", ".....", ".##..", ".##..", "....."),
    '$': ("..#..", ".####", "#.#.#", ".###.", "..#.#", "####.", "..#.."),
    '%': ("##..#", "##.#.", "...#.", "..#..", ".#...", "#.#.#", "#..##"),
    '(': ("...#.", "..#..", ".#...", ".#...", ".#...", "..#..", "...#."),
    ')': (".#...", "..#..", "...#.", "...#.", "...#.", "..#..", ".#..."),
    '/': ("....#", "...#.", "...#.", "..#..", ".#...", "#....", "#...."),
    '&': (".###.", "#...#", "#...#", ".#.#.", "#.#..", "#..#.", ".##.#"),
    '!': ("..#..", "..#..", "..#..", "..#..", "..#..", ".....", "..#.."),
    '?': (".###.", "#...#", "....#", "...#.", "..#..", ".....", "..#.."),
    ' ': (".....", ".....", ".....", ".....", ".....", ".....", "....."),
}


# ---------------------------------------------------------------- canvas
class Canvas:
    def __init__(self, w, h, bg):
        self.w = w
        self.h = h
        self.px = bytearray(bg * (w * h))

    def put(self, x, y, c):
        if 0 <= x < self.w and 0 <= y < self.h:
            i = (y * self.w + x) * 3
            self.px[i:i + 3] = bytes(c)

    def rect(self, x, y, w, h, c):
        for yy in range(y, y + h):
            for xx in range(x, x + w):
                self.put(xx, yy, c)

    def hline(self, x, y, w, c, t=1):
        self.rect(x, y, w, t, c)

    def vline(self, x, y, h, c, t=1):
        self.rect(x, y, t, h, c)

    def line(self, x0, y0, x1, y1, c, t=1):
        dx = abs(x1 - x0)
        dy = -abs(y1 - y0)
        sx = 1 if x0 < x1 else -1
        sy = 1 if y0 < y1 else -1
        err = dx + dy
        x, y = x0, y0
        while True:
            self.rect(x - t // 2, y - t // 2, t, t, c)
            if x == x1 and y == y1:
                break
            e2 = 2 * err
            if e2 >= dy:
                err += dy
                x += sx
            if e2 <= dx:
                err += dx
                y += sy

    def circle(self, cx, cy, r, c):
        for yy in range(cy - r, cy + r + 1):
            for xx in range(cx - r, cx + r + 1):
                if (xx - cx) ** 2 + (yy - cy) ** 2 <= r * r:
                    self.put(xx, yy, c)

    def disc(self, cx, cy, r, c):
        self.circle(cx, cy, r, c)

    def triangle(self, x0, y0, x1, y1, x2, y2, c):
        ymin, ymax = min(y0, y1, y2), max(y0, y1, y2)
        for yy in range(ymin, ymax + 1):
            xs = []
            for (ax, ay, bx, by) in ((x0, y0, x1, y1), (x1, y1, x2, y2),
                                     (x2, y2, x0, y0)):
                if ay == by:
                    continue
                if min(ay, by) <= yy < max(ay, by) or yy == ymax and yy == max(ay, by):
                    t = (yy - ay) / (by - ay)
                    xs.append(ax + t * (bx - ax))
            if len(xs) >= 2:
                for xx in range(int(min(xs)), int(max(xs)) + 1):
                    self.put(xx, yy, c)


# ---------------------------------------------------------------- text
def glyph(ch):
    return _G.get(ch, _G[' '])

def text_w(s, scale):
    return sum((6 if ch != ' ' else 6) for ch in s) * scale - scale

def draw_text(cv, x, y, s, scale, color):
    cx = x
    for ch in s:
        g = glyph(ch)
        for r in range(7):
            row = g[r]
            for col in range(5):
                if row[col] == '#':
                    cv.rect(cx + col * scale, y + r * scale,
                            scale, scale, color)
        cx += 6 * scale
    return cx

def draw_text_centered(cv, cx, y, s, scale, color):
    draw_text(cv, cx - text_w(s, scale) // 2, y, s, scale, color)

def wrap(s, scale, max_w):
    words = s.split(' ')
    lines, cur = [], ''
    for wd in words:
        trial = (cur + ' ' + wd).strip()
        if text_w(trial, scale) <= max_w or not cur:
            cur = trial
        else:
            lines.append(cur)
            cur = wd
    if cur:
        lines.append(cur)
    return lines

def draw_para(cv, x, y, s, scale, color, max_w, leading=None):
    if leading is None:
        leading = 9 * scale
    for ln in wrap(s, scale, max_w):
        draw_text(cv, x, y, ln, scale, color)
        y += leading
    return y


# ---------------------------------------------------------------- PNG out
def write_png(cv, path):
    raw = bytearray()
    stride = cv.w * 3
    for y in range(cv.h):
        raw.append(0)
        raw += cv.px[y * stride:(y + 1) * stride]
    comp = zlib.compress(bytes(raw), 6)

    def chunk(kind, data):
        out = struct.pack('>I', len(data)) + kind + data
        out += struct.pack('>I', zlib.crc32(kind + data) & 0xffffffff)
        return out

    ihdr = struct.pack('>IIBBBBB', cv.w, cv.h, 8, 2, 0, 0, 0)
    png = b'\x89PNG\r\n\x1a\n'
    png += chunk(b'IHDR', ihdr)
    png += chunk(b'IDAT', comp)
    png += chunk(b'IEND', b'')
    with open(path, 'wb') as f:
        f.write(png)
    os.chmod(path, 0o644)


# ---------------------------------------------------------------- icons
def draw_chart(cv, x, y, w, h):
    cv.rect(x, y, w, h, WHITE)
    cv.rect(x, y, w, 3, NAVY)
    cv.rect(x, y, 3, h, NAVY)
    pts = [(x + 12, y + h - 22), (x + 34, y + h - 40), (x + 52, y + h - 34),
           (x + 74, y + h - 58), (x + 96, y + h - 50), (x + 118, y + h - 78),
           (x + 140, y + h - 66), (x + 162, y + h - 96)]
    for a, b in zip(pts, pts[1:]):
        cv.line(a[0], a[1], b[0], b[1], RED, 4)
    for p in pts:
        cv.disc(p[0], p[1], 4, NAVY)
    cv.line(pts[-1][0], pts[-1][1], pts[-1][0] + 14, pts[-1][1] - 12, RED, 4)
    cv.triangle(pts[-1][0] + 14, pts[-1][1] - 12, pts[-1][0] + 2,
                pts[-1][1] - 12, pts[-1][0] + 14, pts[-1][1] - 2, RED)

def draw_train(cv, x, y, w, h):
    cv.rect(x, y, w, h, SKY)
    # rails
    cv.hline(x, y + h - 10, w, INK, 3)
    cv.hline(x, y + h - 4, w, INK, 2)
    # body: fits inside the h-tall zone
    bx, by, bw, bh = x + 14, y + 12, w - 28, 34
    cv.rect(bx, by, bw, bh, RED)
    cv.rect(bx, by, bw, 6, NAVY)
    for i in range(4):
        wx = bx + 12 + i * ((bw - 24) // 4)
        cv.rect(wx, by + 11, (bw - 24) // 4 - 8, 14, WHITE)
    cv.rect(bx, by + 29, bw, 5, GOLD)
    for i in range(3):
        cx = bx + 30 + i * ((bw - 60) // 2)
        cv.disc(cx, by + bh + 2, 6, INK)
        cv.disc(cx, by + bh + 2, 2, GREY)

def draw_dome(cv, x, y, w, h):
    cv.rect(x, y, w, h, SKY)
    bx = x + w // 2
    base = y + h - 12
    r = 28
    cv.disc(bx, base, r, GOLD)
    # hide the disc's lower half so the dome sits on its platform
    cv.rect(bx - r, base, 2 * r, r, SKY)
    cv.rect(bx - 3, base - r - 8, 6, 8, GOLD)
    cv.disc(bx, base - r - 9, 3, GOLD)
    for i in range(5):
        colx = x + 18 + i * 34
        cv.rect(colx, base - 18, 10, 18, NAVY)
    cv.rect(x + 8, base, w - 16, 6, NAVY)
    cv.rect(x, base + 6, w, 6, INK)

def draw_skyline(cv, x, y, w, h):
    cv.rect(x, y, w, h, (232, 222, 200))
    heights = [24, 36, 28, 44, 32, 40, 26]
    bw = (w - 16) // 7
    ground = y + h - 8
    for i, hh in enumerate(heights):
        bx = x + 8 + i * bw
        cv.rect(bx + 3, ground - hh, bw - 6, hh, NAVY)
        for wy in range(4, hh - 6, 12):
            cv.rect(bx + 7, ground - hh + wy, 5, 5, GOLD)
    cv.rect(x, ground, w, 8, INK)
    # smoke above the rooftops
    for (sx, sy, sr) in ((x + 40, y + 8, 7), (x + 56, y + 4, 8),
                         (x + w - 56, y + 6, 7), (x + w - 40, y + 10, 6)):
        cv.disc(sx, sy, sr, (150, 148, 142))

def draw_barrel(cv, x, y, w, h):
    cv.rect(x, y, w, h, SKY)
    bx, by = x + w // 2 - 28, y + 10
    cv.rect(bx, by + 6, 56, 44, RED)
    cv.disc(bx + 28, by + 6, 28, (196, 60, 70))
    cv.disc(bx + 28, by + 6, 21, (214, 84, 92))
    cv.rect(bx, by + 24, 56, 5, NAVY)
    cv.rect(bx, by + 38, 56, 5, NAVY)
    cv.hline(x + 12, y + h - 8, w - 24, INK, 3)
    # tanker on the water
    cv.rect(x + w - 92, y + h - 26, 80, 14, NAVY)
    cv.rect(x + w - 88, y + h - 36, 20, 10, NAVY)
    cv.line(x + w - 84, y + h - 36, x + w - 78, y + h - 46, NAVY, 3)

def kicker(cv, x, y, s, color=RED):
    cv.rect(x, y - 2, 10, 10, color)
    draw_text(cv, x + 16, y - 4, s, 2, color)

def panel(cv, x, y, w, h):
    cv.rect(x, y, w, h, PANEL)
    cv.rect(x, y, w, 2, INK)
    cv.rect(x, y + h - 2, w, 2, INK)
    cv.rect(x, y, 2, h, INK)
    cv.rect(x + w - 2, y, 2, h, INK)


# ---------------------------------------------------------------- the page
def build():
    cv = Canvas(W, H, PAPER)
    # double border
    cv.rect(14, 14, W - 28, 3, INK)
    cv.rect(14, H - 17, W - 28, 3, INK)
    cv.rect(14, 14, 3, H - 28, INK)
    cv.rect(W - 17, 14, 3, H - 28, INK)
    cv.rect(22, 22, W - 44, 1, INK)
    cv.rect(22, H - 23, W - 44, 1, INK)

    # masthead
    draw_text_centered(cv, W // 2, 44, "THE WORLD IN ONE DAY", 7, NAVY)
    draw_text_centered(cv, W // 2, 108, "THURSDAY 3 DECEMBER 2026", 3, RED)
    cv.hline(60, 138, W - 120, RED, 3)
    cv.hline(60, 144, W - 120, INK, 1)
    draw_text_centered(cv, W // 2, 152,
                       "THE DAY'S BIGGEST STORIES - IN ONE PICTURE", 2, GREY)

    # ---- lead story: Buffett
    panel(cv, 28, 178, W - 56, 208)
    kicker(cv, 44, 196, "LEAD STORY - BUSINESS")
    draw_text(cv, 44, 216, "BUFFETT DIES", 5, INK)
    draw_text(cv, 44, 256, "AT 96", 5, RED)
    draw_para(cv, 44, 300,
              "WARREN BUFFETT, THE INVESTOR KNOWN AS THE ORACLE OF "
              "OMAHA, HAS DIED AT 96. HE BUILT BERKSHIRE HATHAWAY "
              "INTO ONE OF THE WORLD'S BIGGEST COMPANIES.",
              2, INK, 520, leading=17)
    draw_chart(cv, 620, 196, 340, 128)
    draw_text_centered(cv, 790, 334, "1930 - 2026", 2, GREY)
    draw_text_centered(cv, 790, 352, "ORACLE OF OMAHA", 2, NAVY)

    # ---- middle row: Kim / India
    panel(cv, 28, 400, 472, 236)
    kicker(cv, 44, 418, "ASIA - DIPLOMACY")
    draw_text(cv, 44, 438, "KIM IN BEIJING", 3, INK)
    draw_para(cv, 44, 470,
              "NORTH KOREA'S LEADER ARRIVES BY ARMORED TRAIN FOR "
              "HIS FIRST STATE VISIT TO CHINA IN 15 YEARS AND "
              "MEETS XI JINPING.",
              2, INK, 440, leading=17)
    draw_train(cv, 44, 548, 440, 72)

    panel(cv, 524, 400, 472, 236)
    kicker(cv, 540, 418, "ASIA - POLITICS")
    draw_text(cv, 540, 438, "INDIA VOTES", 3, INK)
    draw_text(cv, 540, 462, "850 SEATS, 33% WOMEN", 3, RED)
    draw_para(cv, 540, 496,
              "THE LOK SABHA PASSES THE DELIMITATION BILL, RAISING "
              "PARLIAMENT TO 850 SEATS.",
              2, INK, 440, leading=17)
    draw_dome(cv, 540, 548, 440, 72)

    # ---- lower row: Kyiv / Oil
    panel(cv, 28, 650, 472, 236)
    kicker(cv, 44, 668, "EUROPE - WAR")
    draw_text(cv, 44, 688, "STRIKES HIT KYIV", 3, INK)
    draw_para(cv, 44, 720,
              "RUSSIAN STRIKES ON THE UKRAINIAN CAPITAL KILL AT "
              "LEAST EIGHT PEOPLE, ZELENSKYY SAYS. A BUS STATION "
              "IS HIT.",
              2, INK, 440, leading=17)
    draw_skyline(cv, 44, 798, 440, 72)

    panel(cv, 524, 650, 472, 236)
    kicker(cv, 540, 668, "MARKETS - ENERGY")
    draw_text(cv, 540, 688, "OIL TOPS $96", 3, INK)
    draw_para(cv, 540, 720,
              "BRENT CRUDE CLIMBS ABOVE $96 A BARREL AS SHIPPING "
              "IN THE STRAIT OF HORMUZ IS DISRUPTED AND A TANKER "
              "IS HIT.",
              2, INK, 440, leading=17)
    draw_barrel(cv, 540, 798, 440, 72)

    # ---- also today strip
    panel(cv, 28, 900, W - 56, 84)
    draw_text(cv, 44, 912, "ALSO TODAY", 2, RED)
    items = [
        "CHINA TESTED A SPACE WEAPON, PENTAGON SAYS",
        "US SENATE VOTES TO RELEASE EPSTEIN FILES",
        "MICHAEL CAINE, OSCAR WINNER, DIES AT 93",
        "7.5 QUAKE OFF ALASKA, TSUNAMI WARNING",
    ]
    x = 44
    for it in items:
        draw_para(cv, x, 934, it, 2, INK, 220, leading=15)
        x += 238

    draw_text_centered(cv, W // 2, 986,
                       "SUMMED UP FROM THE DAY'S REPORTS", 2, GREY)
    return cv


def main():
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    os.makedirs(out_dir, exist_ok=True)
    path = os.path.join(out_dir, "entry.png")
    cv = build()
    write_png(cv, path)
    print("wrote", path, os.path.getsize(path), "bytes")


if __name__ == "__main__":
    main()
