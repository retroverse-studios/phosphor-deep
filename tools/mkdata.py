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

# The monsters: name (9 letters at most), letter, HP, attack, defence. Only
# the first seven are drawn by row (MON_FIRST, MON_KINDS). The rest belong
# to dungeons (DUNGEONS): the risen dead, who rise on the way back up with a
# shard or the Phosphor, and each dungeon's guardian, asleep on the stairs
# down of its guard floor (the dragon) or on the shard (the others). A
# guardian has its kin's letter, as in NetHack; messages say which it is.
MONSTERS = [
    ("RAT", "R", 3, 1, 0),
    ("KOBOLD", "K", 5, 2, 0),
    ("SNAKE", "S", 6, 3, 1),
    ("ORC", "O", 10, 4, 1),
    ("ZOMBIE", "Z", 16, 5, 2),
    ("BUGBEAR", "B", 20, 8, 3),       # 5, 6: the Ember Waste's and the Deep's own
    ("HELLHOUND", "H", 18, 9, 3),
    ("WRAITH", "W", 12, 11, 3),
    ("DRAGON", "D", 42, 13, 4),
    ("GHOST", "G", 5, 4, 0),          # the green vale's risen
    ("GHOUL", "U", 8, 6, 1),          # the amber hills'
    ("RAT KING", "R", 10, 3, 1),      # the guardians
    ("SERPENT", "S", 17, 5, 1),
    ("CHIEFTAIN", "K", 19, 6, 2),
    ("WARLORD", "O", 22, 7, 3),
    ("LICH", "L", 26, 10, 3),
    ("TROLL", "T", 39, 11, 4),
]
NAME_MAX = 9
# What a kill adds to the player's most HP (and HP): only a guardian's. The
# hero grows by the guardians' HP and the shards' light (each adds 1 to
# attack and defence): steady growth, whatever a floor happens to hold.
# Balanced by simulating whole campaigns (tools/rules.py, a bot, the six
# dungeons in the road's order and then the Deep, a death a retry from the
# last password): the first try at a dungeon succeeds about 9 times in 10
# in the vale, 7-9 in the hills, 6-8 in the Waste, and 3 in the Deep.
MON_GAIN = [0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 3, 3, 4, 4, 5, 5]
SHARD_GAIN = 1                    # attack and defence a shard adds
# With the treasure, a level entered again stirs: its monsters wake, and
# each empty place (not the room the player comes in to) gets a wraith, a
# chance of CLIMB_CHANCE in 8. Wraiths are worth no HP: the climb can't be
# farmed. Balanced by simulation: about 3 in 10 bots with the treasure die.
CLIMB_CHANCE = 4
HP_MAX = 99
NAMES = [m[0] for m in MONSTERS]
ZOMBIE, WRAITH, DRAGON, GHOST, GHOUL = (NAMES.index(n) for n in ("ZOMBIE", "WRAITH", "DRAGON", "GHOST", "GHOUL"))
RAT_KING, SERPENT, CHIEFTAIN, WARLORD, LICH, TROLL = (
    NAMES.index(n) for n in ("RAT KING", "SERPENT", "CHIEFTAIN", "WARLORD", "LICH", "TROLL"))
DRAGON_DEPTH, LAST_DEPTH = 8, 9   # the Deep's dragon's level; its last, with no stairs down
TREASURE = 0x1000                 # gold the Phosphor is worth (BCD)
# By row 0-10 (a dungeon's floor plus its ROW_ADD): the chance (in 8) of a
# room getting a monster, and the kinds it may be, the first and how many.
MON_CHANCE = [4, 4, 4, 5, 5, 6, 6, 6, 7, 7, 7, 7]
MON_FIRST = [0, 0, 0, 1, 2, 2, 3, 3, 4, 4, 5, 5]
MON_KINDS = [2, 2, 3, 3, 2, 3, 2, 2, 2, 3, 2, 2]
ROW_MAX = 11
# How the things on a floor are placed: each, in turn, in a random room of
# THING_ROOMS (6 are real rooms; a number past them means none this time).
THINGS = [("T_GOLD", 6), ("T_GOLD", 6), ("T_POTION", 8), ("T_SWORD", 48), ("T_ARMOUR", 48)]

