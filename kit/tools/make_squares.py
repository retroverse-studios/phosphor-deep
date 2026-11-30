"""Write the quarter-square tables for MulQS (src/mul.inc) as dasm source.

    python3 tools/make_squares.py OUT.inc

Four tables of 512 bytes, each starting on a page: 2K in all.
"""
import sys

sq = [n * n // 4 for n in range(512)]
ng = [(n - 255) * (n - 255) // 4 for n in range(512)]
with open(sys.argv[1], "w") as f:
    f.write("; made by the kit's tools/make_squares.py. Do not edit. Must start on a page.\n")
    for name, tab, part in (("SqLo", sq, 0), ("SqHi", sq, 8), ("NgLo", ng, 0), ("NgHi", ng, 8)):
        f.write(f"{name}\n")
        for i in range(0, 512, 16):
            f.write("        .byte " + ",".join(f"${(v >> part) & 0xFF:02X}" for v in tab[i:i + 16]) + "\n")
