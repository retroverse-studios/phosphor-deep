#!/usr/bin/env python3
"""Check the monsters and the fighting against their model, tools/rules.py.

    python3 tests/monsters.py [TURNS]      (after make; 600 by default)

In the kit's cycle-exact 6507 (kit/tools/labtest.py), and the model beside
it: on each level, the monsters the generator placed (tools/gen.py says
where); then play, a press at a time: at a monster the player sees, else towards the
stairs (attacking whatever is in the way), to a thing in the player's room, sometimes a random way,
sometimes waiting; after a death, a new game. After
every press, when the turn is over, the player, the HP, the turns, the gold,
attack and defence and every monster's five bytes must be the model's, and
now and then the screen too: the level as the player has seen it (things
only in the player's room), the player, the monsters the player sees, the
message naming the monster. On the stairs, down. Each kind of
turn unit is timed against TURN_TICKS. Then death: the HP set to 1 and the
player left beside an awake monster, the tombstone, and fire after a
moment starting a new game. Then gear: a sword and armour picked up, the
message and the status line. Last, the left difficulty switch at A: a
monster hits 1 harder.
"""
import random
import sys
from collections import deque
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "kit" / "tools"))
sys.path.insert(0, str(ROOT / "tools"))
from labtest import Lab, report        # noqa: E402
from make_font import G                # noqa: E402
import gen                             # noqa: E402
import mkdata                          # noqa: E402
import rules                           # noqa: E402

G = dict(G)
G["\\"] = [".#.", ".#.", ".#.", ".#.", ".#."]
ROM, SYM = ROOT / "build/phosphor-deep.bin", ROOT / "build/phosphor-deep.sym"
RAM_MAP = 1
STICK = {(1, 0): "R", (-1, 0): "L", (0, 1): "D", (0, -1): "U",
         (1, 1): "RD", (-1, 1): "LD", (1, -1): "RU", (-1, -1): "LU"}


def bcd(v):
    return (v >> 4) * 10 + (v & 15)


def mons(lab):
    ram = lab.m.e3ram[RAM_MAP]
    out = []
    for n in range(gen.NMON):
        f = [ram[32 * i + mkdata.MON_COL + n] for i in range(5)]
        out.append(None if f[1] == 0xFF else f)
    return out


def idle(lab, most=60):
    """Frames until the turn is over and everything is drawn."""
    for _ in range(most):
        if (lab.z("MTURN") == 0xFF and lab.z("COMPOSED") == 0xFF and lab.z("PENDLIGHT") == 0xFF
                and not any(lab.z("DIRTY", i) for i in range(4))):
            return True
        lab.frame()
    return False


def screen(lab):
    return [lab.text(6 * n, G).replace("\\", "|") for n in range(13)]


def want_level(lab, g):
    """The level lines: what the player has seen, the player, the monsters seen."""
    ram = lab.m.e3ram[RAM_MAP]
    here = g.room(g.px, g.py)
    rows = []
    for y in range(gen.H):
        s = []
        for x in range(gen.W):
            t = ram[32 * y + x]
            if not t & 0x80:
                s.append(" ")
            elif t & 15 >= gen.T_GOLD and (t >> 4 & 7 != here or here == 7):
                s.append(".")                    # a thing out of sight
            else:
                s.append(mkdata.TERRAIN[t & 15][0])
        for m in g.mons:
            if m and m[1] == y and m[4] & rules.SHOWN:
                s[m[0]] = mkdata.MONSTERS[m[2]][1]
        if y == g.py:
            s[g.px] = "@"
        rows.append("".join(s))
    return rows


def route(g, to):
    """The first step of a shortest way to `to`, walking through monsters."""
    a = (g.px, g.py)
    prev, todo = {a: None}, deque([a])
    while todo:
        p = todo.popleft()
        if p == to:
            break
        for dy in (-1, 0, 1):
            for dx in (-1, 0, 1):
                q = (p[0] + dx, p[1] + dy)
                if q in prev or not (0 <= q[0] < gen.W and 0 <= q[1] < gen.H) or g.tile(*q) not in rules.WALK:
                    continue
                if dx and dy and gen.T_DOOR in (g.tile(*p), g.tile(*q)):
                    continue
                prev[q] = p
                todo.append(q)
    if to not in prev or to == a:
        return None
    while prev[to] != a:
        to = prev[to]
    return to[0] - a[0], to[1] - a[1]


