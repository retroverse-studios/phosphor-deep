#!/usr/bin/env python3
"""Make the screenshots for the landing page: play the cartridge in the
headless checker along a planned route, and keep one frame at each stop.
The picture is drawn whole on every frame (the kit's scanlines), so one
frame is what the eye sees.

    python3 tools/shots.py            writes docs/img/*.png

The route is worked out from the level in tools/mkdata.py with the same
movement rules as the cartridge: eight ways, onto passable tiles only, and
never diagonally into or out of a doorway.
"""
import subprocess
import sys
from collections import deque
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
import mkdata  # noqa: E402

CHECK = Path.home() / ".claude/skills/atari-2600/scripts/check.mjs"
ROM = ROOT / "build/phosphor-deep.bin"
OUT = ROOT / "docs/img"
GAP = 20      # frames between presses (a tap holds 10)
SETTLE = 12   # frames after the last press before a picture

LEVEL = [row for row in mkdata.LEVEL]
START = next((x, y) for y, r in enumerate(LEVEL) for x, c in enumerate(r) if c == "@")
LEVEL[START[1]] = LEVEL[START[1]].replace("@", ".")


def find(ch):
    return next((x, y) for y, r in enumerate(LEVEL) for x, c in enumerate(r) if c == ch)


def route(a, b):
    """Shortest list of (dx, dy) steps from a to b."""
    prev = {a: None}
    todo = deque([a])
    while todo:
        p = todo.popleft()
        if p == b:
            break
        for dy in (-1, 0, 1):
            for dx in (-1, 0, 1):
                if not dx and not dy:
                    continue
                q = (p[0] + dx, p[1] + dy)
                if not (0 <= q[0] < mkdata.W and 0 <= q[1] < mkdata.H) or q in prev:
                    continue
                if LEVEL[q[1]][q[0]] not in mkdata.PASSABLE:
                    continue
                if dx and dy and "+" in (LEVEL[p[1]][p[0]], LEVEL[q[1]][q[0]]):
                    continue
                prev[q] = p
                todo.append(q)
    steps = []
    while prev[b] is not None:
        p = prev[b]
        steps.append((b[0] - p[0], b[1] - p[1]))
        b = p
    return steps[::-1]


def main():
    gold, stairs, potion = find("$"), find(">"), find("!")
    taps, shots = ["fire@60"], {"title": 40, "start": 100}
    f = 100

    def walk(a, b):
        nonlocal f
        for dx, dy in route(a, b):
            for d, name in ((dx, {1: "right", -1: "left"}), (dy, {1: "down", -1: "up"})):
                if d:
                    taps.append(f"{name[d]}@{f}")
            f += GAP

    def fire():
        nonlocal f
        taps.append(f"fire@{f}")
        f += GAP

    def shot(name):
        shots[name] = f - GAP + SETTLE

    walk(START, gold); shot("gold")
    walk(gold, stairs); shot("stairs")
    fire(); f += 60; shot("down")             # give the new level time to draw
    for depth in (3, 4):                       # depth 4 is the first amber one
        walk(START, stairs); fire()
    walk(START, gold); shot("amber")
    for depth in (5, 6, 7, 8):                 # depth 8 is the first red one
        walk(gold, stairs); fire()
        walk(START, gold)
    walk(gold, potion); shot("deep")

    frames = sorted(set(shots.values()))
    args = ["node", str(CHECK), str(ROM), "--cart", "3E", "--frames", str(f + 20),
            "--shots", ",".join(map(str, frames))]
    for t in taps:
        args += ["--tap", t]
    out = subprocess.run(args, capture_output=True, text=True)
    timing = [l for l in out.stdout.splitlines() if l.startswith("TIMING")]
    print(timing[0] if timing else out.stdout + out.stderr)
    OUT.mkdir(parents=True, exist_ok=True)
    for name, n in shots.items():
        Image.open(ROOT / f"build/phosphor-deep-f{n}.png").convert("RGB").save(OUT / f"{name}.png", optimize=True)
        print(f"{name}: frame {n}")

    # the options page, the phosphor set to amber
    args = ["node", str(CHECK), str(ROM), "--cart", "3E", "--frames", "260", "--shots", "250",
            "--tap", "down@50", "--tap", "fire@80", "--tap", "down@140", "--tap", "down@170",
            "--tap", "right@200", "--tap", "right@230"]
    subprocess.run(args, capture_output=True, text=True)
    Image.open(ROOT / "build/phosphor-deep-f250.png").convert("RGB").save(OUT / "options.png", optimize=True)
    print("options: frame 250")


if __name__ == "__main__":
    main()
