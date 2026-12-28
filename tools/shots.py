#!/usr/bin/env python3
"""Make the screenshots for the landing page: play the cartridge along a
planned route and keep one frame at each stop. The picture is drawn whole
on every frame (the kit's scanlines), so one frame is what the eye sees.

    python3 tools/shots.py            writes docs/img/*.png
    python3 tools/shots.py to_death tomb code     one of the games, and only those of its pictures

Every level is made at random, from the frame the player went down on, so
the route can't be planned in advance (the Deep's), or is the same every
time but its fights are not (the lesser dungeons'). Three games: a new
hero through the Old Barrow (the map, the floors, the rat king, the shard,
the ghosts on the way up, and the password); a veteran's password on the
CONTINUE screen and the Phosphor Deep to the end; and a new hero sent into
the Black Keep to die, for the tombstone. The game is played first in the
kit's 6507 (kit/tools/labtest.py), where the level and the monsters can be
read from cartridge RAM: each walk is planned from the tiles there, a step
at a time, with the cartridge's movement rules (eight ways, passable tiles
only, never diagonally into or out of a doorway), walking into any monster
in the way, which is an attack. A stretch of play from one level's stairs
to the next level's is kept only if the player gets there alive and
well; if not, it is played again from the stairs, going down a few frames
later, which makes a different level. Then the headless checker plays the
same presses and takes the pictures, and its screens are checked against
the 6507's, character for character.
"""
import copy
import subprocess
import sys
from collections import deque
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "kit" / "tools"))
sys.path.insert(0, str(ROOT / "tools"))
from labtest import Lab                # noqa: E402
from make_font import G                # noqa: E402
import gen                             # noqa: E402
import mkdata                          # noqa: E402
import screen_text                     # noqa: E402

G = dict(G)
G["\\"] = [".#.", ".#.", ".#.", ".#.", ".#."]
CHECK = Path.home() / ".claude/skills/atari-2600/scripts/check.mjs"
ROM, SYM = ROOT / "build/phosphor-deep.bin", ROOT / "build/phosphor-deep.sym"
OUT = ROOT / "docs/img"
GAP = 20      # frames between presses
HOLD = 10     # a checker tap holds this many frames
SETTLE = 12   # frames after the last press before a picture
PASS = {i for i, (m, _) in enumerate(mkdata.TERRAIN) if m in mkdata.PASSABLE}
NAMES = {"U": "up", "D": "down", "L": "left", "R": "right", "F": "fire"}
WELL = 5      # the HP a stretch must end with


class Fail(Exception):
    pass


