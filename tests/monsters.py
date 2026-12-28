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
sys.path.insert(0, str(ROOT / "tests"))
from cart import ROM, SYM, DEEP, FOUR, level_ram, level_seed, poke, enter, made, sync, new_level   # noqa: E402
import rules                           # noqa: E402
import mkmap                           # noqa: E402
import password                        # noqa: E402

G = dict(G)
G["\\"] = [".#.", ".#.", ".#.", ".#.", ".#."]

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


def play(r, turns):
    lab = Lab(str(ROM), str(SYM))
    longest = timed(lab)
    lab.frames(40)
    enter(lab, 0)
    lev, g = new_level(lab)
    sites = [1, 2, 3, 4, 5, DEEP, 0] * 10                # each new game the next dungeon
    r.append((mons(lab) == lev.monsters, f"level 1: the monsters where the model puts them: {mons(lab)}"))
    pick = random.Random(7)
    wrong, checked, levels, kills, hits, shown, screens, deaths, taken, gear = [], 0, 1, 0, 0, 0, 0, 0, 0, 0
    for t in range(turns):
        if g.dead:
            deaths += 1
            lab.frames(70)
            lab.press(fire=True)                          # to the map
            lab.frames(10)
            site = sites.pop(0)
            enter(lab, site, FOUR if site == DEEP else 0)
            lev, g = new_level(lab)
            levels += 1
            continue
        if g.got:                                         # (the ending has its own test)
            lab.press(reset=True)                         # a new hero, on the map
            site = sites.pop(0)
            enter(lab, site, FOUR if site == DEEP else 0)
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
    enter(lab, DEEP, FOUR)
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
    want = mkdata.expand(mkdata.TOMB[10], name)
    r.append((lab.z("RST") == 2 and lab.z("HP") == 0 and scr[0].rstrip() == "YOU DIE. PRESS FIRE."
              and "REST" in scr[4] and scr[11] == want and scr[12].startswith("HP00/12"),
              "dead: the message, the tombstone, the killer and HP 0\n" + "\n".join(f"        |{l}|" for l in scr)))
    lab.press(fire=True)
    lab.frames(60)
    r.append((early and lab.z("RST") == 4 and lab.z("HP") == 0x12 and lab.z("WORLD") == 0
              and screen(lab)[10].startswith("THE OLD BARROW"),
              "fire at once does nothing; a second later a new hero, on the world map"))
    lab.finish(r)


def gear(r):
    """A sword, then armour, put beside the player and stepped onto: attack
    and defence up by one, the message, the status line; and a thing out of
    the player's room shows as floor."""
    lab = Lab(str(ROM), str(SYM))
    lab.frames(40)
    enter(lab, 0)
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
    enter(lab, DEEP, FOUR)
    lev, g = new_level(lab)
    t0 = lab.z("TURNS")
    g.fire()
    lab.press(fire=True)                                  # on the stairs up, no treasure
    idle(lab)
    msg = screen(lab)[0].rstrip()
    r.append((lab.z("DEPTH") == 1 and same(lab, g)[0] and lab.z("TURNS") == t0 + 1 and msg == "THE PHOSPHOR IS BELOW.",
              f"fire on the stairs up without the Phosphor: a wait, and {msg!r}"))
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
    take_prize(lab, g, lev)                               # the Phosphor (no guardian on it)
    ok, got, want = same(lab, g)
    r.append((ok and lab.z("WORLD") & 0x80 and screen(lab)[0].rstrip() == "THE PHOSPHOR! CLIMB OUT!",
              f"level 9: the Phosphor taken, {got[5]} gold, the message {screen(lab)[0].rstrip()!r}"))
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
        sync(lab, g)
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
    r.append((early and lab.z("RST") == 4 and lab.z("WORLD") == 0 and lab.z("GOLD") == 0
              and lab.z("GOLD", 1) == 0, "fire at once does nothing; a second later a new hero on the map, the gold gone"))
    lab.finish(r)


