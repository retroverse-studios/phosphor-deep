#!/usr/bin/env python3
"""Play a list of single moves in the headless checker and print the screen
(both flicker frames laid over each other) after each one, in the first
dungeon (the title's first entry, then fire on the world map).

    python3 tests/walk.py R R R U R R R R R
Moves: U D L R, two letters for a diagonal (UR, DL...), F for fire.
"""
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
import screen_text  # noqa: E402

CHECK = Path.home() / ".claude/skills/atari-2600/scripts/check.mjs"
NAMES = {"U": "up", "D": "down", "L": "left", "R": "right", "F": "fire"}
GAP = 20          # frames between presses (a tap holds 10)
SETTLE = 12       # frames after a press before looking


def run(moves):
    args = ["node", str(CHECK), str(ROOT / "build/phosphor-deep.bin"), "--cart", "3E", "--tap", "fire@60", "--tap", "fire@100"]
    shots = []
    f = 160
    for m in moves:
        for ch in m:
            args += ["--tap", f"{NAMES[ch]}@{f}"]
        shots += [f + SETTLE, f + SETTLE + 1]
        f += GAP
    args += ["--frames", str(f + 10), "--shots", ",".join(map(str, shots))]
    out = subprocess.run(args, capture_output=True, text=True).stdout
    timing = [l for l in out.splitlines() if l.startswith("TIMING")]
    print(timing[0] if timing else out)
    for i, m in enumerate(moves):
        a = shots[2 * i]
        pics = [ROOT / f"build/phosphor-deep-f{a}.png", ROOT / f"build/phosphor-deep-f{a + 1}.png"]
        lines = screen_text.read([str(p) for p in pics])
        print(f"--- after {i + 1}: {m}")
        for l in lines[:6]:
            print("|" + l + "|")


if __name__ == "__main__":
    run(sys.argv[1:])
