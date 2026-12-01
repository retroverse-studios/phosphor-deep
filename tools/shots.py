#!/usr/bin/env python3
"""Make the screenshots for the landing page: play the cartridge along a
planned route and keep one frame at each stop. The picture is drawn whole
on every frame (the kit's scanlines), so one frame is what the eye sees.

    python3 tools/shots.py            writes docs/img/*.png

Every level is made at random, from the frame the player went down on, so
the route can't be planned in advance. Two games: one played to the end
(down to the dragon and the treasure, and back up and out), and one that
goes down until it dies, for the tombstone. The game is played first in the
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
        if "fight" not in self.shots and msg in (sym["MSG_HIT"], sym["MSG_HURT"]) and seen \
                and self.hp() >= 6 and self.z("DEPTH") >= 2:
            self.shot("fight")
        if "gear" not in self.shots and msg in (sym["MSG_SWORD"], sym["MSG_ARMOUR"]) and self.z("DEPTH") >= 2:
            self.shot("gear")
        if "dragon" not in self.shots and msg in (sym["MSG_HIT"], sym["MSG_HURT"]) \
                and self.z("MNAME") == mkdata.DRAGON and self.z("DEPTH") == mkdata.DRAGON_DEPTH:
            self.shot("dragon")
        if "risen" not in self.shots and msg in (sym["MSG_HIT"], sym["MSG_HURT"]) \
                and self.z("MNAME") == mkdata.WRAITH:
            self.shot("risen")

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
        if t == gen.T_STAIRS or (t == gen.T_UP and self.z("GOT")):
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


def to_end(p):
    """The first game: to the end. Its shots, and the frame it ends on."""
    p.shots["title"] = 40
    p.screens[40] = None
    p.run_to(60)

    def first():                               # the title's first entry: the game
        p.press("F")
        p.settle()
        p.shot("start")
        gold = p.nearest(gen.T_GOLD)
        if gold:
            p.walk(gold)
            p.shot("gold")
        p.ready()
        p.to(p.find(gen.T_STAIRS)[0])
        p.shot("stairs")
    p.stretch(first)
    p.down("down")                             # to depth 2
    p.down()                                   # 3
    p.down()                                   # 4, the first amber one
    p.shot("amber")
    for _ in range(3):                         # to depth 7's stairs
        p.down()

    def dragon():                              # depth 8, the first red one: the dragon
        p.press("F")
        p.settle()
        p.shot("deep")
        p.ready()
        p.rest(p.hpmax())                      # all the HP there is, then the dragon
        stairs = p.record(mkdata.REC_DOWN)
        p.to(stairs)
    p.stretch(dragon)

    def vault():                               # depth 9: the treasure
        p.press("F")
        p.settle()
        p.ready()
        p.to(p.record(mkdata.REC_DOWN))
        p.shot("treasure")
    p.stretch(vault)
    for _ in range(mkdata.LAST_DEPTH - 1):     # up, level by level
        def climb():
            p.to(p.record(mkdata.REC_UP))
            p.press("F")
            p.settle()
        p.stretch(climb)
    p.to(p.record(mkdata.REC_UP))              # and out
    p.press("F")
    assert p.z("RST") == 3, "the player did not get out"
    p.run_to(p.lab.n + 100)
    p.shot("win")
    for name in ("start", "gold", "stairs", "down", "fight", "gear", "amber", "deep", "dragon", "treasure", "risen", "win"):
        assert name in p.shots, f"no {name} shot"


def to_death(p):
    """The second game: down, fighting, till it dies. The tombstone."""
    p.chance = False
    p.run_to(60)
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


def pictures(p):
    """The checker plays the same presses and takes the pictures; they must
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
        if name != "title" and seen != p.screens[n]:    # (the title's lines are 8 dots apart)
            same = False
            print(f"{name}: the checker and the 6507 differ at frame {n}")
            for a, b in zip(seen, p.screens[n]):
                print(f"  |{a}|  |{b}|")
        Image.open(png).convert("RGB").save(OUT / f"{name}.png", optimize=True)
        print(f"{name}: frame {n}")
        for line in seen:
            print(f"    |{line}|")
    return same


def main():
    p = Play()
    to_end(p)
    same = pictures(p)
    q = Play()
    to_death(q)
    same = pictures(q) and same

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
