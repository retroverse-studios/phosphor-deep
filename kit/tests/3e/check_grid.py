"""Compare two consecutive screenshots of gridtest.bin with grid_picture.py.

    python3 check_grid.py EVEN.png ODD.png

Lays the two frames over each other, finds the picture by its border, and
checks all 7,680 cells: lit where the picture says, dark where it does not.
Works on the checker's pictures (160 wide, a line a row) and Gopher2600's
(scaled), by sampling the middle of each cell.
"""
import sys
from PIL import Image
import grid_picture as gp


def lit_mask(path):
    im = Image.open(path).convert("RGB")
    w, h = im.size
    px = im.load()
    return w, h, [[sum(px[x, y]) > 150 for x in range(w)] for y in range(h)]


def main():
    w, h, a = lit_mask(sys.argv[1])
    _, _, b = lit_mask(sys.argv[2])
    both = [[a[y][x] or b[y][x] for x in range(w)] for y in range(h)]
    ys = [y for y in range(h) if any(both[y])]
    xs = [x for x in range(w) if any(both[y][x] for y in range(h))]
    top, bottom, left, right = ys[0], ys[-1], xs[0], xs[-1]
    cw = (right - left + 1) / gp.COLS
    ch = (bottom - top + 1) / gp.ROWS
    bad = []
    for r in range(gp.ROWS):
        for c in range(gp.COLS):
            got = both[int(top + (r + 0.5) * ch)][int(left + (c + 0.5) * cw)]
            if got != gp.lit(r, c):
                bad.append((r, c, got))
    print(f"picture at x {left}-{right}, y {top}-{bottom}: cell {cw:.2f} x {ch:.2f} pixels")
    if bad:
        print(f"FAIL: {len(bad)} of 7680 cells wrong, first few (row, col, lit): {bad[:8]}")
        sys.exit(1)
    print("PASS: all 7680 cells match")


if __name__ == "__main__":
    main()
