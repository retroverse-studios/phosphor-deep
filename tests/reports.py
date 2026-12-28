#!/usr/bin/env python3
"""The report and its code, on the cartridge, against tools/report.py and tools/send.py.

    python3 tests/reports.py [PART]      (after make; no PART: every part, side by side)

A program plays (tools/campaign.py) and each thing it does is done on the
cartridge too, in the kit's 6507, with the same random numbers. At the end the
code is opened and every square of it must be the one tools/send.py makes from
the same hero. The parts play different heroes: see PARTS. Then the page
itself: the ways in and back, every frame 262 lines, and the longest that each
piece of the work took against the time it is given.
"""
import multiprocessing
import os
import random
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT / "kit" / "tools"), str(ROOT / "tools"), str(ROOT / "tests")]
from labtest import Lab                                                                  # noqa: E402
from cart import ROM, SYM, level_seed, poke, made                                        # noqa: E402
import campaign                                                                          # noqa: E402
import gen                                                                               # noqa: E402
import mkdata                                                                            # noqa: E402
import password                                                                          # noqa: E402
import report                                                                            # noqa: E402
import rules                                                                             # noqa: E402
import send                                                                              # noqa: E402
from make_font import G                                                                  # noqa: E402

STICK = {(1, 0): "R", (-1, 0): "L", (0, 1): "D", (0, -1): "U", (1, 1): "RD", (-1, 1): "LD", (1, -1): "RU", (-1, -1): "LU"}
QS_DONE, ROOM_DEEP, ROOM_CODE = 10, 1, 4


class Wrong(Exception):
    pass


# each piece of work, and the byte of the ROM, or the constant, with the ticks it is given
PIECES = {("CdWords", 11): ("CdNeed", 0), ("CdCopy", 11): ("CdNeed", 1), ("CdWalk", 11): ("CdNeed", 9), ("CdLeave", 11): ("CdNeed", 11),
          ("PkTop", 12): ("PkNeed", 0), ("PkSeeds", 12): ("PkNeed", 1), ("PkLit", 12): ("PkNeed", 2), ("PkScan", 12): ("PkNeed", 3), ("PkLast", 12): ("PkNeed", 4),
          ("PkText", 12): ("PkNeed", 5), ("PkFix", 12): ("PkNeed", 6), ("MakePass", 8): "PASS_TICKS", ("PlanRoom", 5): ("GenTicks", 0),
          ("TurnUnit", 7): "TURN_TICKS"}


def timed(lab):
    """Measure every piece of work from now on. Returns {piece: the most cycles it took}."""
    m, longest, inside = lab.m, {}, []
    entries = {lab.sym[name]: (name, slot) for name, slot in PIECES}
    step = m.step

    def profiled():
        at = entries.get(m.pc)
        if at and m.e3bank is None and m.e3slice == at[1]:
            inside.append((at[0], m.clk, m.sp))
        step()
        while inside and m.sp > inside[-1][2]:
            name, start, _ = inside.pop()
            longest[name] = max(longest.get(name, 0), m.clk - start)

    m.step = profiled
    return longest


def given(lab, name):
    """The ticks a piece of work asks for."""
    slot, ask = next((s, a) for (n, s), a in PIECES.items() if n == name)
    if isinstance(ask, str):
        return lab.sym[ask]
    return lab.rom[(3 if ask[0] == "GenTicks" else slot) * 2048 + (lab.sym[ask[0]] & 0x7FF) + ask[1]]


def settle(lab, most=90):
    """Frames until the turn is over and the next press will be heard."""
    for _ in range(most):
        if lab.z("RST") != 1 or lab.z("MTURN") == 0xFF and lab.z("PENDLIGHT") == 0xFF:
            return
        lab.frame()
    raise Wrong("a turn did not end")


