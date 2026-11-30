#!/usr/bin/env python3
"""Pictures for the M1 flicker test: the test level as the game shows it,
24 characters by 13 lines in the kit's font, as two 96 by 80 bitmaps in the
kit's layout (twelve 8-dot column arrays, three to a page, row 79 first).

    python3 m1/mkpic.py m1/pic.inc

Picture 0 is for the scanline mode, picture 1 for the flicker mode; only
their message lines differ.
"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "kit" / "tools"))
sys.path.insert(0, str(ROOT / "tools"))
import make_font  # noqa: E402
import mkdata  # noqa: E402

make_font.G["|"] = [".#.", ".#.", ".#.", ".#.", ".#."]

STATUS = "HP 12/12  $0010  DLVL 1 "
MESSAGES = ["SCANLINES. FIRE: FLICKER", "FLICKER. FIRE: SCANLINES"]


def screen(message):
    lines = [message.ljust(24)] + list(mkdata.LEVEL) + [STATUS]
    assert len(lines) == 13 and all(len(l) == 24 for l in lines)
    dots = [[0] * 96 for _ in range(80)]
    for li, text in enumerate(lines):
        for ci, ch in enumerate(text):
            glyph = make_font.G[ch]
            for r, bits in enumerate(glyph):
                for c, b in enumerate(bits):
                    if b == "#":
                        dots[6 * li + r][4 * ci + c] = 1
    return dots


def columns(dots):
    """Twelve arrays of 80 bytes, index y = row 79 - y, bit 7 leftmost."""
    cols = []
    for k in range(12):
        arr = []
        for y in range(80):
            row = dots[79 - y]
            byte = 0
            for b in range(8):
                byte |= row[8 * k + b] << (7 - b)
            arr.append(byte)
        cols.append(arr)
    return cols


def main(out):
    lines = ["; made by m1/mkpic.py. Do not edit."]
    for p, msg in enumerate(MESSAGES):
        cols = columns(screen(msg))
        for page in range(4):
            lines.append("        ALIGN 256")
            for j in range(3):
                k = 3 * page + j
                lines.append(f"P{p}C{k}")
                arr = cols[k]
                for i in range(0, 80, 16):
                    lines.append("        .byte " + ",".join(f"${b:02X}" for b in arr[i:i + 16]))
                if j < 2:
                    lines.append("        .byte 0")
    Path(out).write_text("\n".join(lines) + "\n")


if __name__ == "__main__":
    main(sys.argv[1])
