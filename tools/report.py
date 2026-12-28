"""The report of a hero: what its link holds after the #.

    python3 tools/report.py CODE         read one back
    python3 tools/report.py check        have the rules changed since the edition they are known by?

The report page (site/phosphor-deep in the reports repo) reads the same
letters. It has the game's generator, so a floor is sent as the two bytes it
was made from, or not at all if it is a lesser dungeon's, which never change.

The first letter is the game: C is Phosphor Deep. Then bytes, six bits a
letter, in the letters of SAFE:

  0      the edition of the rules (EDITION): the tables of mkdata.py and the generator
  1      how it stands (2 bits: 0 on the world map, 1 dead, 2 won), hard monsters (1),
         slow healing (1), began from a password (1), carrying the prize (1),
         this dungeon's guardian dead (1), and a 0
  2      the dungeons conquered (6 bits), and two 0s
  3      the dungeon (4 bits) and the floor (4 bits)
  4      the most HP (BCD)
  5      attack, defence (4 bits each)
  6, 7   gold (BCD, high byte first)
  8      dead: the column (5 bits), and where the killer stood (3 bits: SIDES)
  9      dead: the row (4 bits), gold piles left on the floor (2), a potion left (1), a sword left (1)
  10     dead: what killed the hero (5 bits: mkdata.MONSTERS), armour left (1), and two 0s
  11-20  killed, of each kind in KINDS, 255 at most
  21     potions drunk, 255 at most
  22, 23 turns in this dungeon, high byte first
  24     the fewest HP in this dungeon (BCD)
  25-28  the hero of the last password: most HP (BCD), attack and defence, gold (2 bytes, BCD). 0s if none
  29     dungeons in the list below (4 bits), and the deepest floor of this dungeon (4 bits)
  then   for each dungeon conquered since the start or the password, in order, three bytes:
         which (3 bits) and its turns (13 bits, 8191 at most), and the fewest HP in it (BCD)
  then   in the Deep: the seed of each floor from the first to the deepest, high byte first
  then   a string of bits, 0s to the end of its last byte. For each floor from the first to the
         deepest: a bit for each of the six rooms, seen or not, and a bit for each corridor
         tile, by rows from the top left. In the Deep a floor the hero is not on has only the
         corridor tiles whose column and row add up to an even number: nine floors whole would
         not fit. The hero's sight is three tiles wide, so the page can fill in the others
  last   a check: CHECK and every byte before it, added up, the low 8 bits

On the world map (0) this dungeon is the last one conquered, and it is in the
list. "Killed", "drunk" and the list count from the start of the adventure or
from the password, since a password does not hold them. The floors are those of the last
dungeon only. Straight after a password there are none, and the deepest is 0.

The code has room for 95 bytes (MOST). In 10,500 Deeps made to look, the most a
report could need was 91.

**The edition.** A report made today has to read the same in a year. The page
draws a floor from its seed, so if the generator changes, or a monster or a
dungeon does, the same bytes would draw another place. So the page keeps every
edition of the tables it was ever given, and a link says which it was made
with. When a release has different ones: give EDITION the next number, add its
fingerprint to EDITIONS, and run `make deeps` in the reports repo. (A change
in tools/gen.py itself also needs the page's link.js to know both ways.)
"""
import hashlib
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import gen  # noqa: E402
import mkdata  # noqa: E402
import password  # noqa: E402

SAFE = "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789-_"
GAME = "C"
EDITION = 1
EDITIONS = {1: ("prototype 11", "6c067032132ffabe")}     # the first build to make the code, and the fingerprint of its rules
CHECK = 0xA5
MOST = 95
KILLS = 11                                      # where the killed are counted
MAP, DEAD, WON = 0, 1, 2
KINDS = [n for n in range(len(mkdata.MONSTERS)) if n not in {d[4] for d in mkdata.DUNGEONS}]     # not the guardians
SIDES = [(-1, -1), (0, -1), (1, -1), (-1, 0), (1, 0), (-1, 1), (0, 1), (1, 1)]                  # the killer's place from the hero's
TURNS_MAX = 8191
bcd = password.bcd


class Log:
    """What the cartridge writes down as an adventure goes."""
    def __init__(self, hero=None):
        self.password = hero                # (world, hpmax, atk, dfn, gold) of the last password
        self.began = hero is not None
        self.kills = [0] * len(mkdata.MONSTERS)
        self.potions, self.done = 0, []

    def enter(self, hp):
        self.turns, self.low, self.guard = 0, hp, False

    def killed(self, kind):
        if kind in KINDS:
            self.kills[kind] = min(255, self.kills[kind] + 1)
        else:
            self.guard = True


def corridors(lev):
    """The corridor tiles of a floor, in the link's order."""
    return [(x, y) for y in range(gen.H) for x in range(gen.W) if lev.tiles[y][x] & 15 == gen.T_CORR]