def timed(lab):
    """The longest TurnUnit, by MTURN at its start (0, or 1 for a monster)."""
    m, sym = lab.m, lab.sym
    entry, mturn = sym["TurnUnit"], sym["MTURN"] & 0x7F
    longest, open_ = {}, []
    step = m.step

    def profiled():
        if m.pc == entry and m.e3slice == 5:
            open_.append((min(m.ram[mturn], 1), m.clk, m.sp))
        step()
        while open_ and m.sp > open_[-1][2]:
            k, start, _ = open_.pop()
            longest[k] = max(longest.get(k, 0), m.clk - start)

    m.step = profiled
    return longest


def same(lab, g):
    gold = bcd(lab.z("GOLD")) + 100 * bcd(lab.z("GOLD", 1))
    got = (lab.z("PX"), lab.z("PY"), bcd(lab.z("HP")), lab.z("TURNS"), lab.z("RST") == 2,
           gold, lab.z("ATK"), lab.z("DEF"), mons(lab))
    want = (g.px, g.py, g.hp, g.turns, g.dead, g.gold, g.atk, g.dfn, g.mons)
    return got == want, got, want


def new_level(lab, g=None):
    """The level made, and its model; the player as g left it (None: a new game)."""
    for _ in range(120):
        if lab.z("RST") == 1:
            break
        lab.frame()
    lev = gen.Level(lab.z("LSEED") | lab.z("LSEED", 1) << 8, lab.z("DEPTH"))
    if g is None:
        return lev, rules.Game(lev)
    return lev, rules.Game(lev, g.hp, g.hpmax, g.turns, atk=g.atk, dfn=g.dfn, gold=g.gold)


def play(r, turns):
    lab = Lab(str(ROM), str(SYM))
    longest = timed(lab)
    lab.frames(40)
    lab.press(fire=True)
    lev, g = new_level(lab)
    r.append((mons(lab) == lev.monsters, f"level 1: the monsters where the model puts them: {mons(lab)}"))
    pick = random.Random(7)
    wrong, checked, levels, kills, hits, shown, screens, deaths, taken, gear = [], 0, 1, 0, 0, 0, 0, 0, 0, 0
    for t in range(turns):
        if g.dead:
            deaths += 1
            lab.frames(70)
            lab.press(fire=True)
            lev, g = new_level(lab)
            levels += 1
            continue
        stairs = next((x, y) for y in range(gen.H) for x in range(gen.W) if g.tile(x, y) == gen.T_STAIRS)
        if (g.px, g.py) == stairs and pick.random() < 0.7:
            lab.press(fire=True)
            lev, g = new_level(lab, g)
            levels += 1
            if mons(lab) != lev.monsters:
                wrong.append((t, "placed", mons(lab), lev.monsters))
            continue
        roll = pick.random()
        before = sum(1 for m in g.mons if m)
        things_before = sum(1 for y in range(gen.H) for x in range(gen.W) if g.tile(x, y) >= gen.T_GOLD)
        if roll < 0.1 and (g.px, g.py) != stairs:          # (fire on the stairs goes down)
            g.wait()
            lab.press(fire=True)
        else:
            seen = [(m[0], m[1]) for m in g.mons if m and m[4] & rules.SHOWN]
            here = g.room(g.px, g.py)
            things = [(x, y) for y in range(gen.H) for x in range(gen.W)
                      if g.tile(x, y) >= gen.T_GOLD and here != 7 and g.room(x, y) == here]
            d = route(g, seen[0] if seen else things[0] if things else stairs) if roll < 0.75 else None
            if d is None:
                d = pick.choice(list(STICK))
            hp = g.hp
            g.step(*d)
            hits += g.hp < hp
            lab.press(STICK[d])
        kills += before - sum(1 for m in g.mons if m)
        taken += sum(1 for y in range(gen.H) for x in range(gen.W)
                     if g.tile(x, y) >= gen.T_GOLD) < things_before
        gear = max(gear, g.atk + g.dfn - mkdata.P_ATK - mkdata.P_DEF)
        if not idle(lab):
            wrong.append((t, "the turn never ended"))
            break
        ok, got, want = same(lab, g)
        checked += 1
        if not ok:
            wrong.append((t, got, want))
            print(f"turn {t}: the cartridge {got}\n         the model     {want}")
            print("\n".join(g.text()))
            break
        if t % 5 == 0 and not g.dead:
            scr = screen(lab)
            lines = want_level(lab, g)
            shown += sum(1 for m in g.mons if m and m[4] & rules.SHOWN)
            screens += 1
            if scr[1:12] != lines:
                wrong.append((t, "screen"))
                print(f"turn {t}: the screen, and what it should show")
                for a, b in zip(scr[1:12], lines):
                    print(f"  |{a}|  |{b}|")
                break
            msg = mkdata.MESSAGES[lab.z("MSG")][1]
            if "n" in msg and scr[0] != mkdata.expand(msg, mkdata.MONSTERS[g.name][0]):
                wrong.append((t, "message", scr[0]))
    r.append((not wrong, f"{checked} presses over {levels} levels, the cartridge the model's after each: "
              f"{kills} monsters killed, the player hit {hits} times and killed {deaths}, "
              f"{taken} things taken (gear: {gear}), "
              f"{shown} monsters seen on {screens} screens checked"
              + (f"; NOT {wrong[:2]}" if wrong else "")))
    need = {k: v / 64 for k, v in longest.items()}
    tt = lab.sym["TURN_TICKS"]
    for k, name in ((0, "the turn's start, the player's attack"), (1, "a monster")):
        r.append((need.get(k, 99) + 2 <= tt, f"turn unit: {name}, {need.get(k, 0):.1f} ticks at most, asks for {tt}"))
    lab.finish(r)
    return lab


