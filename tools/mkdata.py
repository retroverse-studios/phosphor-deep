#!/usr/bin/env python3
"""Tables for Phosphor Deep.

    python3 tools/mkdata.py font OUT.inc     the text font (kit format, one glyph changed)
    python3 tools/mkdata.py data OUT.inc     the game's tables and constants
    python3 tools/mkdata.py text OUT.inc     the text slice's: glyphs, messages, status, tombstone
    python3 tools/mkdata.py turn OUT.inc     the turn's slice's: monsters, terrain
    python3 tools/mkdata.py gen OUT.inc      the level slice's: monsters by depth

The font is the lab kit's, with one change: the backslash slot (ASCII 92)
draws a vertical bar, because the kit's font stops at ASCII 95 and has no '|'.
The game uses code 92 for a room's side wall.

Tiles in the map are one byte: bits 0-3 terrain, bits 4-6 the room (7 = none,
a corridor), bit 7 seen. The cartridge makes each level itself
(src/rooms/gen.inc; tools/gen.py is its model).

The monsters live in the same RAM, in the columns the level doesn't use:
monster n's field f is at column MON_COL + n of row f (F_X ... F_FLAGS).

Text lines (the messages, the status line, the tombstone) are templates,
expanded as they are drawn: a, b ... k are digits of the player's numbers
(PLACE), n is the name of the monster the message is about (MNAME), and a
zero ends the line, the rest blank.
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
    ("<", "<"),   # 7 stairs up, where the player came in (on level 1, the way out)
    ("$", "$"),   # 8 gold
    ("!", "!"),   # 9 potion
    (")", ")"),   # 10 sword: attack + 1
    ("[", "["),   # 11 armour: defence + 1
    ("*", "*"),   # 12 the treasure, on the last level in place of the stairs down
]
PASSABLE = {".", "#", "+", ">", "<", "$", "!", ")", "[", "*"}
# Codes from T_GOLD up are things to pick up: shown only while the player is
# in their room.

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

# The monsters: name, letter, HP, attack, defence (the spec's table). The
# wraith and the dragon are never drawn by depth: the dragon sleeps on the
# stairs down of level DRAGON_DEPTH, in their room's place, and wraiths rise
# on the way back up with the treasure (CLIMB_CHANCE).
MONSTERS = [
    ("RAT", "R", 3, 1, 0),
    ("KOBOLD", "K", 5, 2, 0),
    ("SNAKE", "S", 6, 3, 1),
    ("ORC", "O", 10, 4, 1),
    ("ZOMBIE", "Z", 16, 4, 2),
    ("WRAITH", "W", 11, 8, 2),
    ("DRAGON", "D", 35, 6, 2),
]
# What a kill adds to the player's most HP (and HP): the tougher, the more.
# Balanced by simulation (whole games in tools/rules.py with a bot).
MON_GAIN = [1, 1, 2, 2, 3, 0, 3]
# With the treasure, a level entered again stirs: its monsters wake, and
# each empty place (not the room the player comes in to) gets a wraith, a
# chance of CLIMB_CHANCE in 8. Wraiths are worth no HP: the climb can't be
# farmed. Balanced by simulation: about 3 in 10 bots with the treasure die.
CLIMB_CHANCE = 4
HP_MAX = 99
WRAITH, DRAGON = 5, 6
DRAGON_DEPTH, LAST_DEPTH = 8, 9   # the dragon's level; the treasure's, with no stairs down
TREASURE = 0x1000                 # gold the treasure is worth (BCD)
# By depth 0-9: the chance (in 8) of a room getting a monster, and the kinds
# it may be, the first and how many.
MON_CHANCE = [4, 4, 4, 5, 5, 6, 6, 6, 7, 7]
MON_FIRST = [0, 0, 0, 0, 1, 2, 2, 3, 3, 3]
MON_KINDS = [2, 2, 2, 3, 3, 3, 3, 2, 2, 2]
NMON = 6                 # one a room
MON_COL = 24             # monster n's fields: column MON_COL + n
FIELDS = ["F_X", "F_Y", "F_KIND", "F_HP", "F_FLAGS"]
AWAKE, SHOWN = 1, 2      # the flags
# Each level is kept in cartridge RAM bank DEPTH. Row REC_ROW is its record:
# the rooms (RoomX0, RoomY0, RoomX1, RoomY1, six each), where the stairs down
# and up are, and the seed it was made from.
REC_ROW, REC_DOWN, REC_SEED, REC_UP = 11, 24, 26, 28
P_ATK, P_DEF = 3, 1      # the player's attack and defence at the start
GEAR_MAX = 9             # and the most each can be

# name: text
MESSAGES = [
    ("WELCOME", "WELCOME, ADVENTURER!"),
    ("NONE", ""),
    ("GOLD", "YOU FIND 10 GOLD PIECES."),
    ("STAIRS", "STAIRS. FIRE TO DESCEND."),
    ("DOWN", "YOU GO DOWN THE STAIRS."),
    ("HEAL", "YOU FEEL BETTER."),
    ("PAUSED", "PAUSED. B/W TO COLOUR."),
    ("HIT", "YOU HIT THE n."),
    ("KILL", "YOU KILL THE n."),
    ("HURT", "THE n HITS YOU."),
    ("DIE", "YOU DIE. PRESS FIRE."),
    ("SWORD", "A SWORD: ATTACK UP TO j."),
    ("ARMOUR", "ARMOUR: DEFENCE UP TO k."),
    ("BELOW", "THE TREASURE IS BELOW."),
    ("UPSTAIRS", "STAIRS. FIRE TO CLIMB."),
    ("OUT", "DAYLIGHT! FIRE TO LEAVE."),
    ("TREASURE", "THE TREASURE! CLIMB OUT!"),
    ("CLIMB", "YOU CLIMB. THE DEAD RISE"),
    ("WIN", "YOU ESCAPE! PRESS FIRE."),
]
# Status line. Digits come from BCD variables: a,b = HP, c,d = max HP,
# e-h = gold, i = depth, j = attack, k = defence.
STATUS = "HPab/cd $efgh )j [k DL i"
PLACE = {ch: i + 1 for i, ch in enumerate("abcdefghijk")}
NAME = 15                # n: the monster's name
# The death screen, over the level's 11 lines.
TOMB = [
    "",
    "         ________",
    "        |        |",
    "        |  REST  |",
    "        |   IN   |",
    "        |  PEACE |",
    "        |        |",
    "        |  $efgh |",
    "        | DLVL i |",
    "     ___|________|___",
    "   KILLED BY THE n",
]
# The win screen, the same way.
WIN = [
    "",
    "          .  |  .",
    "           .---.",
    "       -- (  *  ) --",
    "           '---'",
    "          '  |  '",
    "",
    "   OUT OF THE DEEP AND",
    "   INTO THE DAYLIGHT,",
    "   WITH THE TREASURE",
    "   AND $efgh IN GOLD.",
]


def template(text):
    """A text line as bytes: placeholders, '|' as the font has it, a 0 last."""
    assert len(text.replace("n", "ZOMBIE")) <= 24, text
    out = []
    for c in text:
        out.append(NAME if c == "n" else PLACE.get(c) or ord(VBAR if c == "|" else c))
    return ",".join(map(str, out + [0]))


def expand(text, name="", values=None):
    """What a template shows (24 characters), as the cartridge expands it."""
    s = ""
    for c in text:
        s += name if c == "n" else values[c] if c in PLACE else c
    return s.ljust(24)[:24]


def write_font(out):
    make_font.G[VBAR] = [".#.", ".#.", ".#.", ".#.", ".#."]
    make_font.main(out)


def write_data(out):
    lines = ["; made by tools/mkdata.py. Do not edit."]
    lines.append(f"LEVEL_W = {W}\nLEVEL_H = {H}")
    lines.append("; terrain codes")
    names = ["T_ROCK", "T_FLOOR", "T_CORR", "T_HWALL", "T_VWALL", "T_DOOR", "T_STAIRS", "T_UP", "T_GOLD",
             "T_POTION", "T_SWORD", "T_ARMOUR", "T_TREASURE"]
    assert len(names) == len(TERRAIN)
    lines += [f"{n} = {i}" for i, n in enumerate(names)]
    lines.append("; 1 if the player may walk onto the terrain")
    lines.append("Passable .byte " + ",".join("1" if m in PASSABLE else "0" for m, _ in TERRAIN))
    lines.append("; the monsters")
    lines.append(f"NMON = {NMON}\nMON_COL = {MON_COL}\nAWAKE = {AWAKE}\nSHOWN = {SHOWN}")
    lines.append(f"REC_ROW = {REC_ROW}\nREC_DOWN = {REC_DOWN}\nREC_SEED = {REC_SEED}\nREC_UP = {REC_UP}")
    lines.append(f"P_ATK = {P_ATK}\nP_DEF = {P_DEF}\nGEAR_MAX = {GEAR_MAX}")
    lines.append(f"WRAITH = {WRAITH}\nCLIMB_CHANCE = {CLIMB_CHANCE}")
    lines.append(f"DRAGON = {DRAGON}\nDRAGON_DEPTH = {DRAGON_DEPTH}\nLAST_DEPTH = {LAST_DEPTH}\nTREASURE = ${TREASURE:04X}")
    lines += [f"{f} = {i}" for i, f in enumerate(FIELDS)]
    lines.append(f"NAME_CH = {NAME}")
    lines += [f"MSG_{name} = {i}" for i, (name, _) in enumerate(MESSAGES)]
    Path(out).write_text("\n".join(lines) + "\n")


def write_text(out):
    lines = ["; made by tools/mkdata.py. Do not edit. The text slice's tables."]
    lines.append("; screen character for each terrain code")
    lines.append("Glyph   .byte " + ",".join(str(ord(s)) for _, s in TERRAIN))
    lines.append("MonGlyph .byte " + ",".join(str(ord(m[1])) for m in MONSTERS))
    lines.append("NameAt  .byte " + ",".join(str(sum(len(n) + 1 for n, *_ in MONSTERS[:i])) for i in range(len(MONSTERS))))
    lines.append("Names   .byte " + ",".join(",".join(str(ord(c)) for c in n) + ",0" for n, *_ in MONSTERS))
    lines.append("; text lines: templates (see above)")
    lines.append("MsgLo   .byte " + ",".join(f"<Msg{i}" for i in range(len(MESSAGES))))
    lines.append("MsgHi   .byte " + ",".join(f">Msg{i}" for i in range(len(MESSAGES))))
    for i, (name, m) in enumerate(MESSAGES):
        lines.append(f"Msg{i}    .byte {template(m)}")
    assert len(STATUS) == 24
    lines.append("StatusT .byte " + template(STATUS))
    screens = TOMB + WIN                  # by RST: 2 the tombstone, 3 the win
    assert len(TOMB) == len(WIN) == 11
    lines.append("TombLo  .byte " + ",".join(f"<Tomb{i}" for i in range(len(screens))))
    lines.append("TombHi  .byte " + ",".join(f">Tomb{i}" for i in range(len(screens))))
    for i, t in enumerate(screens):
        lines.append(f"Tomb{i}   .byte {template(t)}")
    Path(out).write_text("\n".join(lines) + "\n")


def write_turn(out):
    lines = ["; made by tools/mkdata.py. Do not edit. The turn's slice's tables."]
    lines.append("; 1 if a monster may walk onto the terrain")
    lines.append("Walkable .byte " + ",".join("1" if m in PASSABLE else "0" for m, _ in TERRAIN))
    for i, name in ((3, "MonAtk"), (4, "MonDef")):
        lines.append(f"{name.ljust(8)}.byte " + ",".join(str(m[i]) for m in MONSTERS))
    assert len(MON_GAIN) == len(MONSTERS) and max(MON_GAIN) < 10
    lines.append("MonGain .byte " + ",".join(map(str, MON_GAIN)))
    Path(out).write_text("\n".join(lines) + "\n")


def write_gen(out):
    lines = ["; made by tools/mkdata.py. Do not edit. The level slice's tables."]
    lines.append("MonHP   .byte " + ",".join(str(m[2]) for m in MONSTERS))
    lines.append("; by depth 0-9")
    lines.append("MonChance .byte " + ",".join(map(str, MON_CHANCE)))
    lines.append("MonFirst .byte " + ",".join(map(str, MON_FIRST)))
    lines.append("MonKinds .byte " + ",".join(map(str, MON_KINDS)))
    Path(out).write_text("\n".join(lines) + "\n")


if __name__ == "__main__":
    {"font": write_font, "data": write_data, "text": write_text, "turn": write_turn, "gen": write_gen}[sys.argv[1]](sys.argv[2])
