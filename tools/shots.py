#!/usr/bin/env python3
"""Make the screenshots for the landing page: play the cartridge along a
planned route and keep one frame at each stop. The picture is drawn whole
on every frame (the kit's scanlines), so one frame is what the eye sees.

    python3 tools/shots.py            writes docs/img/*.png

Every level is made at random, from the frame the player went down on, so
the route can't be planned in advance. The game is played first in the
kit's 6507 (kit/tools/labtest.py), where the level can be read from
cartridge RAM: each walk is planned from the tiles there, with the
cartridge's movement rules (eight ways, passable tiles only, never
diagonally into or out of a doorway), and its presses are noted with their
frames. Then the headless checker plays the same presses and takes the
pictures, and its screens are checked against the 6507's, character for
character.
"""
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


class Play:
    def __init__(self):
        self.lab = Lab(str(ROM), str(SYM))
        self.held = {}             # frame: buttons held
        self.taps = []             # the checker's --tap list
        self.shots = {}            # name: frame
        self.screens = {}          # frame: the 6507's 13 lines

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

    def shot(self, name):
        f = self.lab.n - GAP + SETTLE
        self.shots[name] = f
        self.screens[f] = None

    def z(self, name, i=0):
        return self.lab.z(name, i)

    def settle(self, frames=60):
        """Until the level is made, then some frames to draw it."""
        while self.z("RST") != 1:
            self.run_to(self.lab.n + 1)
        self.run_to(self.lab.n + frames)

    def tiles(self):
        ram = self.lab.m.e3ram[1]
        return [[ram[32 * y + x] & 0x0F for x in range(gen.W)] for y in range(gen.H)]

    def find(self, t):
        return [(x, y) for y, row in enumerate(self.tiles()) for x, v in enumerate(row) if v == t]

    def walk(self, to):
        """Walk to `to` by the shortest route, a press a step."""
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
        assert to in prev, f"no way from {a} to {to}"
        steps, b = [], to
        while prev[b] is not None:
            steps.append((b[0] - prev[b][0], b[1] - prev[b][1]))
            b = prev[b]
        for dx, dy in reversed(steps):
            self.press({1: "R", -1: "L", 0: ""}[dx] + {1: "D", -1: "U", 0: ""}[dy])
        assert (self.z("PX"), self.z("PY")) == to

    def nearest(self, t):
        here = (self.z("PX"), self.z("PY"))
        spots = self.find(t)
        return min(spots, key=lambda p: max(abs(p[0] - here[0]), abs(p[1] - here[1]))) if spots else None

    def down(self):
        self.walk(self.find(gen.T_STAIRS)[0])
        self.press("F")
        self.settle()

    def everywhere(self):
        """Into every room, nearest first."""
        left = set(range(6))
        while left:
            here = (self.z("PX"), self.z("PY"))

            def centre(n):
                return ((self.z("RoomX0", n) + self.z("RoomX1", n)) // 2,
                        (self.z("RoomY0", n) + self.z("RoomY1", n)) // 2)
            n = min(left, key=lambda n: abs(centre(n)[0] - here[0]) + abs(centre(n)[1] - here[1]))
            x, y = centre(n)
            if self.tiles()[y][x] not in PASS:
                x -= 1
            self.walk((x, y))
            left.discard(n)


def main():
    p = Play()
    p.shots["title"] = 40
    p.screens[40] = None
    p.run_to(60)
    p.press("F")                               # the title's first entry: the game
    p.settle()
    p.shot("start")
    gold = p.nearest(gen.T_GOLD)
    if gold:
        p.walk(gold)
        p.shot("gold")
    p.walk(p.find(gen.T_STAIRS)[0])
    p.shot("stairs")
    p.press("F")
    p.settle()
    p.run_to(p.lab.n + GAP)
    p.shot("down")
    p.down()                                   # to depth 3, then 4: the first amber one
    p.down()
    gold = p.nearest(gen.T_GOLD)
    p.walk(gold if gold else p.find(gen.T_STAIRS)[0])
    p.shot("amber")
    for _ in range(4):                         # depth 8 is the first red one
        p.down()
    p.everywhere()
    thing = p.nearest(gen.T_POTION) or p.nearest(gen.T_GOLD)
    if thing:
        p.walk(thing)
    p.shot("deep")
    end = max(p.shots.values()) + 5
    p.run_to(end)

    # the 6507's screens at the shot frames: play again to read them
    q = Lab(str(ROM), str(SYM))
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

    # the options page, the phosphor set to amber
    args = ["node", str(CHECK), str(ROM), "--cart", "3E", "--frames", "260", "--shots", "250",
            "--tap", "down@50", "--tap", "fire@80", "--tap", "down@140", "--tap", "down@170",
            "--tap", "right@200", "--tap", "right@230"]
    subprocess.run(args, capture_output=True, text=True)
    Image.open(ROOT / "build/phosphor-deep-f250.png").convert("RGB").save(OUT / "options.png", optimize=True)
    print("options: frame 250")
    sys.exit(0 if same else 1)


if __name__ == "__main__":
    main()
