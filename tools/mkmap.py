#!/usr/bin/env python3
"""The world map: a chart of 96 by 54 dots, drawn here a dot at a time.

    python3 tools/mkmap.py data OUT.inc      the chart for the world slice
    python3 tools/mkmap.py png OUT.png       a picture of it, 6 times the size

The cartridge copies the chart a row at a time into the top of its picture
(rows 0-53) and writes the names under it. Each dungeon has a mark of its
own on the chart, at SITES; the chosen one's mark blinks (its 5 by 5 square
drawn inverted every other 16 frames), and a conquered one gets a flag over
it (FLAG).

West to east: the sea and the coast, the Green Vale (woods), the Amber Hills
(rounded hills), the Ember Waste (jagged peaks and a fire mountain), and far
beyond it the Phosphor Deep, a pit with light rising from it. A road joins
the dungeons in the order they are meant to be gone into; a river runs from
the hills to the sea.
"""
import sys
from pathlib import Path

W, H = 96, 54

# Each dungeon's place on the chart (its mark's middle), in mkdata.DUNGEONS'
# order: the Old Barrow, the Sunken Well, the Copper Mine, the Goblin
# Warren, the Ash Crypt, the Black Keep, the Phosphor Deep.
SITES = [(19, 40), (31, 28), (45, 16), (55, 33), (68, 41), (75, 16), (88, 30)]

# The marks, 5 wide, 5 tall, centred on the site.
MARKS = [
    [".....", ".###.", "#####", "#####", "....."],     # a barrow: a mound
    [".###.", "#...#", "#.#.#", "#...#", ".###."],     # a well
    ["#####", "#...#", "#...#", "#...#", "#...#"],     # a mine's mouth
    [".#.#.", "#####", "#.#.#", "#####", ".#.#."],     # a warren: holes
    ["..#..", ".###.", "..#..", "..#..", "#####"],     # a crypt: a cross on a slab
    ["#.#.#", "#####", "#.#.#", "#...#", "#####"],     # a keep: battlements
    [".###.", "#...#", "#.#.#", "#...#", ".###."],     # the Deep: a pit (drawn bigger below)
]
# The flag over a conquered dungeon: 3 wide, 4 tall, its pole's foot 3 rows
# above the site's middle and a column to its right.
FLAG = ["###", "##.", "#..", "#.."]


class Chart:
    def __init__(self):
        self.d = [[0] * W for _ in range(H)]

    def dot(self, x, y, v=1):
        if 0 <= x < W and 0 <= y < H:
            self.d[y][x] = v

    def shape(self, x, y, rows, v=1):
        for j, row in enumerate(rows):
            for i, c in enumerate(row):
                if c == "#":
                    self.dot(x + i, y + j, v)

    def line(self, x0, y0, x1, y1, every=1):
        n = max(abs(x1 - x0), abs(y1 - y0))
        for k in range(0, n + 1, every):
            self.dot(round(x0 + (x1 - x0) * k / n), round(y0 + (y1 - y0) * k / n))

    def clear(self, x0, y0, x1, y1):
        for y in range(y0, y1 + 1):
            for x in range(x0, x1 + 1):
                self.dot(x, y, 0)


