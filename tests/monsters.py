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
moment starting a new game. Then the ending: down to the treasure and up
and out, each level as it was left, and the win screen. Then gear: a
sword and armour picked up, the message and the status line. Last, the
difficulty: monsters 1 harder, healing half as fast, by option or switch.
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


def level_ram(lab):
    """The cartridge RAM bank the level is in: bank DEPTH."""
    return lab.m.e3ram[lab.z("DEPTH")]


def level_seed(lab):
    """The seed the level was made from, from its record."""
    rec = 32 * mkdata.REC_ROW + mkdata.REC_SEED
    ram = level_ram(lab)
    return ram[rec] | ram[rec + 1] << 8
STICK = {(1, 0): "R", (-1, 0): "L", (0, 1): "D", (0, -1): "U",
         (1, 1): "RD", (-1, 1): "LD", (1, -1): "RU", (-1, -1): "LU"}


def bcd(v):
    return (v >> 4) * 10 + (v & 15)


def mons(lab):
    ram = level_ram(lab)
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
    ram = level_ram(lab)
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
        if m.pc == entry and m.e3slice == 7:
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
           gold, lab.z("ATK"), lab.z("DEF"), bcd(lab.z("HPMAX")), mons(lab))
    want = (g.px, g.py, g.hp, g.turns, g.dead, g.gold, g.atk, g.dfn, g.hpmax, g.mons)
    return got == want, got, want


def new_level(lab, g=None):
    """The level made, and its model; the player as g left it (None: a new game)."""
    for _ in range(120):
        if lab.z("RST") == 1:
            break
        lab.frame()
    lev = gen.Level(level_seed(lab), lab.z("DEPTH"))
    if g is None:
        return lev, rules.Game(lev)
    return lev, rules.Game(lev).carry(g)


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
        if g.got:                                         # (the ending has its own test)
            lab.press(reset=True)
            lev, g = new_level(lab)
            levels += 1
            continue
        stairs = lev.stairs                               # (on the last level, the treasure)
        if (g.px, g.py) == stairs and g.tile(*stairs) == gen.T_STAIRS and pick.random() < 0.7:
            lab.press(fire=True)
            lev, g = new_level(lab, g)
            levels += 1
            if mons(lab) != lev.monsters:
                wrong.append((t, "placed", mons(lab), lev.monsters))
            continue
        roll = pick.random()
        before = sum(1 for m in g.mons if m)
        things_before = sum(1 for y in range(gen.H) for x in range(gen.W) if g.tile(x, y) >= gen.T_GOLD)
        if roll < 0.1 and g.tile(g.px, g.py) != gen.T_STAIRS:   # (fire on the stairs goes down)
            g.fire()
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
    ram, sym = level_ram(lab), lab.sym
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
    ram = level_ram(lab)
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


def put(lab, g, x, y):
    """The player to column x, row y, in the cartridge and the model."""
    lab.m.ram[lab.sym["PX"] & 0x7F], lab.m.ram[lab.sym["PY"] & 0x7F] = x, y
    g.px, g.py = x, y


