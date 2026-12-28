#!/usr/bin/env python3
"""The report as a QR code: the tables src/rooms/code.inc and pack.inc use,
and the same code made here, for the tests.

    python3 tools/send.py OUT.inc

The code is version 7, level L, 45 squares across (tools/qr.py says how it is
made; both come from our Lot & Block). The console starts from the code of a
message with no 1 in it, and turns over a square for each 1.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import qr       # noqa: E402
import report   # noqa: E402

SITE = "HTTPS://REPORTS.RETROVERSE.STUDIO/"      # every cartridge has this in it, so it must not change
KIND = (7, "L")
N = 45
BLOCK, EC = 78, 20                              # two blocks, of so many bytes each and so many more to correct them
DOT = 1                                         # the code's first square in the 48 dots
WORDS = ["POINT YOUR PHONE AT THIS", "       FIRE: BACK       "]
qr.SITE = SITE


def message(text):
    """The 156 bytes of the message."""
    bits = qr.alnum(SITE) + qr.octets("#" + text)
    assert len(bits) + 4 <= 2 * BLOCK * 8, "too long for the code"
    bits += "0000"
    assert len(bits) % 8 == 0
    d = [int(bits[i:i + 8], 2) for i in range(0, len(bits), 8)]
    return d + [(0xEC, 0x11)[i % 2] for i in range(2 * BLOCK - len(d))]


def squares(text):
    """The code as rows of squares, True for dark."""
    return qr.code(KIND, qr.alnum(SITE) + qr.octets("#" + text))


def fixed():
    """The empty code, and which squares are not the message's: eyes, lines, level and version."""
    a, b = [], []
    keep, real = qr.number, qr.correction
    try:                                        # the message all 0 and all 1: what stays the same is fixed
        qr.correction = lambda p, n: [0] * n
        for out, v in ((a, "0" * 8), (b, "1" * 8)):
            qr.number = lambda n, bits, v=v: v if bits == 8 else keep(n, bits)
            out += qr.code(KIND, "")
    finally:
        qr.number, qr.correction = keep, real
    return a, [[p == q for p, q in zip(r, s)] for r, s in zip(a, b)]


def strips(rows):
    """Six strips of 8 dots, from the bottom row up."""
    out = [[] for _ in range(6)]
    for row in reversed(rows):
        line = [False] * DOT + list(row) + [False] * (48 - DOT - N)
        for s in range(6):
            out[s].append(sum(0x80 >> i for i in range(8) if line[s * 8 + i]))
    return out


def main(out):
    lines = ["; made by tools/send.py. Do not edit."]

    def table(name, values):
        lines.append(name)
        lines.extend("        .byte " + ",".join(map(str, values[i:i + 15])) for i in range(0, len(values), 15))

    base, still = fixed()
    assert sum(not v for r in still for v in r) == 8 * 2 * (BLOCK + EC)
    g = [1]
    for i in range(EC):
        g = [a ^ qr.mul(b, qr.EXP[i]) for a, b in zip(g + [0], [0] + g)]
    assert len(qr.alnum(SITE)) == 200           # the address, 25 whole bytes
    lines += [f"QR_N = {N}", f"QR_BLOCK = {BLOCK}", f"QR_EC = {EC}", f"QR_DOT = {DOT}", "PK_HEAD = 25",
              f"PK_EDITION = {report.EDITION}", f"PK_CHECK = {report.CHECK}", f'PK_GAME = "{report.GAME}"']
    lines.append("        MAC QR_BASE_TABLE")
    for i, s in enumerate(strips(base)):
        table(f"QBase{i}", s)
    lines += ["        ENDM", "        MAC QR_FIXED_TABLE"]
    for i, s in enumerate(strips(still)):
        table(f"QFix{i}", s)
    lines += ["        ENDM", "        MAC QR_WORDS_TABLE"]
    assert all(len(w) == 24 for w in WORDS)
    lines += [("CdText" if i == 0 else "      ") + f'  .byte "{w}"' for i, w in enumerate(WORDS)]
    lines += ["        ENDM", "        MAC QR_SUMS_TABLE"]
    table("QExp", [qr.EXP[i % 255] for i in range(256)])
    table("QLog", [qr.LOG.get(i, 0) for i in range(256)])
    lines += ["        ENDM", "        MAC PK_TABLE"]
    table("QGen", [qr.LOG[v] for v in g[1:]])
    table("PkHead", message("")[:25])
    lines += [f'PkSafe  .byte "{report.SAFE[:32]}"', f'        .byte "{report.SAFE[32:]}"', "        ENDM"]
    Path(out).write_text("\n".join(lines) + "\n")


if __name__ == "__main__":
    main(sys.argv[1])