class Play:
    def __init__(self):
        self.lab = Lab(str(ROM), str(SYM))
        self.held = {}             # frame: buttons held
        self.taps = []             # the checker's --tap list
        self.shots = {}            # name: frame
        self.chance = True         # take the fight, gear and dragon shots when they come
        self.screens = {}          # frame: the 6507's 13 lines

    def snapshot(self):
        return copy.deepcopy(self.__dict__)

    def restore(self, snap):
        self.__dict__ = copy.deepcopy(snap)

    def run_to(self, f):
        lab = self.lab
        while lab.n < f:
            b = self.held.get(lab.n, "")
            lab.frame(stick="".join(c for c in b if c in "UDLR"), fire="F" in b)

    def tap(self, buttons, f):
        for c in buttons:
            self.taps.append(f"{NAMES[c]}@{f}")
            for i in range(HOLD):
                self.held[f + i] = self.held.get(f + i, "") + c

    def press(self, buttons):
        f = self.lab.n
        self.tap(buttons, f)
        self.run_to(f + GAP)
        if self.z("RST") == 2:
            raise Fail("dead")
        msg = self.z("MSG")
        sym = self.lab.sym
        ram = self.lab.m.e3ram[self.z("DEPTH")]
        seen = [n for n in range(gen.NMON) if ram[32 + mkdata.MON_COL + n] != 0xFF
                and ram[32 * 4 + mkdata.MON_COL + n] & mkdata.SHOWN]
        if not self.chance:
            return
        if "fight" not in self.shots and self.z("DUNGEON") == 0 and msg in (sym["MSG_HIT"], sym["MSG_HURT"]) and seen \
                and self.hp() >= 6 and self.z("DEPTH") >= 2:
            self.shot("fight")
        if "gear" not in self.shots and self.z("DUNGEON") == 0 and msg in (sym["MSG_SWORD"], sym["MSG_ARMOUR"]) and self.z("DEPTH") >= 2:
            self.shot("gear")
        if "dragon" not in self.shots and msg in (sym["MSG_HIT"], sym["MSG_HURT"]) \
                and self.z("MNAME") == mkdata.DRAGON and self.z("DEPTH") == mkdata.DRAGON_DEPTH:
            self.shot("dragon")
        if "risen" not in self.shots and msg in (sym["MSG_HIT"], sym["MSG_HURT"]) \
                and self.z("MNAME") == mkdata.WRAITH:
            self.shot("risen")
        if "guardian" not in self.shots and msg in (sym["MSG_HIT"], sym["MSG_HURT"]) \
                and self.z("MNAME") == mkdata.DUNGEONS[0][4] and self.z("DUNGEON") == 0:
            self.shot("guardian")
        if "climb" not in self.shots and msg in (sym["MSG_HIT"], sym["MSG_HURT"]) \
                and self.z("MNAME") == mkdata.GHOST:
            self.shot("climb")

    def shot(self, name):
        f = self.lab.n - GAP + SETTLE
        self.shots[name] = f
        self.screens[f] = None

    def z(self, name, i=0):
        return self.lab.z(name, i)

    def hp(self):
        v = self.z("HP")
        return (v >> 4) * 10 + (v & 15)

    def settle(self, frames=60):
        """Until the level is made, then some frames to draw it."""
        while self.z("RST") != 1:
            self.run_to(self.lab.n + 1)
        self.run_to(self.lab.n + frames)

    def tiles(self):
        ram = self.lab.m.e3ram[self.z("DEPTH")]
        return [[ram[32 * y + x] & 0x0F for x in range(gen.W)] for y in range(gen.H)]

    def monsters(self):
        ram = self.lab.m.e3ram[self.z("DEPTH")]
        return [(ram[mkdata.MON_COL + n], ram[32 + mkdata.MON_COL + n]) for n in range(gen.NMON)
                if ram[32 + mkdata.MON_COL + n] != 0xFF]

    def find(self, t):
        return [(x, y) for y, row in enumerate(self.tiles()) for x, v in enumerate(row) if v == t]

    def first_step(self, to):
        """The first step of a shortest way to `to` (through monsters: attacks)."""
        tiles, a = self.tiles(), (self.z("PX"), self.z("PY"))
        prev, todo = {a: None}, deque([a])
        while todo:
            p = todo.popleft()
            if p == to:
                break
            for dy in (-1, 0, 1):
                for dx in (-1, 0, 1):
                    q = (p[0] + dx, p[1] + dy)
                    if q in prev or not (0 <= q[0] < gen.W and 0 <= q[1] < gen.H):
                        continue
                    if tiles[q[1]][q[0]] not in PASS:
                        continue
                    if dx and dy and gen.T_DOOR in (tiles[p[1]][p[0]], tiles[q[1]][q[0]]):
                        continue
                    prev[q] = p
                    todo.append(q)
        if to not in prev:
            raise Fail(f"no way from {a} to {to}")
        while prev[to] != a:
            to = prev[to]
        return to[0] - a[0], to[1] - a[1]

    def walk(self, to):
        """Walk to `to`, a press a step, fighting whatever is in the way."""
        for _ in range(300):
            if (self.z("PX"), self.z("PY")) == to:
                return
            dx, dy = self.first_step(to)
            self.press({1: "R", -1: "L", 0: ""}[dx] + {1: "D", -1: "U", 0: ""}[dy])
        raise Fail("too long a walk")

    def nearest(self, t):
        here = (self.z("PX"), self.z("PY"))
        spots = self.find(t)
        return min(spots, key=lambda p: max(abs(p[0] - here[0]), abs(p[1] - here[1]))) if spots else None

    def stretch(self, play, tries=60):
        """Play a stretch that starts with a press (on the title or the
        stairs), again and again a few frames later until the player comes
        through it alive with WELL HP or more."""
        snap = self.snapshot()
        for k in range(tries):
            self.restore(snap)
            self.run_to(self.lab.n + 3 * k)
            try:
                play()
                if self.hp() >= WELL:
                    return
            except Fail:
                pass
        raise SystemExit(f"no way through after {tries} tries, depth {self.z('DEPTH')}")

    def hpmax(self):
        v = self.z("HPMAX")
        return (v >> 4) * 10 + (v & 15)

    def seen(self):
        """The monsters the player sees."""
        ram = self.lab.m.e3ram[self.z("DEPTH")]
        return [(ram[mkdata.MON_COL + n], ram[32 + mkdata.MON_COL + n]) for n in range(gen.NMON)
                if ram[32 + mkdata.MON_COL + n] != 0xFF and ram[32 * 4 + mkdata.MON_COL + n] & mkdata.SHOWN]

    def fight(self):
        """Every monster in sight, nearest first."""
        for _ in range(60):
            them = self.seen()
            if not them:
                return
            here = (self.z("PX"), self.z("PY"))
            self.walk(min(them, key=lambda m: max(abs(m[0] - here[0]), abs(m[1] - here[1]))))

    def rest(self, most):
        """Wait (fire) until HP is at `most` or a monster comes; never on
        stairs, where fire is not a wait."""
        t = self.tiles()[self.z("PY")][self.z("PX")]
        if t == gen.T_STAIRS or (t == gen.T_UP and self.z("WORLD") & 0x80):
            return
        for _ in range(400):
            if self.hp() >= most or self.seen():
                return
            self.press("F")

    def ready(self):
        """On a level: what is in sight fought, any gear taken, and some HP back."""
        self.fight()
        for t in (gen.T_SWORD, gen.T_ARMOUR):
            thing = self.nearest(t)
            if thing:
                self.walk(thing)
                self.fight()
        if self.hp() < self.hpmax() * 0.6 and self.nearest(gen.T_POTION):
            self.walk(self.nearest(gen.T_POTION))
        self.rest(self.hpmax() * 0.6)

    def to(self, where):
        """Walk there, fighting what comes."""
        for _ in range(20):
            self.fight()
            self.walk(where)
            if (self.z("PX"), self.z("PY")) == where:
                return
        raise Fail("never got there")

    def down(self, shot=None):
        """Down the stairs, and on to the next stairs, taking any gear."""
        def play():
            self.press("F")
            self.settle()
            if shot:
                self.run_to(self.lab.n + GAP)
                self.shot(shot)
            self.ready()
            self.to(self.find(gen.T_STAIRS)[0])
        self.stretch(play)

    def record(self, col):
        """A place from the level's record: REC_DOWN or REC_UP."""
        ram = self.lab.m.e3ram[self.z("DEPTH")]
        return ram[32 * mkdata.REC_ROW + col], ram[32 * mkdata.REC_ROW + col + 1]