def death(r):
    """HP 1, next to an awake monster, then wait: the tombstone."""
    lab = Lab(str(ROM), str(SYM))
    lab.frames(40)
    lab.press(fire=True)
    lev, g = new_level(lab)
    n = next(i for i, m in enumerate(lev.monsters) if m)
    x, y = lev.monsters[n][:2]
    ram, sym = lab.m.e3ram[RAM_MAP], lab.sym
    spot = next((x + dx, y + dy) for dx, dy in ((-1, 0), (1, 0), (0, -1), (0, 1))
                if g.tile(x + dx, y + dy) == gen.T_FLOOR)
    lab.m.ram[sym["PX"] & 0x7F], lab.m.ram[sym["PY"] & 0x7F] = spot
    lab.m.ram[sym["HP"] & 0x7F] = 1
    ram[32 * mkdata.FIELDS.index("F_FLAGS") + mkdata.MON_COL + n] = rules.AWAKE
    lab.press(fire=True)                               # wait: it attacks
    lab.frames(20)
    lab.press(fire=True)                               # too soon: nothing
    early = lab.z("RST") == 2
    lab.frames(90)
    scr = screen(lab)
    name = mkdata.MONSTERS[lev.monsters[n][2]][0]
    want = mkdata.expand("   KILLED BY THE n", name)
    r.append((lab.z("RST") == 2 and lab.z("HP") == 0 and scr[0].rstrip() == "YOU DIE. PRESS FIRE."
              and "REST" in scr[4] and scr[11] == want and scr[12].startswith("HP00/12"),
              "dead: the message, the tombstone, the killer and HP 0\n" + "\n".join(f"        |{l}|" for l in scr)))
    lab.press(fire=True)
    lab.frames(60)
    r.append((early and lab.z("RST") == 1 and lab.z("HP") == 0x12 and lab.z("DEPTH") == 1
              and screen(lab)[0].startswith("WELCOME"),
              "fire at once does nothing; a second later it starts a new game"))
    lab.finish(r)


def gear(r):
    """A sword, then armour, put beside the player and stepped onto: attack
    and defence up by one, the message, the status line; and a thing out of
    the player's room shows as floor."""
    lab = Lab(str(ROM), str(SYM))
    lab.frames(40)
    lab.press(fire=True)
    lev, g = new_level(lab)
    ram = lab.m.e3ram[RAM_MAP]
    for t, name, msg in ((gen.T_SWORD, "a sword", "A SWORD: ATTACK UP TO 4."),
                         (gen.T_ARMOUR, "armour", "ARMOUR: DEFENCE UP TO 2.")):
        px, py = lab.z("PX"), lab.z("PY")
        d = next((dx, dy) for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1))
                 if ram[32 * (py + dy) + px + dx] & 15 == gen.T_FLOOR
                 and g.monster_at(px + dx, py + dy) is None)
        cell = 32 * (py + d[1]) + px + d[0]
        ram[cell] = ram[cell] & 0xF0 | t
        g.tiles[py + d[1]][px + d[0]] = g.tiles[py + d[1]][px + d[0]] & 0xF0 | t
        g.step(*d)
        lab.press(STICK[d])
        idle(lab)
        scr = screen(lab)
        ok, got, want = same(lab, g)
        r.append((ok and scr[0].rstrip() == msg and ram[cell] & 15 == gen.T_FLOOR,
                  f"{name}: {scr[0].rstrip()!r}, attack {lab.z('ATK')}, defence {lab.z('DEF')}, status {scr[12]!r}"))
    r.append((scr[12] == "HP12/12 $0000 )4 [2 DL 1", f"the status line: {scr[12]!r}"))
    # gold in another room: seen (lit), but shown as floor from here
    here = g.room(g.px, g.py)
    x0, y0, x1, y1 = lev.rooms[(here + 1) % 6]
    cell = 32 * (y0 + 1) + x0 + 1
    ram[cell] = 0x80 | (here + 1) % 6 << 4 | gen.T_GOLD
    lab.m.ram[lab.sym["DIRTY"] & 0x7F] = 0xFF
    lab.m.ram[(lab.sym["DIRTY"] & 0x7F) + 1] = 0xFF
    lab.m.ram[(lab.sym["DIRTY"] & 0x7F) + 2] = 0xFF
    idle(lab)
    far = screen(lab)[1 + y0 + 1][x0 + 1]
    lab.m.ram[lab.sym["PROOM"] & 0x7F] = (here + 1) % 6 << 4
    lab.m.ram[lab.sym["DIRTY"] & 0x7F] = 0xFF
    lab.m.ram[(lab.sym["DIRTY"] & 0x7F) + 1] = 0xFF
    lab.m.ram[(lab.sym["DIRTY"] & 0x7F) + 2] = 0xFF
    idle(lab)
    near = screen(lab)[1 + y0 + 1][x0 + 1]
    r.append((far == "." and near == "$", f"gold in another room shows {far!r}; in the player's room, {near!r}"))
    lab.finish(r)


