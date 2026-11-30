#!/usr/bin/env python3
"""Tables for Phosphor Deep.

    python3 tools/mkdata.py font OUT.inc     the text font (kit format, one glyph changed)
    python3 tools/mkdata.py data OUT.inc     terrain tables, messages, status line

The font is the lab kit's, with one change: the backslash slot (ASCII 92)
draws a vertical bar, because the kit's font stops at ASCII 95 and has no '|'.
The game uses code 92 for a room's side wall.

Tiles in the map are one byte: bits 0-3 terrain, bits 4-6 the room (7 = none,
a corridor), bit 7 seen. The cartridge makes each level itself
(src/rooms/gen.inc; tools/gen.py is its model).
"""
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "kit" / "tools"))
import make_font  # noqa: E402  (the kit's font)

VBAR = "\\"  # the font slot that draws '|'

# terrain code: (map character, screen character)
TERRAIN = [
    (" ", " "),   # 0 rock / nothing
    (".", "."),   # 1 floor
    ("#", "#"),   # 2 corridor
    ("-", "-"),   # 3 top or bottom wall
    ("|", VBAR),  # 4 side wall
    ("+", "+"),   # 5 door
    (">", ">"),   # 6 stairs down
    ("$", "$"),   # 7 gold
    ("!", "!"),   # 8 potion
]
PASSABLE = {".", "#", "+", ">", "$", "!"}

W, H = 24, 11
# The hand-made level of prototypes 1-3, which played on every floor. Only
# m1's picture uses it now.
LEVEL = [
    "------   -------  ------",
    "|....+###+.....|  |....|",
    "|.@..|   |..$..+##+....|",
    "--+---   ---+---  |..>.|",
    "  #         #     --+---",
    "  #   ----- #       #   ",
    "  ####+...| #       #   ",
    "      |...+##   ----+-- ",
    "      |.$.|     |.....| ",
    "      -----     |..!..| ",
    "                ------- ",
]

MESSAGES = [
    "WELCOME, ADVENTURER!",
    "",
    "YOU FIND 10 GOLD PIECES.",
    "STAIRS. FIRE TO DESCEND.",
    "YOU GO DOWN THE STAIRS.",
    "YOU FEEL BETTER.",
    "PAUSED. B/W TO COLOUR.",
]
# Status line. Digits come from BCD variables: a,b = HP, c,d = max HP,
# e-h = gold, i = depth.
STATUS = "HP ab/cd  $efgh  DLVL i "
PLACE = {ch: i + 1 for i, ch in enumerate("abcdefghi")}


def write_font(out):
    make_font.G[VBAR] = [".#.", ".#.", ".#.", ".#.", ".#."]
    make_font.main(out)


def write_data(out):
    lines = ["; made by tools/mkdata.py. Do not edit."]
    lines.append(f"LEVEL_W = {W}\nLEVEL_H = {H}")
    lines.append("; terrain codes")
    names = ["T_ROCK", "T_FLOOR", "T_CORR", "T_HWALL", "T_VWALL", "T_DOOR", "T_STAIRS", "T_GOLD", "T_POTION"]
    lines += [f"{n} = {i}" for i, n in enumerate(names)]
    lines.append("; screen character for each terrain code")
    lines.append("Glyph   .byte " + ",".join(str(ord(s)) for _, s in TERRAIN))
    lines.append("; 1 if the player may walk onto the terrain")
    lines.append("Passable .byte " + ",".join("1" if m in PASSABLE else "0" for m, _ in TERRAIN))
    lines.append("; messages, 24 characters each")
    lines.append("MsgLo   .byte " + ",".join(f"<Msg{i}" for i in range(len(MESSAGES))))
    lines.append("MsgHi   .byte " + ",".join(f">Msg{i}" for i in range(len(MESSAGES))))
    for i, m in enumerate(MESSAGES):
        assert len(m) <= 24, m
        lines.append(f'Msg{i}    .byte "{m.ljust(24)}"')
    lines.append("MSG_WELCOME = 0\nMSG_NONE = 1\nMSG_GOLD = 2\nMSG_STAIRS = 3\nMSG_DOWN = 4\nMSG_HEAL = 5\nMSG_PAUSED = 6")
    assert len(STATUS) == 24
    lines.append("; status line: a byte under 16 is a digit placeholder (StatDigit)")
    lines.append("StatusT .byte " + ",".join(str(PLACE.get(c, ord(c))) for c in STATUS))
    Path(out).write_text("\n".join(lines) + "\n")


if __name__ == "__main__":
    {"font": write_font, "data": write_data}[sys.argv[1]](sys.argv[2])
