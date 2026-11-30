#!/usr/bin/env python3
"""Read the 24 x 13 character screen back out of checker screenshots.

    python3 tools/screen_text.py A.png [B.png]

Each dot row of the picture is two scanlines; a dot counts as lit if either
is, because the scanline picture draws the even 8-dot strips on the top line
and the odd ones on the bottom. With two frames it lays them over each other
first, which a flicker picture (half the strips a frame) needs. Prints the
13 lines; an unreadable cell prints as '?'.
"""
import sys
from pathlib import Path
from PIL import Image, ImageChops

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "kit" / "tools"))
import make_font  # noqa: E402

make_font.G["\\"] = [".#.", ".#.", ".#.", ".#.", ".#."]
SHOW = {"\\": "|"}
GLYPHS = {tuple(rows): ch for ch, rows in make_font.G.items()}


def load(paths):
    im = Image.open(paths[0]).convert("RGB")
    for p in paths[1:]:
        im = ImageChops.lighter(im, Image.open(p).convert("RGB"))
    sx, sy = im.width // 160, im.height // 212
    lit = [[im.getpixel((x * sx, y * sy)) != (0, 0, 0) for x in range(160)] for y in range(212)]
    # a dot row's two scanlines as one: line y counts if y or y + 1 is lit
    return [[a or b for a, b in zip(lit[y], lit[min(y + 1, 211)])] for y in range(212)]


def cell(lit, x0, y0, line, col):
    rows = []
    for r in range(5):
        y = y0 + (line * 6 + r) * 2
        rows.append("".join("#" if lit[y][x0 + col * 4 + i] else "." for i in range(3)))
    return GLYPHS.get(tuple(rows), "?")


def read(paths, x0=32):
    lit = load(paths)
    # the picture's top: try each start and keep the one with fewest unknown cells
    best = None
    for y0 in range(0, 60):
        if y0 + 78 * 2 > 212:
            break
        text = ["".join(cell(lit, x0, y0, l, c) for c in range(24)) for l in range(13)]
        known = sum(len(t) - t.count("?") - t.count(" ") for t in text)
        good = known - 4 * sum(t.count("?") for t in text)
        if best is None or good > best[0]:
            best = (good, text)
    return ["".join(SHOW.get(ch, ch) for ch in t) for t in best[1]]


if __name__ == "__main__":
    for line in read(sys.argv[1:]):
        print("|" + line + "|")
