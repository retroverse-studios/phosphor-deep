#!/usr/bin/env python3
"""Check the options page and what each setting does in the game.

    python3 tests/options.py            (after make)

In the kit's cycle-exact 6507 (kit/tools/labtest.py): the page's text, each
setting changing and going round, fire back to the title, then in the game
(its level made from the seed it reports, by tools/gen.py) the walk speed
(the frames between steps of a held stick), sound off (no note on a bump),
sound on again, and the B/W switch pausing. In the
atari-2600 checker, the screens: flicker shows half the strips a frame and
both frames together read right, and the amber phosphor reaches the game.
"""
import subprocess
import sys
import tempfile
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "kit" / "tools"))
sys.path.insert(0, str(ROOT / "tools"))
from labtest import Lab, report        # noqa: E402
from make_font import G                # noqa: E402
import gen                             # noqa: E402
import mkdata                          # noqa: E402
sys.path.insert(0, str(ROOT / "tests"))
from cart import ROM, SYM, DEEP, FOUR, level_ram, level_seed, poke, enter, made, sync, new_level   # noqa: E402
import screen_text                     # noqa: E402

G = dict(G)
G["\\"] = [".#.", ".#.", ".#.", ".#.", ".#."]

CHECK = Path.home() / ".claude/skills/atari-2600/scripts/check.mjs"
AUDV0 = 0x19
ROOM_DEEP, ROOM_OPTS = 1, 2


def line(lab, n):
    return lab.text(6 * n, G).replace("\\", "|")


def settings(lab):
    return [lab.z("flicker"), lab.z("OPT_SOUND"), lab.z("OPT_PHOS"), lab.z("OPT_WALK"), lab.z("OPT_MON"), lab.z("OPT_HEAL")]


def put(lab, x, y):
    """Put the player at x, y (a test's shortcut: the screen is not redrawn)."""
    lab.m.ram[lab.sym["PX"] & 0x7F] = x
    lab.m.ram[lab.sym["PY"] & 0x7F] = y


def straight(lev):
    """A tile and a direction with four steps on passable tiles ahead."""
    ok = {i for i, (m, _) in enumerate(mkdata.TERRAIN) if m in mkdata.PASSABLE}
    for y in range(gen.H):
        for x in range(gen.W):
            for d, (dx, dy) in (("R", (1, 0)), ("L", (-1, 0)), ("D", (0, 1)), ("U", (0, -1))):
                if all(0 <= x + k * dx < gen.W and 0 <= y + k * dy < gen.H
                       and lev.tiles[y + k * dy][x + k * dx] & 15 in ok for k in range(5)):
                    return x, y, d


def steps(lab, stick, frames):
    """Hold the stick; the frames on which the player moved."""
    moved, last = [], (lab.z("PX"), lab.z("PY"))
    for f in range(frames):
        lab.frame(stick)
        now = (lab.z("PX"), lab.z("PY"))
        if now != last:
            moved.append(f)
            last = now
    for _ in range(5):
        lab.frame()
    return moved


def notes(lab, presses):
    """Play the presses; the values written to AUDV0 meanwhile."""
    seen = []
    lab.m.on_tia = lambda ln, landing, reg, value, pc: seen.append(value) if reg == AUDV0 else None
    for p in presses:
        lab.press(p)
    lab.frames(20)
    lab.m.on_tia = None
    return [v for v in seen if v]