def take_prize(lab, g, lev):
    """Step onto the last floor's prize from beside it (a monster in the
    only way gone, in both: a test's shortcut)."""
    tx, ty = lev.stairs
    n = g.monster_at(tx, ty)                              # the guardian, asleep on it: gone
    if n is not None:
        g.mons[n] = None
        level_ram(lab)[32 * mkdata.FIELDS.index("F_Y") + mkdata.MON_COL + n] = 0xFF
    beside = [(dx, dy) for dx, dy in STICK if g.tile(tx - dx, ty - dy) == gen.T_FLOOR]
    free = [(dx, dy) for dx, dy in beside if g.monster_at(tx - dx, ty - dy) is None]
    if not free:
        n = g.monster_at(tx - beside[0][0], ty - beside[0][1])
        g.mons[n] = None
        level_ram(lab)[32 * mkdata.FIELDS.index("F_Y") + mkdata.MON_COL + n] = 0xFF
        free = beside[:1]
    d = free[0]
    put(lab, g, tx - d[0], ty - d[1])
    g.step(*d)
    lab.press(STICK[d])
    idle(lab)


def conquest(r):
    """A lesser dungeon, the Old Barrow: down its floors by the stairs, the
    rat king asleep on the shard, the shard taken, the climb out with the
    ghosts risen as the model has them, and on the map: conquered, the hero
    healed, fire there doing nothing, the Deep still sealed."""
    lab = Lab(str(ROM), str(SYM))
    lab.frames(40)
    enter(lab, 0)
    lev, g = new_level(lab)
    games, last = {1: g}, mkdata.DUNGEONS[0][2]
    while lab.z("DEPTH") < last:
        put(lab, g, *lev.stairs)
        g.fire()
        lab.press(fire=True)
        lev, g = new_level(lab, g)
        games[lab.z("DEPTH")] = g
    king = g.monster_at(*lev.stairs)
    r.append((king is not None and g.mons[king][2] == mkdata.DUNGEONS[0][4],
              f"the Old Barrow, floor {last}: the {mkdata.MONSTERS[mkdata.DUNGEONS[0][4]][0]} asleep on the shard"))
    lab.m.ram[lab.sym["HP"] & 0x7F] = lab.m.ram[lab.sym["HPMAX"] & 0x7F] = 0x30   # (a hero who got this far)
    g.hp = g.hpmax = 30
    take_prize(lab, g, lev)
    ok, got, want = same(lab, g)
    msg = screen(lab)[0].rstrip()
    r.append((ok and lab.z("WORLD") & 0x80 and msg == "A SHARD! NOW CLIMB OUT." and got[5] == 100,
              f"the shard taken: {got[5]} gold, {msg!r}"))
    wrong, risen = [], 0
    while True:
        here = lab.z("DEPTH")
        put(lab, g, *g.lev.start)
        way = g.fire()
        lab.press(fire=True)
        if way == "out":
            break
        made(lab)
        g = games[here - 1].carry(g, new=False)
        sync(lab, g)
        idle(lab)
        risen += sum(1 for m in g.mons if m and m[2] == mkdata.GHOST)
        ok, got, want = same(lab, g)
        if not ok:
            wrong.append((here, got, want))
    r.append((not wrong and risen > 0, f"the climb out: each floor the model's, {risen} ghosts risen"
              + (f"; NOT {wrong[:1]}" if wrong else "")))
    lab.frames(60)
    g.conquer()
    scr = screen(lab)
    word = password.make(g.world, g.hpmax, g.atk, g.dfn, g.gold)
    r.append((lab.z("RST") == 4 and lab.z("WORLD") == 1 and bcd(lab.z("HP")) == g.hp == g.hpmax
              and scr[10].startswith("THE OLD BARROW") and scr[11].rstrip() == f"PASSWORD: {word[:4]} {word[4:]}"
              and scr[12].rstrip().endswith("*1"),
              "out: on the map, the Old Barrow conquered, the hero healed, one shard, the model's password\n"
              + "\n".join(f"        |{l}|" for l in scr[9:])))
    lab.press("R")                                        # the password put away
    lab.press("L")
    lab.frames(20)
    done = screen(lab)[11].startswith("CONQUERED. SHARD TAKEN.")
    lab.press(fire=True)
    lab.frames(20)
    again = lab.z("RST") == 4 and screen(lab)[11].rstrip() == f"PASSWORD: {word[:4]} {word[4:]}"
    lab.press("L")                                        # round to the Deep
    lab.frames(20)
    scr = screen(lab)
    r.append((done and again and scr[10].startswith("THE PHOSPHOR DEEP") and scr[11].startswith("SEALED. BRING 4 SHARDS."),
              f"conquered, and fire there shows the password again; the Deep: {scr[11].rstrip()!r}"))
    lab.finish(r)


def chart(lab):
    """The dots of the picture's top 54 rows: the chart."""
    return {(x, y) for x, y in lab.picture(rows=mkmap.H) if y < mkmap.H}