def floor(p, last=False, shot=None):
    """Down the stairs onto the next floor, and across it to its stairs (on
    the last, to its prize, its guardian fought on the way)."""
    def play():
        p.press("F")
        p.settle()
        if shot:
            p.run_to(p.lab.n + GAP)
            p.shot(shot)
        p.ready()
        if last:
            p.rest(p.hpmax())                  # all the HP there is, then the guardian
        p.to(p.record(mkdata.REC_DOWN))
    p.stretch(play)


def climb(p, floors):
    """Up, floor by floor, and out of the first: on each, what is in sight
    fought and the HP rested back before the stairs."""
    for _ in range(floors - 1):
        def up():
            p.fight()
            p.rest(p.hpmax())
            p.to(p.record(mkdata.REC_UP))
            p.press("F")
            p.settle()
        p.stretch(up)
    def out():
        p.fight()
        p.rest(p.hpmax())
        p.to(p.record(mkdata.REC_UP))
        p.press("F")
    p.stretch(out)


def barrow(p):
    """A new hero through the Old Barrow, and home with the shard."""
    p.shots["title"] = 40
    p.screens[40] = None
    p.run_to(60)

    def first():                               # NEW ADVENTURE: the map, then in
        p.press("F")
        p.run_to(p.lab.n + 80)
        p.shot("map")
        p.press("F")
        p.settle()
        p.shot("start")
        p.ready()
        p.to(p.record(mkdata.REC_DOWN))
    p.stretch(first)
    last = mkdata.DUNGEONS[0][2]
    for depth in range(2, last):
        floor(p)
    floor(p, last=True)                        # the rat king, asleep on the shard
    p.shot("shard")
    climb(p, last)
    p.run_to(p.lab.n + 100)
    assert p.z("RST") == 4 and p.z("WORLD") == 1, "not home with the shard"
    p.shot("password")
    for name in ("map", "start", "fight", "guardian", "shard", "climb", "password"):
        assert name in p.shots, f"no {name} shot"


# A hero who has conquered all six: what their password holds.
VETERAN = (0b111111, 40, 9, 8, 600)


def deep(p):
    """CONTINUE with a veteran's password, and the Phosphor Deep to the end."""
    import password
    p.run_to(60)
    word = password.make(*VETERAN)

    def start():
        p.press("D")                           # CONTINUE
        p.press("F")
        p.run_to(p.lab.n + 40)
        for c in word:                         # the password, a letter at a time
            k = password.ALPHABET.index(c)
            for _ in range(k if k <= 16 else 32 - k):
                p.press("U" if k <= 16 else "D")
            p.press("R")
        p.run_to(p.lab.n + 20)
        p.shot("continue")
        p.press("F")                           # the map, all six flags
        p.run_to(p.lab.n + 90)
        p.press("L")                           # round to the Deep
        p.run_to(p.lab.n + 30)
        p.shot("world")
        p.press("F")
        p.settle()
        p.ready()
        p.to(p.record(mkdata.REC_DOWN))
    p.stretch(start)
    for depth in range(2, mkdata.DRAGON_DEPTH):
        floor(p)
    floor(p, last=True, shot="deep")           # the dragon, asleep on the stairs
    floor(p)                                   # the Phosphor
    p.shot("phosphor")
    climb(p, mkdata.LAST_DEPTH)
    assert p.z("RST") == 3, "the player did not get out"
    p.run_to(p.lab.n + 100)
    p.shot("win")
    for name in ("continue", "world", "deep", "dragon", "phosphor", "win"):
        assert name in p.shots, f"no {name} shot"


