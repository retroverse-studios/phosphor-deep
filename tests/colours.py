#!/usr/bin/env python3
"""Check the colour of every row of every screen, off the television chip.

    python3 tests/colours.py            (after make: both halves, at the same time)
    python3 tests/colours.py screens    or busy, one of them

In the kit's cycle-exact 6507: both players' colours are written on the top
line of each of the 80 rows, before the beam reaches the picture, and are
tools/mkrows.py's for that screen. The title, the options, the CONTINUE
screen, the world map (a place that is open, sealed and conquered), every
dungeon and every floor of the Deep, a message of each kind, the hero near
death (against the rule, worked out here), dead and won; then one colour
for everything, and flicker. Last, new colours are asked for on every frame
of making floors, walking and fighting: no frame may run long.
"""
import random
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT / d) for d in ("kit/tools", "tools", "tests")]
from labtest import Lab, report        # noqa: E402
from rows import bands, colours        # noqa: E402
import mkdata                          # noqa: E402
import mkrows                          # noqa: E402
from mkrows import SAYS, DOES, DANGER, GREEN, AMBER, REGION   # noqa: E402
from cart import ROM, SYM, DEEP, FOUR, enter, made, poke      # noqa: E402

COLUP0, COLUP1 = 0x06, 0x07
LEFT = 68 + 32                          # the picture's first colour clock
MSG = {name: i for i, (name, _) in enumerate(mkdata.MESSAGES)}


def shown(lab):
    """A frame's 80 colours, and whether each was set in time."""
    seen = []
    lab.m.on_tia = lambda line, at, reg, v, pc: seen.append((line, at, reg, v)) if reg in (COLUP0, COLUP1) else None
    lab.frame()
    lab.m.on_tia = None
    a, b = ([(line, at, v) for line, at, q, v in seen if q == reg][-80:] for reg in (COLUP0, COLUP1))
    ok = len(a) == len(b) == 80 and all(at < LEFT for _, at, _ in a + b)
    ok &= all(q[0] - p[0] == 2 for s in (a, b) for p, q in zip(s, s[1:])) and [v for *_, v in a] == [v for *_, v in b]
    return [v for *_, v in a], ok


def short(cols):
    """80 colours as bands, to print."""
    return " ".join(f"{i}:{c:02X}" for i, c in enumerate(cols) if i == 0 or cols[i - 1] != c)


def check(lab, r, what, *pairs, wait=4):
    lab.frames(wait)
    want = colours(bands(*pairs))
    for _ in range(2):                                   # an even frame and an odd
        got, timely = shown(lab)
        if got != want or not timely:
            r.append((False, f"{what}: {short(got)}, wanted {short(want)}" + ("" if timely else " (set late)")))
            return
    r.append((True, f"{what}: {short(want)}"))


def level(place, first=SAYS, last=SAYS):
    return (0, first), (6, place), (72, last)


def near_death(hp, most):
    return 3 * hp <= most


def bcd(n):
    return n // 10 * 16 + n % 10


