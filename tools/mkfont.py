#!/usr/bin/env python3
"""Turn the 3x5 glyph drawings below into DASM tables for the M0 kernel.

The kernel draws 12 glyphs per line as 6 bytes, each byte holding two
3-pixel glyphs (bits 7-5 = left glyph, bits 3-1 = right glyph, bits 4 and 0
are the 1-pixel gaps). Every possible pair of glyphs is stored pre-drawn, so
the kernel only has to point at the right pair.

Pair "codes" are the low byte of the pair's address. Code c lives in charset
page (c mod 5), at offset c, so entries in one page never overlap, no entry
crosses a page (that would cost the kernel an extra cycle), and the kernel
finds the page with one lookup: Hi[c]. Codes run 0..251, so 4 of the 256
pairs are left out. They are pairs of glyphs that can never sit side by side
(two players, two stairs, two dragons, two doors).

Bytes inside an entry are stored bottom row first, because the kernel counts
its row index down from 4 to 0.

Outputs (into the folder given as the first argument):
  charset_map.inc     5 pages, map glyphs     (bank 1)
  charset_status.inc  5 pages, status glyphs  (bank 0)
  hitable.inc         256 bytes, code -> page offset (both banks)
  paircode.inc        256 bytes, (left*16+right) -> code (game bank)
  messages.inc        pre-drawn 12-character message bitmaps (bank 0)
"""
import sys
from pathlib import Path

# ---- 3x5 glyphs, top row first. '#' = pixel on. -------------------------

MAP = {  # slot: (name, rows)
    0:  ("blank", ["...", "...", "...", "...", "..."]),
    1:  (".",     ["...", "...", "...", "...", ".#."]),
    2:  ("#",     ["#.#", "###", "#.#", "###", "#.#"]),
    3:  ("-",     ["...", "...", "###", "...", "..."]),
    4:  ("|",     [".#.", ".#.", ".#.", ".#.", ".#."]),
    5:  ("+",     ["...", ".#.", "###", ".#.", "..."]),
    6:  (">",     ["#..", ".#.", "..#", ".#.", "#.."]),
    7:  ("@",     [".##", "#.#", "###", "#..", ".##"]),
    8:  ("$",     [".##", "##.", ".#.", ".##", "##."]),
    9:  ("!",     [".#.", ".#.", ".#.", "...", ".#."]),
    10: (")",     ["#..", ".#.", ".#.", ".#.", "#.."]),
    11: ("[",     ["##.", "#..", "#..", "#..", "##."]),
    12: ("r",     ["...", "#.#", "##.", "#..", "#.."]),
    13: ("k",     ["#..", "#.#", "##.", "#.#", "#.#"]),
    14: ("o",     ["...", ".#.", "#.#", "#.#", ".#."]),
    15: ("D",     ["##.", "#.#", "#.#", "#.#", "##."]),
}

# Status glyphs share slot numbers with the map set. Slots 5, 6, 7 and 15 are
# the "never paired with itself" slots, so they hold glyphs shown once.
STATUS = {
    0:  ("blank", ["...", "...", "...", "...", "..."]),
    1:  ("0", ["###", "#.#", "#.#", "#.#", "###"]),
    2:  ("1", [".#.", "##.", ".#.", ".#.", "###"]),
    3:  ("2", ["###", "..#", "###", "#..", "###"]),
    4:  ("3", ["###", "..#", ".##", "..#", "###"]),
    5:  (")", ["#..", ".#.", ".#.", ".#.", "#.."]),
    6:  (">", ["#..", ".#.", "..#", ".#.", "#.."]),
    7:  ("heart", ["#.#", "###", "###", ".#.", "..."]),
    8:  ("4", ["#.#", "#.#", "###", "..#", "..#"]),
    9:  ("5", ["###", "#..", "###", "..#", "###"]),
    10: ("6", ["###", "#..", "###", "#.#", "###"]),
    11: ("7", ["###", "..#", ".#.", ".#.", ".#."]),
    12: ("8", ["###", "#.#", "###", "#.#", "###"]),
    13: ("9", ["###", "#.#", "###", "..#", "###"]),
    14: ("[", ["##.", "#..", "#..", "#..", "##."]),
    15: ("$", [".##", "##.", ".#.", ".##", "##."]),
}