class Both(campaign.Hero):
    """The model, and the cartridge doing the same."""
    lab = None

    def act(self, stick, fire, do):
        lab = self.lab
        self.rng.lo, self.rng.hi = lab.z("RNG"), lab.z("RNG", 1)
        out = do()
        lab.frame(stick, fire)
        lab.frame()
        settle(lab)
        if self.dead != (lab.z("RST") == 2) or lab.z("TURNS") != self.turns or not self.dead and (lab.z("PX"), lab.z("PY"), lab.z("HP")) != (self.px, self.py, report.bcd(self.hp)):
            raise Wrong(f"the cartridge and the model part: {self.px},{self.py} HP {self.hp}, turn {self.turns}, and turn {lab.z('TURNS')} {lab.z('PX')},{lab.z('PY')} HP {lab.z('HP'):x}")
        return out

    def step(self, dx, dy):
        if self.lab is None:
            return super().step(dx, dy)
        return self.act(STICK[dx, dy], False, lambda: campaign.Hero.step(self, dx, dy))

    def wait(self):
        if self.lab is None:
            return super().wait()
        return self.act("", True, lambda: campaign.Hero.wait(self))


def play(lab, order, style, hero=None):
    """The adventure on both. Yields (state, model, log, its floors) after each dungeon, as campaign.play does."""
    log, was = report.Log(hero), None
    for d in order:
        while lab.z("RoomX0") != d:                      # the map: to the place, and in
            lab.press("R")
        lab.frame("", True)
        lab.frame()
        floors, g = [], None
        while True:
            if made(lab, 200) is None:
                raise Wrong("no floor was made")
            settle(lab)
            depth = lab.z("DEPTH")
            if depth > len(floors):
                lev = gen.Level(level_seed(lab), depth, d)
                lev.seed = level_seed(lab)
                new = Both(lev, hard=style.hard) if g is None else Both(lev)
                floors.append(new)
                if g is None:
                    new.log, new.slow = log, style.slow
                    if was or hero:
                        a = was or type("Was", (), dict(zip(("world", "hpmax", "atk", "dfn", "gold"), hero), hp=hero[1], turns=0))
                        for k in ("hp", "hpmax", "turns", "atk", "dfn", "gold", "world"):
                            setattr(new, k, getattr(a, k))
                    log.enter(new.hp)
                else:
                    new.carry(g, True)
                g = new
            else:                                        # a floor made before: what rose is the cartridge's own draw
                g = floors[depth - 1].carry(g, False)
                stirred(lab, g)
            g.lab = lab
            went = campaign.floor(g, style)
            if went is None:
                yield report.DEAD, g, log, floors
                return
            lab.frame("", True)
            lab.frame()
            if went == "out":
                break
        was = g
        if d == mkdata.DEEP:
            yield report.WON, g, log, floors
            return
        g.conquer()
        log.done.append((d, log.turns, log.low))
        log.password = (g.world, g.hpmax, g.atk, g.dfn, g.gold)
        yield report.MAP, g, log, floors


def stirred(lab, g):
    """The monsters of a floor climbed back into, as the cartridge has them (tests/monsters.py holds Stir to the model)."""
    ram = lab.m.e3ram[lab.z("DEPTH")]
    for n in range(gen.NMON):
        f = [ram[32 * i + mkdata.MON_COL + n] for i in range(5)]
        g.mons[n] = None if f[1] == 0xFF else f


def drawn(lab):
    """The squares in the picture's first six strips, from the top row down."""
    lit = lab.picture()
    return [[(c + send.DOT, 19 + r) in lit for c in range(send.N)] for r in range(send.N)]


def opened(lab, most=400):
    """Frames until the code is all there."""
    for n in range(most):
        if lab.z("room") == ROOM_CODE and lab.z("mb") == QS_DONE:
            return n
        lab.frame()
    raise Wrong("the code was not finished")