def screens():
    r = []
    lab = Lab(str(ROM), str(SYM))
    menu = ((0, GREEN), (7, 0x0A), (22, 0x0C), (63, DOES))
    opts = ((0, GREEN), (6, 0x0C), (54, DOES))
    lab.frames(40)
    check(lab, r, "the title", *menu)
    lab.press("D"); lab.press(fire=True); lab.frames(30)
    check(lab, r, "the CONTINUE screen", (0, SAYS), (30, GREEN), (54, DOES))
    lab.press(select=True); lab.frames(30)
    lab.press("D"); lab.press("D"); lab.press(fire=True); lab.frames(30)
    check(lab, r, "the options", *opts)
    lab.press("D"); lab.press("D"); lab.press("R")
    check(lab, r, "the options, PHOSPHOR GREEN", (0, GREEN))
    lab.press("R")
    check(lab, r, "the options, PHOSPHOR AMBER", (0, AMBER))
    lab.press(fire=True); lab.frames(30)
    check(lab, r, "the title in amber", (0, AMBER))
    lab.press(fire=True); lab.frames(30)
    check(lab, r, "the world map in amber", (0, AMBER))
    lab.press(fire=True); made(lab)
    check(lab, r, "a dungeon in amber", (0, AMBER))
    poke(lab, "OPT_PHOS", 3)
    check(lab, r, "a dungeon in white", (0, SAYS))
    poke(lab, "OPT_PHOS", 0)
    lab.press(select=True); lab.frames(30)
    check(lab, r, "SELECT, back to the title, by depth", *menu)

    lab.press(fire=True); lab.frames(30)                 # the world map
    for site, d in enumerate(mkdata.DUNGEONS):
        what = SAYS if site == DEEP else DOES
        check(lab, r, f"the map, {d[0]}" + (", sealed" if site == DEEP else ""),
              (0, GREEN), (54, REGION[d[1]]), (66, what), (72, SAYS))
        lab.press("R")
    poke(lab, "RoomX0", DEEP); poke(lab, "RoomX0", 4, 2)
    check(lab, r, "the map, the Deep, open", (0, GREEN), (54, REGION[3]), (66, DOES), (72, SAYS))
    poke(lab, "RoomX0", 2); poke(lab, "WORLD", 0b100)
    check(lab, r, "the map, a conquered dungeon", (0, GREEN), (54, REGION[1]), (66, SAYS), (72, SAYS))
    lab.press(fire=True)
    check(lab, r, "the map, a password up", (0, GREEN), (54, DOES), (60, REGION[1]), (66, SAYS))

    for site, d in enumerate(mkdata.DUNGEONS[:DEEP]):
        lab.press(reset=True); lab.frames(10)
        enter(lab, site); made(lab)
        check(lab, r, f"in {d[0]}", *level(d[8]))
    lab.press(reset=True); lab.frames(10)
    enter(lab, DEEP, FOUR); made(lab)
    for floor, c in enumerate(mkdata.DEEP_COLOURS, 1):
        poke(lab, "DEPTH", floor)
        check(lab, r, f"the Deep, floor {floor}", *level(c))
    poke(lab, "DEPTH", 1)

    # Down the stairs: the old screen keeps its colours until the new floor is
    # made (RST 1), and the new one has its own within three frames of that.
    lab.press(reset=True); lab.frames(10)
    enter(lab, 1); made(lab); lab.frames(20)
    poke(lab, "DUNGEON", DEEP); poke(lab, "DEPTH", 3); poke(lab, "MSG", MSG["STAIRS"]); lab.frames(4)
    old, new = (colours(bands(*level(c, m))) for c, m in ((0xC8, DOES), (0x2A, SAYS)))
    ram = lab.m.e3ram[3]
    ram[:32 * 12] = lab.m.e3ram[1][:32 * 12]             # the floor the hero stands on, as floor 3
    poke(lab, "PX", ram[32 * mkdata.REC_ROW + mkdata.REC_DOWN]); poke(lab, "PY", ram[32 * mkdata.REC_ROW + mkdata.REC_DOWN + 1])
    lab.frame(fire=True)
    making, early = 0, 0
    while lab.z("RST") == 0 and making < 60:
        making += 1
        early += shown(lab)[0] != old and lab.z("RST") == 0
    lab.frames(2)
    r.append((lab.z("DEPTH") == 4 and making > 3 and not early and shown(lab)[0] == new,
              f"down the stairs: {making} frames making floor {lab.z('DEPTH')} in the old floor's colours, then its own"
              + (f"; NOT: {early} early" if early else "")))
    lab.press(reset=True); lab.frames(10)
    enter(lab, 0); made(lab)

    wrong = []
    for name, text in mkdata.MESSAGES:                   # each message
        poke(lab, "MSG", MSG[name]); lab.frames(3)
        got, _ = shown(lab)
        asks = "FIRE" in text or "B/W" in text
        if got != colours(bands(*level(GREEN, DOES if asks else SAYS))):
            wrong.append((name, short(got)))
    r.append((not wrong, f"{len(MSG)} messages: yellow if they name fire or a switch, else white" + (f"; NOT {wrong}" if wrong else "")))
    poke(lab, "MSG", MSG["NONE"])
    wrong, tried = [], 0
    for most in (12, 15, 21, 40, 66, 98, 99):
        for hp in sorted({1, 2, most // 3 - 1, most // 3, most // 3 + 1, most // 2, 33, 34, 50, most}):
            if 0 < hp <= most:
                poke(lab, "HPMAX", bcd(most)); poke(lab, "HP", bcd(hp)); lab.frames(3)
                got, _ = shown(lab)
                tried += 1
                if got != colours(bands(*level(GREEN, SAYS, DANGER if near_death(hp, most) else SAYS))):
                    wrong.append((hp, most, short(got)))
    r.append((not wrong, f"the hero's line, red at a third of the most HP or less: {tried} cases" + (f"; NOT {wrong[:4]}" if wrong else "")))
    poke(lab, "MSG", MSG["UPSTAIRS"]); poke(lab, "HP", 1)
    check(lab, r, "near death on the stairs", *level(GREEN, DOES, DANGER))
    poke(lab, "HP", 0); poke(lab, "MSG", MSG["DIE"]); poke(lab, "RST", 2)
    check(lab, r, "dead", (0, DOES), (12, GREEN), (66, SAYS), (72, DANGER))
    poke(lab, "HP", 9); poke(lab, "MSG", MSG["WIN"]); poke(lab, "RST", 3)
    check(lab, r, "won", (0, DOES), (12, GREEN), (42, SAYS))
    lab.press("R"); lab.frames(110)
    lab.frames(4)                                         # the report's code: only the two lines of text are the kit's
    seen = []
    lab.m.on_tia = lambda line, at, reg, v, pc: seen.append(v) if reg == COLUP0 else None
    lab.frame()
    lab.m.on_tia = None
    r.append((seen[-16:] == [SAYS] * 8 + [DOES] * 8, f"the report's code: what to do with it white, the way back yellow{'' if seen[-16:] == [SAYS] * 8 + [DOES] * 8 else seen[-16:]}"))

    lab.press(reset=True); lab.frames(10)
    poke(lab, "flicker", 1)
    enter(lab, 4); made(lab)
    check(lab, r, "flicker, in the Ash Crypt", *level(0x46))
    lab.finish(r)
    report(r)


def busy():
    """New colours on every frame, through making floors, walking and fighting."""
    r = []
    lab = Lab(str(ROM), str(SYM))
    lab.frames(40)
    lab.press(fire=True)
    rnd, asked, floors = random.Random(5), 0, 0
    before = len(lab.bad_frames)
    for n in range(10):
        lab.press(reset=True); lab.frames(10)
        enter(lab, n % 7, FOUR if n % 7 == DEEP else 0)
        floors += 1
        for f in range(420):
            poke(lab, "PAINTED", 0x7F)
            poke(lab, "HP", 0x12)
            lab.frame(stick=rnd.choice(["U", "D", "L", "R", "UR", "DL", ""]) if f % 9 == 0 or f % 9 > 5 else "")
            asked += lab.z("nextroom") >= 0x80 and lab.z("nextroom") != 0xFF
    r.append((len(lab.bad_frames) == before and asked > 4000,
              f"new colours on {asked} frames of {floors} floors made and played: {len(lab.bad_frames) - before} ran long"))
    lab.finish(r)
    report(r)


if __name__ == "__main__":
    if sys.argv[1:]:
        {"screens": screens, "busy": busy}[sys.argv[1]]()
    halves = [subprocess.Popen([sys.executable, __file__, half]) for half in ("screens", "busy")]
    sys.exit(max([h.wait() for h in halves]))