CHARSET_HI = 0xF2  # charset pages live at $F200-$F6FF in both banks

EXCLUDED = {(5, 5), (6, 6), (7, 7), (15, 15)}

# Letter font for pre-drawn messages (only used here, never in the ROM).
FONT = {
    " ": ["...", "...", "...", "...", "..."],
    "A": [".#.", "#.#", "###", "#.#", "#.#"],
    "B": ["##.", "#.#", "##.", "#.#", "##."],
    "C": [".##", "#..", "#..", "#..", ".##"],
    "D": ["##.", "#.#", "#.#", "#.#", "##."],
    "E": ["###", "#..", "##.", "#..", "###"],
    "F": ["###", "#..", "##.", "#..", "#.."],
    "G": [".##", "#..", "#.#", "#.#", ".##"],
    "H": ["#.#", "#.#", "###", "#.#", "#.#"],
    "I": ["###", ".#.", ".#.", ".#.", "###"],
    "J": ["..#", "..#", "..#", "#.#", ".#."],
    "K": ["#.#", "#.#", "##.", "#.#", "#.#"],
    "L": ["#..", "#..", "#..", "#..", "###"],
    "M": ["#.#", "###", "###", "#.#", "#.#"],
    "N": ["##.", "#.#", "#.#", "#.#", "#.#"],
    "O": [".#.", "#.#", "#.#", "#.#", ".#."],
    "P": ["##.", "#.#", "##.", "#..", "#.."],
    "Q": [".#.", "#.#", "#.#", "##.", ".##"],
    "R": ["##.", "#.#", "##.", "#.#", "#.#"],
    "S": [".##", "#..", ".#.", "..#", "##."],
    "T": ["###", ".#.", ".#.", ".#.", ".#."],
    "U": ["#.#", "#.#", "#.#", "#.#", "###"],
    "V": ["#.#", "#.#", "#.#", "#.#", ".#."],
    "W": ["#.#", "#.#", "###", "###", "#.#"],
    "X": ["#.#", "#.#", ".#.", "#.#", "#.#"],
    "Y": ["#.#", "#.#", ".#.", ".#.", ".#."],
    "Z": ["###", "..#", ".#.", "#..", "###"],
    "0": ["###", "#.#", "#.#", "#.#", "###"],
    "1": [".#.", "##.", ".#.", ".#.", "###"],
    "2": ["###", "..#", "###", "#..", "###"],
    "3": ["###", "..#", ".##", "..#", "###"],
    "4": ["#.#", "#.#", "###", "..#", "..#"],
    "5": ["###", "#..", "###", "..#", "###"],
    "6": ["###", "#..", "###", "#.#", "###"],
    "7": ["###", "..#", ".#.", ".#.", ".#."],
    "8": ["###", "#.#", "###", "#.#", "###"],
    "9": ["###", "#.#", "###", "..#", "###"],
    "!": [".#.", ".#.", ".#.", "...", ".#."],
    ".": ["...", "...", "...", "...", ".#."],
    ",": ["...", "...", "...", ".#.", "#.."],
    "'": [".#.", ".#.", "...", "...", "..."],
    "?": ["##.", "..#", ".#.", "...", ".#."],
    "-": ["...", "...", "###", "...", "..."],
    ":": ["...", ".#.", "...", ".#.", "..."],
    "/": ["..#", "..#", ".#.", "#..", "#.."],
}

MESSAGES = [
    "YOU HIT RAT.",
    "WELCOME!",
    "RAT BITES!",
    "THE RAT DIES",
    "GOING DOWN..",
    "YOU DIED.",
]


def bits(row):
    v = 0
    for ch in row:
        v = (v << 1) | (1 if ch == "#" else 0)
    return v


def pair_rows(left, right):
    """5 bytes, top row first, for two glyphs side by side."""
    return [(bits(left[r]) << 5) | (bits(right[r]) << 1) for r in range(5)]