# The world: three regions, two dungeons in each, and the Phosphor Deep.
REGIONS = ["THE GREEN VALE", "THE AMBER HILLS", "THE EMBER WASTE", "FAR BEYOND THE WASTE"]
# Each dungeon: name, region, floors, ROW_ADD (its floors' monsters are those
# of row floor + ROW_ADD), guardian, guard floor (0: the last, on the shard),
# the risen dead, their chance in 8 for each empty room, the screen colour (0:
# by depth, as the Deep glows hotter), and the prize (BCD hundreds of gold).
# The six lesser dungeons are the same place every visit: each floor is made
# from FLOOR_SEEDS. The Deep is new every time.
DUNGEONS = [
    ("THE OLD BARROW", 0, 4, 0, RAT_KING, 0, GHOST, 3, 0xCA, 0x01),
    ("THE SUNKEN WELL", 0, 4, 1, SERPENT, 0, GHOST, 3, 0xC8, 0x01),
    ("THE COPPER MINE", 1, 5, 2, CHIEFTAIN, 0, GHOUL, 3, 0x2A, 0x01),
    ("THE GOBLIN WARREN", 1, 5, 3, WARLORD, 0, GHOUL, 4, 0x28, 0x01),
    ("THE ASH CRYPT", 2, 6, 4, LICH, 0, ZOMBIE, 4, 0x46, 0x01),
    ("THE BLACK KEEP", 2, 6, 5, TROLL, 0, ZOMBIE, 4, 0x44, 0x01),
    ("THE PHOSPHOR DEEP", 3, 9, 3, DRAGON, DRAGON_DEPTH, WRAITH, 4, 0, 0x10),
]
DEEP = 6
# The Deep's screen colour, floor 1 to 9: green, then amber, then red.
DEEP_COLOURS = [0xCA, 0xCA, 0xC8, 0x2A, 0x2A, 0x28, 0x46, 0x44, 0x42]
SHARDS_NEEDED = 4                 # shards that open the Deep; each more holds back a wraith in 8
FLOORS_MAX = 6                    # of a lesser dungeon


def floor_seed(d, f):
    """The seed of lesser dungeon d's floor f (1 on): fixed, never 0."""
    return FLOOR_SEEDS[d * FLOORS_MAX + f - 1]


# Chosen once at random and kept (tests/levels.py checks every one makes a
# good level).
FLOOR_SEEDS = [
    0x5A1E, 0x93C4, 0x2D77, 0xE0B9, 0x4F12, 0x7A63,
    0xB835, 0x1C9A, 0x66F0, 0xD4E7, 0x3B58, 0x8E21,
    0x0F6D, 0xC24B, 0x59A3, 0xA7D6, 0x3418, 0xE96C,
    0x7215, 0x1BE8, 0xC63F, 0x4D92, 0x8A07, 0x25CB,
    0xF3A1, 0x6E54, 0x19BD, 0xB27A, 0x5C08, 0x84E3,
    0x2A9F, 0xD761, 0x48C5, 0x9B3E, 0x63D2, 0x0E87,
]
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
    ("BELOW", "THE SHARD IS BELOW."),
    ("BELOWP", "THE PHOSPHOR IS BELOW."),
    ("SHARD", "A SHARD! NOW CLIMB OUT."),
    ("UPSTAIRS", "STAIRS. FIRE TO CLIMB."),
    ("OUT", "DAYLIGHT! FIRE TO LEAVE."),
    ("TREASURE", "THE PHOSPHOR! CLIMB OUT!"),
    ("CLIMB", "YOU CLIMB. THE DEAD RISE"),
    ("WIN", "YOU ESCAPE! PRESS FIRE."),
    ("INTO", "INTO THE DARK YOU GO."),
]
# The messages that say what to do, not what happened: yellow, where the rest
# are white (tools/mkrows.py).
DOES = {"STAIRS", "PAUSED", "DIE", "UPSTAIRS", "OUT", "WIN"}
# Status line. Digits come from BCD variables: a,b = HP, c,d = max HP,
# e-h = gold, i = depth, j = attack, k = defence.
STATUS = "HPab/cd $efgh )j [k DL i"
PLACE = {ch: i + 1 for i, ch in enumerate("abcdefghijklm")}   # l: floors, m: shards (the map)
# The world map's lines: the region, the dungeon, what it is (open,
# conquered or sealed), and the hero.
MAP_OPEN = "l FLOORS. FIRE TO ENTER."
MAP_DONE = "CONQUERED. SHARD TAKEN."
MAP_SEALED = "SEALED. BRING 4 SHARDS."
MAP_STATUS = "HPab/cd $efgh )j [k  *m"
# q-x: the password's eight letters (PWBUF, tools/password.py)
PASSWORD = {ch: 16 + i for i, ch in enumerate("qrstuvwx")}
MAP_PASS = "PASSWORD: qrst uvwx"
MAP_CODE = "FIRE AGAIN FOR A REPORT"  # above it, in the region's place
HINT = "PUSH RIGHT FOR A REPORT"      # the tombstone's first line, and the win screen's
# The CONTINUE screen, by line: the message on line 0 (MSG), the password on
# line 5, a ^ under the letter being changed on line 6, the keys under it.
PASS_SCREEN = {5: "  PASSWORD: qrst uvwx", 9: "UP OR DOWN: THE LETTER", 10: "LEFT OR RIGHT: THE NEXT",
               11: "FIRE: ON YOUR WAY"}