def square(site):
    """The 5 by 5 square of a dungeon's mark, which blinks when it is chosen."""
    x, y = mkmap.SITES[site]
    return {(x + i, y + j) for i in range(-2, 3) for j in range(-2, 3)}


def world_map(r):
    """The world map: the chart dot for dot (tools/mkmap.py), the chosen
    dungeon's mark blinking (its square inverted, then plain, and nothing
    else touched), the choice moving and the old mark put back, a flag over
    each conquered dungeon. Each kind of unit timed."""
    lab = Lab(str(ROM), str(SYM))
    m, sym = lab.m, lab.sym
    entries = {sym["MapUnit"]: "a row of the chart, or a flag", sym["Blink"]: "a row of a blinking mark"}
    asks = {sym["MapUnit"]: sym["MAP_TICKS"], sym["Blink"]: sym["BLINK_TICKS"]}
    longest, open_ = {}, []
    step = m.step

    def profiled():
        if m.pc in entries and m.e3slice == 8:
            open_.append((m.pc, m.clk, m.sp))
        step()
        while open_ and m.sp > open_[-1][2]:
            k, start, _ = open_.pop()
            longest[k] = max(longest.get(k, 0), m.clk - start)

    m.step = profiled
    lab.frames(40)
    lab.press(fire=True)                                  # the title: the map
    lab.frames(40)
    want = mkmap.picture(0)
    seen, plain, inverted = [], 0, 0
    for _ in range(64):                                   # two blinks
        lab.frame()
        got = chart(lab)
        sq = square(0)
        outside = (got - sq) == (want - sq)
        if got == want:
            plain += 1
        elif got & sq == sq - want and outside:
            inverted += 1
        seen.append(outside)
    r.append((all(seen) and plain > 10 and inverted > 10,
              f"the chart dot for dot; the Old Barrow's mark blinking: {plain} frames plain, {inverted} inverted"))
    lab.press("R")                                        # the Sunken Well chosen
    lab.frames(40)
    got = chart(lab)
    r.append((got & square(0) == want & square(0) and (got - square(1)) == (want - square(1)),
              "the choice moved: the barrow's mark put back, only the well's square blinking"))
    # conquered: the barrow and the copper mine, the map entered again (RESET would clear them: a test's shortcut)
    lab.m.ram[sym["WORLD"] & 0x7F] = 0b000101
    lab.m.ram[sym["RoomX0"] & 0x7F] = 0                   # SITE
    lab.m.ram[sym["DUNGEON"] & 0x7F] = 0
    poke(lab, "RoomX0", 0, 3)                             # the chart again from the start: MROW, MPTR
    poke(lab, "RoomX0", sym["MapArt"] & 255, 4)
    poke(lab, "RoomX0", sym["MapArt"] >> 8, 5)
    for _ in range(80):
        lab.frame()
        got = chart(lab)
        if got - square(0) == mkmap.picture(0b000101) - square(0):
            break
    flags = mkmap.picture(0b000101) - mkmap.picture(0)
    r.append((flags <= got and got - square(0) == mkmap.picture(0b000101) - square(0),
              f"a flag over each conquered dungeon: {len(flags)} dots more, as tools/mkmap.py draws them"))
    for k, name in entries.items():
        need = longest.get(k, 0) / 64
        r.append((0 < need and need + 2 <= asks[k], f"{name}: {need:.1f} ticks at most, asks for {asks[k]}"))
    lab.finish(r)