def draw():
    c = Chart()
    # the coast: the sea west of it, waves in the sea
    coast = [9, 9, 10, 10, 11, 11, 11, 10, 10, 9, 9, 8, 8, 9, 10, 11, 12, 12, 12, 11,
             11, 10, 10, 10, 11, 12, 13, 13, 12, 12, 11, 11, 10, 10, 9, 9, 9, 10, 10, 11,
             12, 12, 13, 13, 12, 11, 11, 10, 10, 9, 9, 8, 8, 8]
    for y in range(2, H - 2):
        c.dot(coast[y], y)
        if coast[y + 1] != coast[y]:
            c.line(coast[y], y, coast[y + 1], y + 1)
    for y in range(4, H - 3, 5):
        for x in range(3 + (y // 5) % 2 * 2, coast[y] - 3, 5):
            c.shape(x, y, ["##.", "..#"])
    # the river: from the hills, west to the sea
    river = [(50, 22), (46, 23), (42, 22), (38, 23), (34, 24), (31, 23), (27, 22),
             (23, 23), (19, 25), (16, 27), (coast[28], 28)]
    for (x0, y0), (x1, y1) in zip(river, river[1:]):
        c.line(x0, y0, x1, y1)
    # the Green Vale: woods
    for x, y in [(15, 33), (24, 34), (14, 45), (26, 45), (34, 40), (38, 34), (21, 31),
                 (30, 36), (17, 49), (36, 47), (28, 50)]:
        c.shape(x - 1, y - 2, [".#.", "###", "###", ".#."])
    # the Amber Hills: rounded hills
    for x, y in [(38, 9), (52, 8), (60, 13), (41, 28), (62, 25), (50, 40), (44, 46),
                 (36, 16), (57, 46)]:
        c.shape(x - 3, y - 1, ["..###..", ".#...#.", "#.....#"])
    # the Ember Waste: jagged peaks, and a fire mountain smoking
    for x, y in [(67, 8), (82, 9), (64, 24), (72, 28), (80, 22), (84, 44), (63, 49),
                 (76, 49), (70, 33)]:
        c.shape(x - 3, y - 2, ["...#...", "..#.#..", ".#...#.", "#.....#"])
    c.shape(78, 32, ["..#..#..", "...##...", "..#..#..", ".#....#.", "#......#"])
    c.shape(80, 28, [".#.", "#.#", ".#."])
    # the road, dotted, from the coast through the dungeons in their order
    road = [(coast[44] + 2, 44)] + SITES
    for (x0, y0), (x1, y1) in zip(road, road[1:]):
        c.line(x0, y0, x1, y1, every=2)
    # room round each site, then its mark
    for n, (x, y) in enumerate(SITES):
        r = 4 if n == 6 else 3
        c.clear(x - r, y - r, x + r, y + r)
        if n == 6:                                 # the Deep: rings, and light rising
            c.shape(x - 4, y - 4, ["..#####..", ".#.....#.", "#..###..#", "#.#...#.#", "#.#.#.#.#",
                                   "#.#...#.#", "#..###..#", ".#.....#.", "..#####.."])
            for k in range(3):
                c.dot(x - 2 + 2 * k, y - 7 - k % 2)
        else:
            c.shape(x - 2, y - 2, MARKS[n])
    # a compass, top left: N over an arrow
    c.shape(3, 2, ["#..#", "##.#", "#.##", "#..#"])
    c.shape(4, 7, [".#", "##", ".#", ".#"])
    return c.d


def flag_dots(n):
    """The dots of the flag over conquered dungeon n: (column, row) pairs."""
    x, y = SITES[n]
    out = []
    for j, row in enumerate(FLAG):
        for i, ch in enumerate(row):
            if ch == "#":
                out.append((x + 1 + i, y - 3 - len(FLAG) + 1 + j))
    return out


def rows_bytes(d):
    """Each row as 12 bytes, a column of 8 dots each, the leftmost the high bit."""
    out = []
    for row in d:
        out.append([sum(row[8 * c + b] << (7 - b) for b in range(8)) for c in range(12)])
    return out


def write_data(out):
    d = draw()
    lines = ["; made by tools/mkmap.py. Do not edit. The world map."]
    lines.append(f"MAP_ROWS = {H}")
    lines.append("; the chart, a row of 12 bytes at a time (a byte a column of 8 dots)")
    for y, b in enumerate(rows_bytes(d)):
        lines.append(f"        .byte {','.join(f'${v:02X}' for v in b)}")
    lines[2:2] = ["MapArt"]
    lines.append("; each dungeon's place: its mark's middle")
    lines.append("SiteX   .byte " + ",".join(str(x) for x, _ in SITES))
    lines.append("SiteY   .byte " + ",".join(str(y) for _, y in SITES))
    lines.append("; each row of the chart: where it starts")
    lines.append("ArtLo   .byte " + ",".join(f"<(MapArt+{12 * y})" for y in range(H)))
    lines.append("ArtHi   .byte " + ",".join(f">(MapArt+{12 * y})" for y in range(H)))
    lines.append("; a conquered one's flag: its dots, from the site's middle")
    dots = flag_dots(0)
    x0, y0 = SITES[0]
    lines.append(f"FLAG_DOTS = {len(dots)}")
    lines.append("FlagDX  .byte " + ",".join(str((x - x0) & 255) for x, _ in dots))
    lines.append("FlagDY  .byte " + ",".join(str((y - y0) & 255) for _, y in dots))
    Path(out).write_text("\n".join(lines) + "\n")


def picture(conquered=0, scale=6):
    """The chart as the screen shows it (rows 0-53), conquered flags too: a
    set of (column, row)."""
    d = draw()
    dots = {(x, y) for y in range(H) for x in range(W) if d[y][x]}
    for n in range(6):
        if conquered >> n & 1:
            dots |= set(flag_dots(n))
    return dots


def write_png(out, conquered=0b000101):
    from PIL import Image
    s = 6
    img = Image.new("RGB", (W * s, H * s), (0, 0, 0))
    px = img.load()
    for x, y in picture(conquered):
        for i in range(s):
            for j in range(s):
                px[x * s + i, y * s + j] = (111, 210, 111)
    img.save(out)


if __name__ == "__main__":
    {"data": write_data, "png": write_png}[sys.argv[1]](sys.argv[2])