def check(lab, state, g, log, floors):
    """Open the code from where the hero is, hold it to the model's, and go back."""
    code = report.pack(state, g, log, floors, g.side)
    before = [lab.z(v) for v in ("HP", "HPMAX", "GOLD", "ATK", "DEF", "WORLD", "DUNGEON", "MSG", "MNAME", "DEPTH", "RST")]
    lab.frames(70)                                       # (the wait after an ending)
    old = lab.picture()
    lab.press("" if state == report.MAP else "R", fire=state == report.MAP)
    took = opened(lab)
    if drawn(lab) != send.squares(code):
        ram = lab.m.e3ram[11]
        got, want = list(ram[:len(report.unpack(code))]), report.unpack(code)
        raise Wrong(f"another code: " + (", ".join(f"byte {i} is {a:02x} and not {b:02x}" for i, (a, b) in enumerate(zip(got, want)) if a != b and i < len(want) - 1) or "the report is right"))
    lab.press(fire=True)
    lab.frames(60)
    if before != [lab.z(v) for v in ("HP", "HPMAX", "GOLD", "ATK", "DEF", "WORLD", "DUNGEON", "MSG", "MNAME", "DEPTH", "RST")]:
        raise Wrong("the hero is not as before")
    new = lab.picture()
    if state == report.MAP:                              # (but for the mark that blinks)
        x, y = lab.sym and __import__("mkmap").SITES[lab.z("RoomX0")]
        old, new = ({p for p in v if not (abs(p[0] - x) < 3 and abs(p[1] - y) < 3)} for v in (old, new))
    if old != new:
        raise Wrong(f"the screen is not as before: {len(old ^ new)} dots")
    return code, took


# seed, the dungeons, the way of playing, a password's hero
PARTS = {
    "first try": (3, [0], dict(rest=.3, curious=1), None),
    "three shards": (1, [0, 1, 2], dict(rest=.95), None),
    "the crypt": (2, [4], dict(rest=.7, hard=True), (0b001111, 26, 7, 5, 690)),
    "the Deep": (5, [6], dict(rest=.95, slow=True), (0b111111, 60, 9, 9, 1240)),
    "lost in the Deep": (6, [6], dict(rest=.7), (0b001111, 34, 8, 6, 690)),
    "lets them come": (7, [0, 1], dict(rest=.95, patient=True, sure=.95), None),
    "steps back": (8, [3], dict(rest=.95, patient=True, sure=.95), (0b000111, 22, 7, 5, 520)),
    "home": (4, [6], dict(rest=.6), (0b111111, 99, 9, 9, 3950)),
}


def part(name):
    seed, order, style, hero = PARTS[name]
    lab, out = Lab(ROM, SYM), []
    longest = timed(lab)
    lab.frames(20 + seed)
    try:
        if hero:                                         # CONTINUE, and the password put in by hand
            lab.press("D")
            lab.press(fire=True)
            lab.frames(20)
            for i, c in enumerate(password.make(*hero)):
                poke(lab, "RoomX0", password.ALPHABET.index(c), 16 + i)
        lab.press(fire=True)
        lab.frames(20)
        poke(lab, "OPT_MON", 2 if style.get("hard") else 1)
        poke(lab, "OPT_HEAL", 2 if style.get("slow") else 1)
        st = campaign.Style(random.Random(seed), **style)
        for state, g, log, floors in play(lab, order, st, hero):
            code, took = check(lab, state, g, log, floors)
            out.append((True, f"{name}: {['on the map', 'dead', 'won'][state]}, {mkdata.DUNGEONS[g.lev.dungeon][0]} floor {g.lev.depth}, {log.turns} turns: "
                              f"{len(code)} letters, square for square, in {took} frames"))
    except Wrong as e:
        out.append((False, f"{name}: {e}"))
    lab.finish(out)
    return out, {name: (n, given(lab, name)) for name, n in longest.items()}


def killed(lab):
    """From the title to a tombstone, quickly: HP 1 beside something awake (a test's shortcut)."""
    lab.frames(20)
    lab.press(fire=True)
    lab.frames(20)
    lab.press(fire=True)
    made(lab, 200)
    settle(lab)
    lev = gen.Level(level_seed(lab), 1, 0)
    n = next(i for i, m in enumerate(lev.monsters) if m)
    x, y = lev.monsters[n][:2]
    g = rules.Game(lev)
    poke(lab, "PX", next(x + d for d in (-1, 1) if g.tile(x + d, y) == gen.T_FLOOR))
    poke(lab, "PY", y)
    poke(lab, "HP", 1)
    lab.m.e3ram[1][32 * 4 + mkdata.MON_COL + n] = rules.AWAKE
    for _ in range(40):
        if lab.z("RST") == 2:
            break
        lab.press(fire=True)
        settle(lab)
    lab.frames(80)