def ending(r):
    """The way to the end: down the stairs to level 9 (the dragon asleep on
    level 8's), the treasure, then up through every level as it was left
    (once down again and back), and out of level 1: the win screen."""
    lab = Lab(str(ROM), str(SYM))
    m, sym = lab.m, lab.sym
    call, gstep, longest, open_ = sym["FarCall"], sym["GSTEP"] & 0x7F, {}, []
    step = m.step

    def profiled():                                       # Load and Stir: FarCall 0 at their GSTEP
        if m.pc == call and m.x == 0 and m.ram[gstep] in (sym["GEN_LOAD"], sym["GEN_STIR"]):
            open_.append((m.ram[gstep], m.clk, m.sp))
        step()
        while open_ and m.sp > open_[-1][2]:
            k, start, _ = open_.pop()
            longest[k] = max(longest.get(k, 0), m.clk - start)

    m.step = profiled
    lab.frames(40)
    lab.press(fire=True)
    lev, g = new_level(lab)
    t0 = lab.z("TURNS")
    g.fire()
    lab.press(fire=True)                                  # on the stairs up, no treasure
    idle(lab)
    msg = screen(lab)[0].rstrip()
    r.append((lab.z("DEPTH") == 1 and same(lab, g)[0] and lab.z("TURNS") == t0 + 1 and msg == "THE TREASURE IS BELOW.",
              f"fire on the stairs up without the treasure: a wait, and {msg!r}"))
    games, kept = {1: g}, {}
    while lab.z("DEPTH") < mkdata.LAST_DEPTH:
        put(lab, g, *lev.stairs)
        assert g.fire() == "down"
        kept[lab.z("DEPTH")] = bytes(level_ram(lab)[:32 * 12])
        lab.press(fire=True)
        lev, g = new_level(lab, g)
        games[lab.z("DEPTH")] = g
    dragon = [m for m in games[mkdata.DRAGON_DEPTH].lev.monsters if m and m[2] == mkdata.DRAGON]
    r.append((len(dragon) == 1 and tuple(dragon[0][:2]) == games[mkdata.DRAGON_DEPTH].lev.stairs,
              f"level {mkdata.DRAGON_DEPTH}: the dragon asleep on the stairs down"))
    # the treasure: step onto it from beside it
    tx, ty = lev.stairs
    beside = [(dx, dy) for dx, dy in STICK if g.tile(tx - dx, ty - dy) == gen.T_FLOOR]
    free = [(dx, dy) for dx, dy in beside if g.monster_at(tx - dx, ty - dy) is None]
    if not free:                                          # a monster in the way: gone
        n = g.monster_at(tx - beside[0][0], ty - beside[0][1])
        g.mons[n] = None
        level_ram(lab)[32 * mkdata.FIELDS.index("F_Y") + mkdata.MON_COL + n] = 0xFF
        free = beside[:1]
    d = free[0]
    put(lab, g, tx - d[0], ty - d[1])
    g.step(*d)
    lab.press(STICK[d])
    idle(lab)
    ok, got, want = same(lab, g)
    r.append((ok and lab.z("GOT") == 1 and screen(lab)[0].rstrip() == "THE TREASURE! CLIMB OUT!",
              f"level 9: the treasure taken, {got[5]} gold, the message {screen(lab)[0].rstrip()!r}"))
    # up, level by level, each as it was left; at level 5, down once and back
    wrong, screens, again, risen, fought = [], 0, False, 0, True
    while True:
        here = lab.z("DEPTH")
        put(lab, g, *g.lev.start)
        way = g.fire()
        if way == "out":
            break
        if here == 4 and not again:                      # down again from 4, to 5's stairs up
            put(lab, g, *g.lev.stairs)
            way, again = g.fire(), True
        kept[here] = bytes(level_ram(lab)[:32 * 12])
        lab.press(fire=True)
        for _ in range(120):
            if lab.z("RST") == 1:
                break
            lab.frame()
        there = here + (1 if way == "down" else -1)
        wraiths_before = sum(1 for mm in games[there].mons if mm and mm[2] == mkdata.WRAITH)
        g = games[there].carry(g, new=False)               # (and the level stirs)
        rooms = [tuple(lab.z(t, i) for t in ("RoomX0", "RoomY0", "RoomX1", "RoomY1")) for i in range(6)]
        idle(lab)
        ok, got, want = same(lab, g)
        now = level_ram(lab)[:32 * 12]                   # the tiles (as seen, the stairs' room may be
        unchanged = all((now[i] ^ kept[there][i]) & 0x7F == 0  # more) and the record; the monsters stirred
                        for i in range(32 * 12) if i % 32 < gen.W or i >= 32 * gen.H)
        risen += sum(1 for mm in g.mons if mm and mm[2] == mkdata.WRAITH) - wraiths_before
        lines = screen(lab)
        shown = lines[1:12] == want_level(lab, g)
        screens += shown
        msg = lines[0].rstrip()
        if not (ok and unchanged and rooms == g.lev.rooms and lab.z("DEPTH") == there and shown
                and msg == ("YOU CLIMB. THE DEAD RISE" if way == "up" else "YOU GO DOWN THE STAIRS.")):
            wrong.append((here, way, there, ok, unchanged, rooms == g.lev.rooms, shown, msg))
            if not shown:
                for a, b in zip(lines[1:12], want_level(lab, g)):
                    print(f"  |{a}|  |{b}|")
        if there == 3 and not g.dead:                    # here, the risen come: a step off the
            d = next(d for d in STICK                     # stairs, then waits
                     if g.tile(g.px + d[0], g.py + d[1]) == gen.T_FLOOR and g.monster_at(g.px + d[0], g.py + d[1]) is None)
            lab.m.ram[lab.sym["HP"] & 0x7F] = lab.m.ram[lab.sym["HPMAX"] & 0x7F] = 0x50   # (a hero who got
            g.hp = g.hpmax = 50                                                         # this far)
            for k in range(6):
                if k == 0:
                    g.step(*d)
                    lab.press(STICK[d])
                else:
                    g.wait()
                    lab.press(fire=True)
                idle(lab)
                ok_, got_, want_ = same(lab, g)
                if not ok_ and fought:
                    print("cartridge", got_)
                    print("model    ", want_)
                fought = ok_ and fought
                if g.dead:
                    break
    awake = all(mm[4] & rules.AWAKE for d, gg in games.items() if d != mkdata.LAST_DEPTH   # (9: not entered again)
                for mm in gg.mons if mm)
    r.append((fought, "on level 3, a step and five waits with the risen on their way: the cartridge the model's after each"))
    r.append((not wrong and again and risen > 0 and awake,
              f"up from 9 to 1 (and down once): each level as it was left, the rooms, "
              f"the player on the stairs the way they came, {screens} screens as remembered; "
              f"every monster awake and {risen} wraiths risen, as the model has them"
              + (f"; NOT {wrong[:3]}" if wrong else "")))
    table = sym["GenTicks"]
    for k, name in ((sym["GEN_LOAD"], "entering a level again (Load)"), (sym["GEN_STIR"], "a place stirring (Stir)")):
        ask = lab.rom[3 * 0x800 + (table - 0xF000) + k]
        need = longest.get(k, 0) / 64
        r.append((0 < need and need + 2 <= ask, f"{name}: {need:.1f} ticks at most, asks for {ask}"))
    lab.press(fire=True)                                  # out of level 1
    lab.frames(20)
    lab.press(fire=True)                                  # too soon: nothing
    early = lab.z("RST") == 3
    lab.frames(90)
    scr = screen(lab)
    want = [mkdata.expand(t, values={**{c: " " for c in mkdata.PLACE}, **dict(zip("efgh", f"{g.gold:04d}"))})
            for t in mkdata.WIN]
    r.append((lab.z("RST") == 3 and scr[0].rstrip() == "YOU ESCAPE! PRESS FIRE." and scr[1:12] == want,
              "out: the win screen\n" + "\n".join(f"        |{l}|" for l in scr)))
    lab.press(fire=True)
    lab.frames(60)
    r.append((early and lab.z("RST") == 1 and lab.z("DEPTH") == 1 and lab.z("GOT") == 0 and lab.z("GOLD") == 0
              and lab.z("GOLD", 1) == 0, "fire at once does nothing; a second later a new game, the treasure gone"))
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
    ram, y = level_ram(lab), 2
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
        if m.pc == entry and m.e3slice == 6:
            open_.append((m.clk, m.sp))
        step()
        while open_ and m.sp > open_[-1][1]:
            longest[0] = max(longest[0], m.clk - open_.pop()[0])

    m.step = profiled
    m.ram[z("DIRTY")] = 0xFF
    lab.frames(10)
    need, ask = longest[0] / 64, sym["COMPOSE_TICKS"]
    r.append((0 < need and need + 2 <= ask, f"Compose at worst: {need:.1f} ticks, asks for {ask}"))