def in_lab(r):
    lab = Lab(str(ROM), str(SYM))
    lab.frames(40)
    entry = lab.text(40, G)                              # the title's lines are 8 dots apart
    r.append((entry.startswith("  OPTIONS"), f"the title's third entry: {entry.rstrip()!r}"))
    lab.press("D")
    lab.press("D")
    lab.press(fire=True)
    lab.frames(40)
    want = {0: "        OPTIONS         ", 2: "> DISPLAY   SCANLINES   ", 3: "  SOUND     ON          ",
            4: "  PHOSPHOR  BY DEPTH    ", 5: "  WALK      NORMAL      ", 6: "  MONSTERS  LEFT SWITCH ",
            7: "  HEALING   RIGHT SWITCH", 8: " " * 24, 9: "UP OR DOWN TO CHOOSE    ",
            10: "LEFT OR RIGHT TO CHANGE ", 11: "FIRE: BACK TO THE TITLE ", 12: "COLOUR SWITCH B/W: PAUSE"}
    got = {n: line(lab, n) for n in want}
    r.append((lab.z("room") == ROOM_OPTS and got == want and settings(lab) == [0] * 6,
              "the options page, every setting at its default" + ("" if got == want else f": {got}")))

    lab.press("R")
    lab.frames(10)
    r.append((settings(lab)[0] == 1 and line(lab, 2) == "> DISPLAY   FLICKER     ", f"right: {line(lab, 2)!r}"))
    lab.press("D"); lab.press("R"); lab.frames(10)
    r.append((settings(lab)[1] == 1 and line(lab, 2).startswith("  DISPLAY") and line(lab, 3) == "> SOUND     OFF         ",
              f"down moves the mark, right turns the sound off: {line(lab, 3)!r}"))
    lab.press("D"); lab.press("L"); lab.frames(10)
    r.append((settings(lab)[2] == 3 and line(lab, 4) == "> PHOSPHOR  WHITE       ", f"left from the first goes round to the last: {line(lab, 4)!r}"))
    lab.press("R"); lab.press("R"); lab.press("R"); lab.frames(10)
    r.append((settings(lab)[2] == 2 and line(lab, 4) == "> PHOSPHOR  AMBER       ", f"right three times: round to AMBER {line(lab, 4)!r}"))
    lab.press("D"); lab.press("R"); lab.frames(10)
    r.append((settings(lab)[3] == 1 and line(lab, 5) == "> WALK      FAST        ", f"walk: {line(lab, 5)!r}"))
    lab.press("D"); lab.press("R"); lab.frames(10)
    r.append((settings(lab)[4] == 1 and line(lab, 6) == "> MONSTERS  NORMAL      ", f"monsters: {line(lab, 6)!r}"))
    lab.press("D"); lab.press("L"); lab.frames(10)
    r.append((settings(lab)[5] == 2 and line(lab, 7) == "> HEALING   SLOW        ", f"healing: {line(lab, 7)!r}"))
    lab.press("D"); lab.frames(10)
    r.append((lab.z("OSEL") == 0 and line(lab, 2).startswith("> DISPLAY"), "down from the last goes round to the first"))
    lab.press("R"); lab.frames(10)                       # display back to scanlines
    r.append((settings(lab) == [0, 1, 2, 1, 1, 2], f"the settings now {settings(lab)}"))

    lab.press(fire=True)
    lab.frames(30)
    r.append((lab.z("room") == 0, "fire goes back to the title"))
    lab.press(fire=True)
    lab.frames(60)
    r.append((lab.z("room") == ROOM_DEEP and lab.z("RST") == 4 and settings(lab) == [0, 1, 2, 1, 1, 2],
              "into the game (the world map), the settings kept"))
    enter(lab, 0)                                        # into the Old Barrow
    made(lab)
    lab.frames(30)
    lev = gen.Level(level_seed(lab), 1, 0)
    x, y, d = straight(lev)                              # somewhere with 4 steps ahead
    put(lab, x, y)
    moved = steps(lab, d, 40)
    gaps = [b - a for a, b in zip(moved, moved[1:])]
    r.append((gaps[:3] == [10, 3, 3], f"walk FAST: a held stick steps at frames {moved}, gaps {gaps} (want 10, 3, 3 ...)"))
    x0, y0, x1, y1 = lev.rooms[lev.start_room]
    put(lab, x0 + 1, y0 + 1)                             # under the start room's top wall
    r.append((notes(lab, ["U", "U", "U"]) == [], "sound OFF: bumping the wall plays nothing"))
    lab.m.ram[lab.sym["OPT_SOUND"] & 0x7F] = 0
    played = notes(lab, ["U"])
    r.append((played and set(played) == {6}, f"sound ON again: the bump's note, volume {sorted(set(played))}"))

    for _ in range(3):
        lab.run.frame(bw=True)
    paused = lab.z("PAUSED") == 1 and lab.z("MSG") == lab.sym.get("MSG_PAUSED", 6)
    for _ in range(30):
        lab.run.frame(bw=True, stick="D")                # down: into the room, if not paused
    for _ in range(20):
        lab.run.frame(bw=True)
    r.append((paused and lab.z("PY") == y0 + 1 and line(lab, 0).startswith("PAUSED. B/W TO COLOUR."),
              f"B/W pauses: the message {line(lab, 0).rstrip()!r}, and a held stick does nothing"))
    lab.frames(5)
    r.append((lab.z("PAUSED") == 0 and line(lab, 0).strip() == "", "colour again: the game goes on, the message gone"))
    lab.finish(r)


def checker_shots(taps, frames, shots):
    with tempfile.TemporaryDirectory() as d:
        rom = Path(d) / "rom.bin"
        rom.write_bytes(ROM.read_bytes())
        args = ["node", str(CHECK), str(rom), "--cart", "3E", "--frames", str(frames),
                "--shots", ",".join(map(str, shots))]
        for t in taps:
            args += ["--tap", t]
        out = subprocess.run(args, capture_output=True, text=True).stdout
        timing = next((l for l in out.splitlines() if l.startswith("TIMING")), out)
        pics = {n: Image.open(Path(d) / f"rom-f{n}.png").convert("RGB") for n in shots}
        names = {n: str(Path(d) / f"rom-f{n}.png") for n in shots}
        text = {n: screen_text.read([names[n]]) for n in shots}
        both = screen_text.read([names[shots[0]], names[shots[1]]]) if len(shots) > 1 else None
        return timing, pics, text, both


def in_checker(r):
    # flicker chosen: one frame reads wrong, two frames together read right
    timing, pics, text, both = checker_shots(["down@50", "down@65", "fire@80", "right@140"], 205, [200, 201])
    r.append(("TIMING OK" in timing, f"flicker: {timing}"))
    one = text[200][2]
    r.append((both[2] == "> DISPLAY   FLICKER     " and one != both[2],
              f"flicker: one frame shows half ({one!r}), two read {both[2]!r}"))
    # amber, in the game
    taps = ["down@50", "down@65", "fire@80", "down@140", "down@170", "right@200", "right@230", "fire@260", "fire@300"]
    timing, pics, text, _ = checker_shots(taps, 445, [440])
    colours = {c for c in pics[440].getdata() if c != (0, 0, 0)}
    status = [l for l in text[440] if l.startswith("HP12/12")]   # (the chart above the text: its lines move)
    r.append(("TIMING OK" in timing and colours == {(210, 164, 74)} and bool(status),
              f"amber phosphor on the world map: colours {colours}, status {status!r}"))


def main():
    r = []
    in_lab(r)
    in_checker(r)
    report(r)


if __name__ == "__main__":
    main()
