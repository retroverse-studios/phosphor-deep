#!/usr/bin/env python3
"""Compare the checker's screenshot of M0 with the picture the glyph data should give.

usage: verify_m0.py m0.png [message_index]
Prints the left edge of the 48-pixel block and every text row/column that differs.
"""
import sys
from pathlib import Path
from PIL import Image
sys.path.insert(0, str(Path(__file__).parent))
import mkfont as F

img = Image.open(sys.argv[1]).convert("RGB")
msg = int(sys.argv[2]) if len(sys.argv) > 2 else 1
sx, sy = img.width // 160, img.height // 212
lit = [[img.getpixel((x * sx, y * sy)) != (0, 0, 0) for x in range(160)] for y in range(212)]

def expected_rows():
    rows = [[F.FONT[ch] for ch in F.MESSAGES[msg].ljust(12)[:12]]]
    ms = {g[0]: g[1] for g in F.MAP.values()}; ms[" "] = F.MAP[0][1]
    ss = {g[0]: g[1] for g in F.STATUS.values()}; ss[" "] = F.STATUS[0][1]; ss["h"] = F.STATUS[7][1]
    rows += [[ms[c] for c in t] for t in F.TEST_MAP]
    rows += [[ss[c] for c in t] for t in F.TEST_STATUS]
    return rows

rows = expected_rows()
# find the top line and left edge from the first lit pixel of the message row
top = next(y for y in range(212) if any(lit[y]))
best = None
for x0 in range(30, 110):
    for y0 in range(top - 12, top + 1):
        bad = 0
        for k, glyphs in enumerate(rows):
            for r in range(5):
                for line in range(2):
                    y = y0 + k * 12 + 2 * r + line
                    if not 0 <= y < 212: bad += 99; continue
                    for c, g in enumerate(glyphs):
                        for px in range(4):
                            want = px < 3 and g[r][px] == "#"
                            if lit[y][x0 + 4 * c + px] != want: bad += 1
        if best is None or bad < best[0]: best = (bad, x0, y0)
bad, x0, y0 = best
print(f"block left edge x={x0}, first row y={y0}, wrong pixels={bad}")
for k, glyphs in enumerate(rows):
    cols = set()
    for r in range(5):
        for line in range(2):
            y = y0 + k * 12 + 2 * r + line
            for c, g in enumerate(glyphs):
                for px in range(4):
                    if lit[y][x0 + 4 * c + px] != (px < 3 and g[r][px] == "#"): cols.add(c)
    if cols: print(f"  row {k}: wrong columns {sorted(cols)}")