def sent(lev, depth):
    """Those of them that are in the link, when the hero is on floor `depth`."""
    return [(x, y) for x, y in corridors(lev) if lev.dungeon != mkdata.DEEP or lev.depth == depth or not (x + y) & 1]


def gold2(g):
    return [bcd(g // 100), bcd(g % 100)]


def pack(state, g, log, floors, side=0):
    """state: MAP, DEAD or WON. g: the rules.Game of the floor the hero is on. floors: every floor
    made in this dungeon, the first first, as rules.Game. side: which of SIDES the killer is on."""
    dun, dead = g.lev.dungeon, state == DEAD
    out = [EDITION, state << 6 | bool(g.hard) << 5 | bool(g.slow) << 4 | log.began << 3 | bool(g.got) << 2 | log.guard << 1,
           (g.world & 63) << 2, dun << 4 | g.lev.depth, bcd(g.hpmax), g.atk << 4 | g.dfn, *gold2(g.gold)]
    if dead:
        left = [t & 15 for row in g.tiles for t in row]
        out += [g.px << 3 | side, g.py << 4 | left.count(gen.T_GOLD) << 2 | (gen.T_POTION in left) << 1 | (gen.T_SWORD in left),
                g.name << 3 | (gen.T_ARMOUR in left) << 2]
    else:
        out += [0] * 3
    out += [log.kills[k] for k in KINDS] + [min(255, log.potions)]
    turns = min(65535, log.turns)
    out += [turns >> 8, turns & 255, bcd(log.low)]
    if log.password:
        _, hpmax, atk, dfn, gold = log.password
        out += [bcd(hpmax), atk << 4 | dfn, *gold2(gold)]
    else:
        out += [0] * 4
    out.append(len(log.done) << 4 | len(floors))
    for d, t, low in log.done:
        t = min(TURNS_MAX, t)
        out += [d << 5 | t >> 8, t & 255, bcd(low)]
    if dun == mkdata.DEEP:
        for f in floors:
            out += [f.lev.seed >> 8, f.lev.seed & 255]
    bits = "".join("".join("01"[n in f.lit] for n in range(6)) + "".join("01"[at in f.seen] for at in sent(f.lev, g.lev.depth)) for f in floors)
    bits += "0" * (-len(bits) % 8)
    out += [int(bits[i:i + 8], 2) for i in range(0, len(bits), 8)]
    assert len(out) < MOST
    out.append((CHECK + sum(out)) & 255)
    bits = "".join(f"{v:08b}" for v in out)
    bits += "0" * (-len(bits) % 6)
    return GAME + "".join(SAFE[int(bits[i:i + 6], 2)] for i in range(0, len(bits), 6))


def edition_data():
    """Everything the page needs to draw a report: the rules' tables, the chart and the letters."""
    import mkmap
    font = {c: "".join(rows) for c, rows in mkdata.make_font.G.items() if c in " .#-+><$!)[*@" or "A" <= c <= "Z"}
    font["|"] = ".#." * 5
    return dict(
        dungeons=[dict(name=d[0], region=d[1], floors=d[2], add=d[3], guard=d[4], guardFloor=d[5] or d[2], risen=d[6]) for d in mkdata.DUNGEONS],
        regions=mkdata.REGIONS, monsters=[dict(name=m[0], letter=m[1], gain=mkdata.MON_GAIN[i]) for i, m in enumerate(mkdata.MONSTERS)], kinds=KINDS,
        chance=mkdata.MON_CHANCE, first=mkdata.MON_FIRST, many=mkdata.MON_KINDS, rowMax=mkdata.ROW_MAX,
        things=[[vars(gen)[n], k] for n, k in mkdata.THINGS], seeds=mkdata.FLOOR_SEEDS, most=mkdata.FLOORS_MAX,
        chart=["".join(f"{b:02x}" for b in row) for row in mkmap.rows_bytes(mkmap.draw())], sites=mkmap.SITES, flag=mkmap.FLAG, font=font)


def fingerprint(data=None):
    return hashlib.sha256(json.dumps(data or edition_data(), sort_keys=True).encode()).hexdigest()[:16]


def unpack(code):
    """The link's bytes, or None if the check is wrong."""
    bits = "".join(f"{SAFE.index(c):06b}" for c in code[1:])
    b = [int(bits[i:i + 8], 2) for i in range(0, len(bits) // 8 * 8, 8)]
    return b if code[0] == GAME and (CHECK + sum(b[:-1])) & 255 == b[-1] else None


if __name__ == "__main__":
    if sys.argv[1] == "check":
        build, want = EDITIONS[EDITION]
        if fingerprint() != want:
            sys.exit(f"the rules have changed since edition {EDITION}: see the top of tools/report.py. They are now {fingerprint()}")
        print(f"  the rules are edition {EDITION}, {build}")
    else:
        print(unpack(sys.argv[1]))