def assign_codes():
    codes = {}
    c = 0
    for left in range(16):
        for right in range(16):
            if (left, right) in EXCLUDED:
                continue
            codes[(left, right)] = c
            c += 1
    assert c == 252, c
    return codes


def charset_pages(glyphs, codes):
    pages = [[0] * 256 for _ in range(5)]
    for (l, r), c in codes.items():
        rows = pair_rows(glyphs[l][1], glyphs[r][1])
        page = pages[c % 5]
        for i, b in enumerate(reversed(rows)):  # bottom row first
            assert page[c + i] == 0
            page[c + i] = b
    return pages


def fmt_bytes(data, per_line=16):
    out = []
    for i in range(0, len(data), per_line):
        out.append("    .byte " + ",".join(f"${b:02X}" for b in data[i:i + per_line]))
    return "\n".join(out)


def main(outdir):
    out = Path(outdir)
    codes = assign_codes()

    for name, glyphs in (("map", MAP), ("status", STATUS)):
        pages = charset_pages(glyphs, codes)
        text = [f"; generated by tools/mkfont.py - {name} glyph pairs, 5 pages"]
        for p, page in enumerate(pages):
            text.append(f"; page {p}")
            text.append(fmt_bytes(page))
        (out / f"charset_{name}.inc").write_text("\n".join(text) + "\n")

    hi = [CHARSET_HI + (c % 5) if c < 252 else CHARSET_HI for c in range(256)]
    (out / "hitable.inc").write_text(
        "; generated - code -> high byte of its glyph-pair entry\n"
        + fmt_bytes([h for h in hi]) + "\n")

    blank = codes[(0, 0)]
    pc = [codes.get((l, r), blank) for l in range(16) for r in range(16)]
    (out / "paircode.inc").write_text(
        "; generated - (left*16+right) -> pair code\n" + fmt_bytes(pc) + "\n")

    # Messages: 6 columns x 5 bytes each (bottom row first), 30 bytes per
    # message, 8 messages per page so no column crosses a page.
    lines = ["; generated - pre-drawn messages, 30 bytes each, 8 per page"]
    for i, msg in enumerate(MESSAGES):
        msg = msg.upper().ljust(12)[:12]
        if i % 8 == 0 and i:
            lines.append("    ALIGN 256")
        data = []
        for col in range(6):
            rows = pair_rows(FONT[msg[2 * col]], FONT[msg[2 * col + 1]])
            data += list(reversed(rows))
        lines.append(f"; {i}: \"{msg}\"")
        lines.append(fmt_bytes(data, 15))
    (out / "messages.inc").write_text("\n".join(lines) + "\n")

    # Test screen for M0: 13 map rows + 2 status rows, as glyph slot numbers.
    map_slot = {g[0]: s for s, g in MAP.items()}
    map_slot[" "] = 0
    status_slot = {g[0]: s for s, g in STATUS.items()}
    status_slot.update({" ": 0, "h": 7})
    rows = []
    for text in TEST_MAP:
        assert len(text) == 12, repr(text)
        rows.append([map_slot[ch] for ch in text])
    for text in TEST_STATUS:
        assert len(text) == 12, repr(text)
        rows.append([status_slot[ch] for ch in text])
    for row in rows:
        for c in range(0, 12, 2):
            assert (row[c], row[c + 1]) not in EXCLUDED, row
    lines = ["; generated - M0 test screen, glyph slot per cell, 15 rows x 12"]
    lines += ["    .byte " + ",".join(str(s) for s in row) for row in rows]
    (out / "testscreen.inc").write_text("\n".join(lines) + "\n")
    print(f"wrote tables to {out}")


TEST_MAP = [
    "            ",
    " ---------  ",
    " |.......|  ",
    " |..r....+##",
    " |...@...|  ",
    " |.$..!..|  ",
    " |....>..|  ",
    " ---+-----  ",
    "    #       ",
    "    ##  -+--",
    "     #  |..k",
    "     ###+.o.",
    "        |)[D",
]
TEST_STATUS = [  # h = heart
    "h14 >3 $120 ",
    ")4 [2 567890",
]


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else ".")
