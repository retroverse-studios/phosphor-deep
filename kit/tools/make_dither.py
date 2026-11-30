"""Write the kit's dither table as dasm source.

    python3 tools/make_dither.py OUT.inc

Dither: 17 levels x 4 rows, for DrawCell's shaded squares. A byte per row,
the 4-dot pattern twice, from a 4 x 4 ordered (Bayer) dither: a dot is lit
when the level is above its place in the matrix. Level 0 is empty, 16 solid.
"""
import sys

BAYER = [[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]]

with open(sys.argv[1], "w") as f:
    f.write("; made by the kit's tools/make_dither.py. Do not edit.\nDither\n")
    for level in range(17):
        rows = []
        for r in range(4):
            nyb = sum(1 << (3 - x) for x in range(4) if level > BAYER[r][x])
            rows.append(nyb << 4 | nyb)
        f.write("        .byte " + ",".join(f"${b:02X}" for b in rows) + f"   ; level {level}\n")