def to_death(p):
    """A new hero into the Black Keep, fighting till it dies: the tombstone."""
    p.chance = False
    p.run_to(60)
    p.press("F")
    p.run_to(p.lab.n + 80)
    for _ in range(5):                         # along the road to the Black Keep
        p.press("R")
    p.press("F")
    p.settle()
    for _ in range(400):
        if p.z("RST") == 2:
            break
        try:
            here = (p.z("PX"), p.z("PY"))
            them = p.monsters()
            if them:
                p.walk(min(them, key=lambda m: max(abs(m[0] - here[0]), abs(m[1] - here[1]))))
            else:
                p.walk(p.record(mkdata.REC_DOWN))
                p.press("F")
                p.settle()
        except Fail:
            pass
    assert p.z("RST") == 2, "the player would not die"
    p.run_to(p.lab.n + 100)
    p.shot("tomb")
    f = p.lab.n                                # right: the report's code
    p.tap("R", f)
    p.run_to(f + 200)
    p.shot("code")


def pictures(p):
    """(python3 tools/shots.py [barrow] [deep] [to_death] plays only those.)
    The checker plays the same presses and takes the pictures; they must
    read as the 6507's screens did. True if they all do."""
    end = max(p.shots.values()) + 5
    p.run_to(end)
    q = Lab(str(ROM), str(SYM))                # the 6507's screens at the shot frames
    for f in range(end):
        if f in p.screens:
            p.screens[f] = [q.text(6 * n, G).replace("\\", "|") for n in range(13)]
        b = p.held.get(f, "")
        q.frame(stick="".join(c for c in b if c in "UDLR"), fire="F" in b)
    frames = sorted(set(p.shots.values()))
    args = ["node", str(CHECK), str(ROM), "--cart", "3E", "--frames", str(end),
            "--shots", ",".join(map(str, frames))]
    for t in p.taps:
        args += ["--tap", t]
    out = subprocess.run(args, capture_output=True, text=True)
    timing = [l for l in out.stdout.splitlines() if l.startswith("TIMING")]
    print(timing[0] if timing else out.stdout + out.stderr)
    OUT.mkdir(parents=True, exist_ok=True)
    same = True
    for name, n in p.shots.items():
        png = ROOT / f"build/phosphor-deep-f{n}.png"
        seen = screen_text.read([str(png)])
        want = p.screens[n]
        if name in MAPS:                           # (the chart throws the reader's lines out:
            text = "\n".join(want[11:13] if name == "code" else want[9:13] if name != "continue" else want[5:6])   # (the four under it must be there, in order;
                                                                    # the CONTINUE screen's password line)
            differ = text not in "\n".join(seen)
        else:
            differ = name != "title" and seen != want   # (the title's lines are 8 dots apart)
        if differ:
            same = False
            print(f"{name}: the checker and the 6507 differ at frame {n}")
            for a, b in zip(seen, p.screens[n]):
                print(f"  |{a}|  |{b}|")
        if not ONLY or name in ONLY:
            Image.open(png).convert("RGB").save(OUT / f"{name}.png", optimize=True)
        print(f"{name}: frame {n}")
        for line in seen:
            print(f"    |{line}|")
    return same


MAPS = ("map", "password", "world", "continue", "code")
ONLY = [a for a in sys.argv[1:] if a not in ("barrow", "deep", "to_death")]     # these pictures only


def main():
    same = True
    stories = [s for s in (barrow, deep, to_death) if len(sys.argv) < 2 or s.__name__ in sys.argv[1:]]
    for story in stories:
        p = Play()
        story(p)
        same = pictures(p) and same

    if ONLY:
        sys.exit(0 if same else 1)
    # the options page, the phosphor set to amber
    args = ["node", str(CHECK), str(ROM), "--cart", "3E", "--frames", "260", "--shots", "250",
            "--tap", "down@50", "--tap", "down@65", "--tap", "fire@80", "--tap", "down@140", "--tap", "down@170",
            "--tap", "right@200", "--tap", "right@230"]
    subprocess.run(args, capture_output=True, text=True)
    Image.open(ROOT / "build/phosphor-deep-f250.png").convert("RGB").save(OUT / "options.png", optimize=True)
    print("options: frame 250")
    sys.exit(0 if same else 1)


if __name__ == "__main__":
    main()