def ways(name):
    """The code's page: in, and out of it at every moment; SELECT and RESET; the display and the phosphor settings; what is on the screen."""
    out = []
    for display, colour in ((0, 0), (1, 2)):
        lab = Lab(ROM, SYM)
        longest = timed(lab)
        killed(lab)
        poke(lab, "flicker", display)
        poke(lab, "OPT_PHOS", colour)
        lab.frames(8)
        tomb = lab.picture()
        words = [lab.text(6, G)]
        for wait in list(range(0, 14)) + [20, 45, 70, 200]:
            lab.frame("R")
            lab.frames(wait)
            lab.frame("L" if wait % 2 else "", fire=wait % 2 == 0)
            lab.frames(24)
            if lab.z("RST") != 2 or lab.z("room") != ROOM_DEEP or lab.picture() != tomb:
                out.append((False, f"out again after {wait} frames: not the tombstone as it was"))
        lab.press("R")
        opened(lab)
        words += [lab.text(66, G), lab.text(72, G)]
        out.append((words == [mkdata.HINT.ljust(24), *send.WORDS], f"display {display}, phosphor {colour}: in, and out again after 0 to 200 frames; {words}"))
        code = drawn(lab)
        seen = shown(lab)
        out.append((seen == code, "the television has the code, each square two lines high and a dot wide" + ("" if seen == code else ": NOT")))
        if display:
            lab.press(select=True)
            lab.frames(30)
            out.append((lab.z("room") == 0, "SELECT goes to the title"))
        else:
            lab.press(reset=True)
            lab.frames(30)
            out.append((lab.z("RST") == 4 and lab.z("HP") == 0x12 and lab.z("room") == ROOM_DEEP and not any(lab.m.e3ram[11][1:30]), "RESET starts a new adventure, and its log is empty"))
        lab.finish(out)
    return out, {name: (n, given(lab, name)) for name, n in longest.items()}


def shown(lab):
    """The squares as the beam draws them: a frame's writes to the players' shapes, put where they land."""
    m = lab.m
    m.logging, m.writes = True, []
    top = m.line()
    lab.frame()
    m.logging = False
    rows = {}
    old, new = [0, 0], [0, 0]                            # both players wait for the other's write (VDELP)
    writes = [(ln - top, cyc, reg, v) for ln, cyc, reg, v, _ in m.writes if reg in (0x1B, 0x1C)]
    lines = sorted({w[0] for w in writes})
    for ln in lines:
        eight = [None] * 6
        ws = [w for w in writes if w[0] == ln]
        if len(ws) != 7:
            continue
        for _, cyc, reg, v in ws:
            k = reg - 0x1B
            new[k] = v
            old[1 - k] = new[1 - k]
            for i in range(6):                           # copy i starts at dot 56 + 8i: what stands there when the beam comes
                if 68 + 56 + 8 * i >= cyc * 3:
                    eight[i] = old[i % 2]
        rows[ln] = eight
    if len(rows) != 2 * send.N:
        return f"{len(rows)} lines"
    out = []
    for i, ln in enumerate(sorted(rows)):
        dots = "".join(f"{b:08b}" for b in rows[ln])
        if i % 2 == 0:
            out.append([c == "1" for c in dots[send.DOT:send.DOT + send.N]])
        elif out[-1] != [c == "1" for c in dots[send.DOT:send.DOT + send.N]]:
            return f"line {ln} is not as the one above"
    return out


def one(name):
    return ways(name) if name == "ways" else part(name)


def main():
    names = sys.argv[1:] or [*PARTS, "ways"]
    with multiprocessing.get_context("fork").Pool(max(1, min(len(names), (os.cpu_count() or 2) - 2))) as pool:
        ran = pool.map(one, names, 1)
    results, most = [r for one, _ in ran for r in one], {}
    for _, longest in ran:
        for name, (n, ask) in longest.items():
            most[name] = max(most.get(name, (0, 0)), (n, ask))
    for name, (n, ask) in most.items():
        results.append((n / 64 + 2 <= ask, f"{name}: {n / 64:.1f} ticks at most, asks for {ask}"))
    for good, text in results:
        print(("  ok    " if good else "  FAIL  ") + text)
    print("ALL PASS" if all(g for g, _ in results) else "SOMETHING FAILED")
    sys.exit(0 if all(g for g, _ in results) else 1)


if __name__ == "__main__":
    main()