def compose_worst(r):
    """Compose's worst case, against COMPOSE_TICKS: a half line of things out
    of sight, the player on it, and all six monsters on it, shown."""
    lab = Lab(str(ROM), str(SYM))
    lab.frames(40)
    lab.press(fire=True)
    new_level(lab)
    idle(lab)
    m, sym = lab.m, lab.sym
    ram, y = m.e3ram[RAM_MAP], 2
    for x in range(gen.W):
        ram[32 * y + x] = 0x80 | gen.T_GOLD
    for n in range(gen.NMON):
        for f, v in enumerate((2 * n, y, 0, 3, rules.SHOWN)):
            ram[32 * f + mkdata.MON_COL + n] = v
    z = lambda name: sym[name] & 0x7F
    m.ram[z("PX")], m.ram[z("PY")], m.ram[z("PROOM")] = 11, y, 0x10
    entry, longest, open_ = sym["Compose"], [0], []
    step = m.step

    def profiled():
        if m.pc == entry and m.e3slice == 3:
            open_.append((m.clk, m.sp))
        step()
        while open_ and m.sp > open_[-1][1]:
            longest[0] = max(longest[0], m.clk - open_.pop()[0])

    m.step = profiled
    m.ram[z("DIRTY")] = 0xFF
    lab.frames(10)
    need, ask = longest[0] / 64, sym["COMPOSE_TICKS"]
    r.append((0 < need and need + 2 <= ask, f"Compose at worst: {need:.1f} ticks, asks for {ask}"))


def hard(r):
    """The left difficulty at A: one more damage, the model says the same."""
    for left_a in (False, True):
        lab = Lab(str(ROM), str(SYM))
        lab.frames(40)
        lab.press(fire=True)
        lev, g = new_level(lab)
        g.hard = left_a
        n = next(i for i, m in enumerate(lev.monsters) if m)
        x, y = lev.monsters[n][:2]
        spot = next((x + dx, y + dy) for dx, dy in ((-1, 0), (1, 0), (0, -1), (0, 1))
                    if g.tile(x + dx, y + dy) == gen.T_FLOOR)
        sym = lab.sym
        lab.m.ram[sym["PX"] & 0x7F], lab.m.ram[sym["PY"] & 0x7F] = spot
        g.px, g.py = spot
        g.mons[n][4] = rules.AWAKE
        lab.m.e3ram[RAM_MAP][32 * 4 + mkdata.MON_COL + n] = rules.AWAKE
        for _ in range(4):
            g.wait()
            lab.run.frame(fire=True, left_a=left_a)
            for _ in range(5):
                lab.run.frame(left_a=left_a)
            for _ in range(30):
                lab.run.frame(left_a=left_a)
        ok, got, want = same(lab, g)
        r.append((ok, f"left difficulty {'A' if left_a else 'B'}: four waits beside a {mkdata.MONSTERS[g.mons[n][2]][0]}, "
                  f"HP {got[2]}, the model's {want[2]}"))


def main():
    turns = int(sys.argv[1]) if len(sys.argv) > 1 else 600
    r = []
    play(r, turns)
    death(r)
    gear(r)
    compose_worst(r)
    hard(r)
    report(r)


if __name__ == "__main__":
    main()
