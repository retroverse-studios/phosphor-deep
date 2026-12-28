#!/usr/bin/env python3
"""The colour of every row of every screen, for the kit's KIT_ROW_COLOUR.

    python3 tools/mkrows.py OUT.inc

A television line of the picture has one colour, so a screen is painted in
bands of rows. The map has the colour of where the hero is, by depth and
danger; white says what happened, yellow says what the stick and fire do,
and the hero's line turns red when he is near death. (The same white and
yellow as the Hands-on labs.)

The cartridge works out the number of the list it wants (Paint, deep.inc)
from ROWS_PLAY and the rest, so the order here is the order it counts in.
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.join(os.path.dirname(HERE), "kit", "tools")]
import mkdata                                       # noqa: E402
from rows import bands, write                       # noqa: E402

SAYS, DOES, SOFT, TEXT = 0x0E, 0x1C, 0x0A, 0x0C     # white, yellow, greys
GREEN, AMBER, RED = 0xCA, 0x2A, 0x46
DANGER = 0x48                                       # the hero's line, near death
ONE = [GREEN, AMBER, SAYS]                          # OPT_PHOS 1-3: the whole screen
REGION = [GREEN, AMBER, RED, 0x44]                  # the names on the world map

# The map's colour by place: the six lesser dungeons, then the Deep's floors.
PLACES = [d[8] for d in mkdata.DUNGEONS[:mkdata.DEEP]] + mkdata.DEEP_COLOURS


def level(place, does, low):
    return bands((0, DOES if does else SAYS), (6, place), (72, DANGER if low else SAYS))


def world(site, does):
    """The chart, the region and the dungeon in its danger, what it is, the hero."""
    return bands((0, GREEN), (54, REGION[mkdata.DUNGEONS[site][1]]), (66, DOES if does else SAYS), (72, SAYS))


def passed(site):
    """The same with the password up: how to get the report, the dungeon, the password."""
    return bands((0, GREEN), (54, DOES), (60, REGION[mkdata.DUNGEONS[site][1]]), (66, SAYS))


SITES = range(len(mkdata.DUNGEONS))
MENU = bands((0, GREEN), (7, SOFT), (22, TEXT), (63, DOES))
OPTS = bands((0, GREEN), (6, TEXT), (54, DOES))
PASS = bands((0, SAYS), (30, GREEN), (54, DOES))
GROUPS = [
    ("ROWS_PLAY", [level(p, does, low) for p in PLACES for low in (0, 1) for does in (0, 1)]),
    ("ROWS_DEAD", [bands((0, DOES), (12, p), (66, SAYS), (72, DANGER)) for p in PLACES]),    # the stone, then who did it
    ("ROWS_MAP", [world(s, 1) for s in SITES] + [world(s, 0) for s in SITES] + [passed(s) for s in SITES]),
    ("ROWS_WIN", [bands((0, DOES), (12, GREEN), (42, SAYS))]),
    ("ROWS_CODE", [bands((0, SAYS), (72, DOES))]),      # the code's page: what to do with it, and the way back
    ("ROWS_ONE", [bands((0, c)) for c in ONE]),
]
LISTS = [MENU, world(0, 1), OPTS, PASS]             # the rooms' own, by number
BASE = {}
for name, group in GROUPS:
    BASE[name] = len(LISTS)
    LISTS += group


if __name__ == "__main__":
    write(sys.argv[1], LISTS, [0, 1, 2, 3])         # no help pages: each room's own
    with open(sys.argv[1], "a") as f:
        f.write("".join(f"{name} = {n}\n" for name, n in BASE.items()))