def to_bcd(v):
    return (v // 10) << 4 | v % 10


def continue_screen(lab):
    """From the title to the CONTINUE screen."""
    lab.press("D")
    lab.press(fire=True)
    lab.frames(40)


def type_word(lab, word):
    """The password typed on the CONTINUE screen, a letter at a time: up or
    down to it (the shorter way), then right."""
    for i, c in enumerate(word):
        k = password.ALPHABET.index(c)
        for _ in range(k if k <= 16 else 32 - k):
            lab.press("U" if k <= 16 else "D")
        lab.press("R")


def passwords(r):
    """Passwords (tools/password.py): the map shows the model's for random
    heroes (fire on a conquered dungeon); one typed in with the stick makes
    the hero it holds; random letters are read as the model reads them."""
    rng = __import__("random").Random(5)
    lab = Lab(str(ROM), str(SYM))
    lab.frames(40)
    lab.press(fire=True)                                  # a new adventure: the map
    lab.frames(80)
    wrong = []
    for _ in range(20):
        hero = (rng.randrange(1, 64), rng.randrange(12, 100), rng.randrange(1, 10), rng.randrange(1, 10),
                rng.randrange(0, 1000) * 10)
        world, hpmax, atk, dfn, gold = hero
        poke(lab, "WORLD", world)
        poke(lab, "HPMAX", to_bcd(hpmax))
        poke(lab, "ATK", atk)
        poke(lab, "DEF", dfn)
        poke(lab, "GOLD", to_bcd(gold % 100))
        poke(lab, "GOLD", to_bcd(gold // 100), 1)
        site = next(n for n in range(6) if world >> n & 1)
        poke(lab, "RoomX0", site)                         # SITE: a conquered one
        poke(lab, "DX", 0)                                # MPASS: no password up (fire again opens the report's code)
        lab.press(fire=True)                              # its password
        lab.frames(20)
        got = "".join(password.ALPHABET[lab.z("RoomX0", 16 + i)] for i in range(8))
        line = screen(lab)[11].rstrip()
        want = password.make(*hero)
        if got != want or line != f"PASSWORD: {want[:4]} {want[4:]}":
            wrong.append((hero, got, want, line))
    r.append((not wrong, f"20 heroes' passwords the model's, shown on the map: e.g. {line!r}"
              + (f"; NOT {wrong[:2]}" if wrong else "")))
    # typed in
    hero = (0b001011, 27, 6, 4, 1230)
    word = password.make(*hero)
    lab.press(select=True)
    lab.frames(30)
    continue_screen(lab)
    first = screen(lab)
    type_word(lab, word)
    lab.frames(10)
    shown = screen(lab)[5]
    lab.press(fire=True)
    lab.frames(80)
    got = (lab.z("WORLD"), bcd(lab.z("HPMAX")), lab.z("ATK"), lab.z("DEF"), bcd(lab.z("GOLD", 1)) * 100 + bcd(lab.z("GOLD")))
    r.append((first[0].startswith("WHAT IS THE PASSWORD?") and shown.strip() == f"PASSWORD: {word[:4]} {word[4:]}"
              and lab.z("RST") == 4 and got == hero and bcd(lab.z("HP")) == hero[1],
              f"{word} typed with the stick ({shown.strip()!r}): on the map, the hero {got}"))
    # read back: random letters, and some good ones
    tried, wrong = 0, []
    lab.press(select=True)
    lab.frames(30)
    continue_screen(lab)
    for k in range(30):
        if k % 3 == 0:
            word = password.make(rng.randrange(1, 64), rng.randrange(12, 100), rng.randrange(1, 10),
                                 rng.randrange(1, 10), rng.randrange(0, 1000) * 10)
        else:
            word = "".join(rng.choice(password.ALPHABET) for _ in range(8))
        for i, c in enumerate(word):
            poke(lab, "RoomX0", password.ALPHABET.index(c), 16 + i)
        lab.press(fire=True)
        lab.frames(10)
        want = password.read(word)
        ok = (lab.z("RST") == 4) == (want is not None)
        if want is not None:
            ok = ok and (lab.z("WORLD"), bcd(lab.z("HPMAX")), lab.z("ATK"), lab.z("DEF")) == want[:4]
            lab.press(select=True)
            lab.frames(30)
            continue_screen(lab)
        else:
            ok = ok and screen(lab)[0].startswith("THAT IS NO PASSWORD.")
        tried += 1
        if not ok:
            wrong.append(word)
    r.append((not wrong, f"{tried} passwords tried, good and bad, each read as the model reads it"
              + (f"; NOT {wrong[:3]}" if wrong else "")))
    lab.finish(r)


def compose_worst(r):
    """Compose's worst case, against COMPOSE_TICKS: a half line of things out
    of sight, the player on it, and all six monsters on it, shown."""
    lab = Lab(str(ROM), str(SYM))
    lab.frames(40)
    enter(lab, 0)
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
            if g.dead:                                    # (fire after death would start a new adventure)
                break
            g.wait()
            lab.run.frame(fire=True, **sw)
            for _ in range(35):
                lab.run.frame(**sw)

    def start(opt, value):
        lab = Lab(str(ROM), str(SYM))
        lab.m.ram[lab.sym[opt] & 0x7F] = value
        lab.frames(40)
        enter(lab, DEEP, FOUR)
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
    conquest(r)
    world_map(r)
    passwords(r)
    gear(r)
    compose_worst(r)
    difficulty(r)
    report(r)


if __name__ == "__main__":
    main()