PASS_COL = 12                     # the password's first letter's column on the screen
# The CONTINUE screen's question and answer (MSG_PASS, MSG_NOPASS: after the
# messages, as the screens slice has them, not the text slice).
PASS_ASK, PASS_NO = "WHAT IS THE PASSWORD?", "THAT IS NO PASSWORD."
NAME = 15                # n: the monster's name
# The death screen, over the level's 11 lines.
TOMB = [
    HINT,
    "         ________",
    "        |        |",
    "        |  REST  |",
    "        |   IN   |",
    "        |  PEACE |",
    "        |        |",
    "        |  $efgh |",
    "        | DLVL i |",
    "     ___|________|___",
    " KILLED BY THE n",
]
# The win screen, the same way.
WIN = [
    HINT,
    "          .  |  .",
    "           .---.",
    "       -- (  *  ) --",
    "           '---'",
    "          '  |  '",
    "",
    "   OUT OF THE DEEP AND",
    "   INTO THE DAYLIGHT,",
    "   WITH THE PHOSPHOR",
    "   AND $efgh IN GOLD.",
]


def template(text):
    """A text line as bytes: placeholders, '|' as the font has it, a 0 last."""
    assert len(text.replace("n", "X" * NAME_MAX)) <= 24, text
    assert all(len(m[0]) <= NAME_MAX for m in MONSTERS)
    out = []
    for c in text:
        out.append(NAME if c == "n" else PLACE.get(c) or PASSWORD.get(c) or ord(VBAR if c == "|" else c))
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
    lines.append(f"SHARD_GAIN = {SHARD_GAIN}")
    lines.append(f"WRAITH = {WRAITH}\nDRAGON = {DRAGON}\nTREASURE = ${TREASURE:04X}\nROW_MAX = {ROW_MAX}")
    lines.append(f"NDUN = {len(DUNGEONS)}\nDEEP = {DEEP}\nSHARDS_NEEDED = {SHARDS_NEEDED}\nFLOORS_MAX = {FLOORS_MAX}")
    import password
    lines.append(f"PW_LEN = {password.LENGTH}\nPW_CHECK = ${password.CHECK_KEY:02X}\nPASS_COL = {PASS_COL}")
    lines += [f"PW_KEY{i} = ${k:02X}" for i, k in enumerate(password.KEY)]
    lines.append("; the dungeons: floors")
    lines.append("DunFloors .byte " + ",".join(str(d[2]) for d in DUNGEONS))
    lines.append("; the lesser dungeons' floors' seeds, FLOORS_MAX a dungeon")
    lines.append("SeedLo  .byte " + ",".join(f"${v & 255:02X}" for v in FLOOR_SEEDS))
    lines.append("SeedHi  .byte " + ",".join(f"${v >> 8:02X}" for v in FLOOR_SEEDS))
    lines += [f"{f} = {i}" for i, f in enumerate(FIELDS)]
    lines.append(f"NAME_CH = {NAME}")
    lines += [f"MSG_{name} = {i}" for i, (name, _) in enumerate(MESSAGES)]
    lines.append("; 1 if a message says what to do")
    lines.append("MsgDoes .byte " + ",".join("1" if name in DOES else "0" for name, _ in MESSAGES))
    lines.append(f"MSG_PASS = {len(MESSAGES)}\nMSG_NOPASS = {len(MESSAGES) + 1}")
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


