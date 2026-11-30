#!/usr/bin/env python3
"""Check the M1 test ROM's pictures dot for dot against m1/mkpic.py.

    python3 m1/verify.py SCAN.png FLICK_A.png FLICK_B.png

SCAN.png is one frame in scanline mode: it alone must hold the whole
picture, even strips on each row's top line and odd strips on its bottom
line. FLICK_A/B are two frames in flicker mode, which together must hold it.
The checker's screenshots are 640 by 424: 4 by 2 for each dot of 160 by 212.
"""
import sys
from pathlib import Path

from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent))
import mkpic  # noqa: E402

X0, Y0 = 32, 16                 # the picture's left edge and top line


def lit(im, x, line):
    return im.getpixel((4 * x + 1, 2 * line))[1] > 100


def grab(im, which):
    """which(row, strip) -> the scanline (0 top, 1 bottom) to read that strip from."""
    return [[1 if lit(im, X0 + c, Y0 + 2 * r + which(r, c // 8)) else 0 for c in range(96)]
            for r in range(80)]


def stray(im, want_lines):
    """Lit dots outside the picture area, or on scanlines that should be empty."""
    n = 0
    for line in range(212):
        for x in range(160):
            if lit(im, x, line) and not (X0 <= x < X0 + 96 and line in want_lines):
                n += 1
    return n


def compare(name, got, want):
    bad = [(r, c) for r in range(80) for c in range(96) if got[r][c] != want[r][c]]
    print(f"{name}: {'OK' if not bad else f'{len(bad)} dots wrong, first {bad[:5]}'}")
    return not bad


def main(scan, fa, fb):
    ok = True
    s = Image.open(scan).convert("RGB")
    want = mkpic.screen(mkpic.MESSAGES[0])
    ok &= compare("scanlines, one frame", grab(s, lambda r, k: k & 1), want)
    print(f"  stray dots: {stray(s, range(Y0, Y0 + 160))}")
    # nothing even on a bottom line or odd on a top line
    wrong = sum(1 for r in range(80) for c in range(96)
                if lit(s, X0 + c, Y0 + 2 * r + 1 - ((c // 8) & 1)))
    print(f"  dots on the wrong line of their row: {wrong}")
    ok &= wrong == 0
    want = mkpic.screen(mkpic.MESSAGES[1])
    a, b = Image.open(fa).convert("RGB"), Image.open(fb).convert("RGB")
    both = [[ga | gb for ga, gb in zip(ra, rb)] for ra, rb in zip(grab(a, lambda r, k: 0), grab(b, lambda r, k: 0))]
    ok &= compare("flicker, two frames", both, want)
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main(*sys.argv[1:4])