def difficulty(r):
    """MONSTERS (the left switch) and HEALING (the right): each setting
    SWITCH, NORMAL or HARD/SLOW against the switch at A or B. Monsters:
    four waits beside an awake one, the HP the model's with one more damage
    or not. Healing: HP 5, sixteen waits in the start's room (no monster
    there), 2 HP back, or 1 if slow."""
    def waits(lab, g, n, **sw):
        for _ in range(n):
            g.wait()
            lab.run.frame(fire=True, **sw)
            for _ in range(35):
                lab.run.frame(**sw)

    def start(opt, value):
        lab = Lab(str(ROM), str(SYM))
        lab.m.ram[lab.sym[opt] & 0x7F] = value
        lab.frames(40)
        lab.press(fire=True)
        return lab, new_level(lab)

    for opt, switch, hard in ((0, False, False), (0, True, True), (1, True, False), (2, False, True)):
        lab, (lev, g) = start("OPT_MON", opt)
        g.hard = hard
        n = next(i for i, m in enumerate(lev.monsters) if m)
        x, y = lev.monsters[n][:2]
        spot = next((x + dx, y + dy) for dx, dy in ((-1, 0), (1, 0), (0, -1), (0, 1))
                    if g.tile(x + dx, y + dy) == gen.T_FLOOR)
        put(lab, g, *spot)
        g.mons[n][4] = rules.AWAKE
        level_ram(lab)[32 * 4 + mkdata.MON_COL + n] = rules.AWAKE
        waits(lab, g, 4, left_a=switch)
        ok, got, want = same(lab, g)
        r.append((ok, f"MONSTERS {('SWITCH', 'NORMAL', 'HARD')[opt]}, left switch {'A' if switch else 'B'}: "
                  f"four waits beside a {mkdata.MONSTERS[g.mons[n][2]][0]}, HP {got[2]}, the model's {want[2]}"
                  f" ({'one harder' if hard else 'not harder'})"))
    for opt, switch, slow in ((0, False, False), (0, True, True), (1, True, False), (2, False, True)):
        lab, (lev, g) = start("OPT_HEAL", opt)
        g.slow = slow
        lab.m.ram[lab.sym["HP"] & 0x7F] = 0x05
        g.hp = 5
        waits(lab, g, 16, right_a=switch)
        ok, got, want = same(lab, g)
        r.append((ok and got[2] == (6 if slow else 7), f"HEALING {('SWITCH', 'NORMAL', 'SLOW')[opt]}, right switch "
                  f"{'A' if switch else 'B'}: HP 5 and 16 waits, HP {got[2]}, the model's {want[2]}"))


def main():
    turns = int(sys.argv[1]) if len(sys.argv) > 1 else 600
    r = []
    play(r, turns)
    death(r)
    ending(r)
    gear(r)
    compose_worst(r)
    difficulty(r)
    report(r)


if __name__ == "__main__":
    main()