def write_screens(out):
    lines = ["; made by tools/mkdata.py. Do not edit. The screens slice's tables."]
    lines.append("; the world map's lines")
    lines.append("MapStatT .byte " + template(MAP_STATUS))
    for name, t in (("MapOpenT", MAP_OPEN), ("MapDoneT", MAP_DONE), ("MapSealT", MAP_SEALED)):
        lines.append(f"{name} .byte " + template(t))
    lines.append("RegLo   .byte " + ",".join(f"<Reg{i}" for i in range(len(REGIONS))))
    lines.append("RegHi   .byte " + ",".join(f">Reg{i}" for i in range(len(REGIONS))))
    for i, t in enumerate(REGIONS):
        lines.append(f"Reg{i}    .byte " + template(t))
    lines.append("MapPassT .byte " + template(MAP_PASS))
    lines.append("MapCodeT .byte " + template(MAP_CODE))
    lines.append("; the CONTINUE screen's lines (0: none here)")
    lines.append("PassLo  .byte " + ",".join(f"<Pass{i}" if i in PASS_SCREEN else "0" for i in range(13)))
    lines.append("PassHi  .byte " + ",".join(f">Pass{i}" if i in PASS_SCREEN else "0" for i in range(13)))
    for i, t in PASS_SCREEN.items():
        lines.append(f"Pass{i}   .byte " + template(t))
    import password
    lines.append("; the password's letters (tools/password.py)")
    lines.append("PwAlpha .byte " + ",".join(str(ord(c)) for c in password.ALPHABET))
    lines.append("DunRegion .byte " + ",".join(str(d[1]) for d in DUNGEONS))
    lines.append("DunLo   .byte " + ",".join(f"<Dun{i}" for i in range(len(DUNGEONS))))
    lines.append("DunHi   .byte " + ",".join(f">Dun{i}" for i in range(len(DUNGEONS))))
    for i, d in enumerate(DUNGEONS):
        lines.append(f"Dun{i}    .byte " + template(d[0]))
    lines.append("PassAskT .byte " + template(PASS_ASK))
    lines.append("PassNoT .byte " + template(PASS_NO))
    Path(out).write_text("\n".join(lines) + "\n")


def write_turn(out):
    lines = ["; made by tools/mkdata.py. Do not edit. The turn's slice's tables."]
    lines.append("; 1 if a monster may walk onto the terrain")
    lines.append("Walkable .byte " + ",".join("1" if m in PASSABLE else "0" for m, _ in TERRAIN))
    for i, name in ((3, "MonAtk"), (4, "MonDef")):
        lines.append(f"{name.ljust(8)}.byte " + ",".join(str(m[i]) for m in MONSTERS))
    assert len(MON_GAIN) == len(MONSTERS) and max(MON_GAIN) < 10
    lines.append("MonGain .byte " + ",".join(map(str, MON_GAIN)))
    import report
    lines.append("; where the report counts each one killed (tools/report.py); 0: a guardian")
    lines.append("KillAt  .byte " + ",".join(str(report.KILLS + report.KINDS.index(i)) if i in report.KINDS else "0" for i in range(len(MONSTERS))))
    lines.append("; the dungeons: their prize (BCD hundreds of gold)")
    lines.append("DunPrize .byte " + ",".join(f"${d[9]:02X}" for d in DUNGEONS))
    Path(out).write_text("\n".join(lines) + "\n")


def write_gen(out):
    lines = ["; made by tools/mkdata.py. Do not edit. The level slice's tables."]
    lines.append("MonHP   .byte " + ",".join(str(m[2]) for m in MONSTERS))
    lines.append("; the dungeons: the row their floors add, guardian, guard floor (0: the")
    lines.append("; last), the risen dead and their chance, the last floor")
    for i, name in ((3, "DunRow"), (4, "DunGuard"), (5, "DunGFloor"), (6, "DunRisen"), (7, "DunRChance"), (2, "DunLast")):
        lines.append(f"{name.ljust(10)} .byte " + ",".join(str(d[i]) for d in DUNGEONS))
    lines.append("; the things on a floor, in turn: of how many rooms, and which")
    lines.append("ThingRooms .byte " + ",".join(str(n) for _, n in THINGS))
    lines.append("ThingTile  .byte " + ",".join(t for t, _ in THINGS))
    lines.append(f"NTHINGS = {len(THINGS)}")
    lines.append("; by row 0-ROW_MAX")
    lines.append("MonChance .byte " + ",".join(map(str, MON_CHANCE)))
    lines.append("MonFirst .byte " + ",".join(map(str, MON_FIRST)))
    lines.append("MonKinds .byte " + ",".join(map(str, MON_KINDS)))
    Path(out).write_text("\n".join(lines) + "\n")


if __name__ == "__main__":
    {"font": write_font, "data": write_data, "text": write_text, "screens": write_screens, "turn": write_turn,
     "gen": write_gen}[sys.argv[1]](sys.argv[2])
