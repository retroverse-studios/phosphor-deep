#!/usr/bin/env python3
"""Check the cartridge's dungeon generator against its model, tools/gen.py.

    python3 tests/levels.py [DEEP_GAMES]      (after make; 4 by default)

First the model alone: every one of the 65,535 seeds makes a level that can
be walked from the start to the stairs, with one door or more in every
room. Then the cartridge, in the kit's cycle-exact 6507
(kit/tools/labtest.py): start a game, and on each level read the seed it
was made from (its record), make the same level in the model, and compare every
tile in cartridge RAM, the rooms, where the player starts, and the monsters. On the first
levels the screen too: the start's room lit, the tiles round the player,
nothing else. Then put the player on the stairs and press fire, for the
next level; on level 9, the treasure's, check there are no stairs down and
press RESET for a new game. Each kind of generator unit is timed against the ticks the
game asks for it (GenTicks).
"""
import sys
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

G = dict(G)
G["\\"] = [".#.", ".#.", ".#.", ".#.", ".#."]

SCREEN_LEVELS = 3        # levels whose screen is checked too


def model_check(r):
    bad = [s for s in range(1, 65536) if gen.Level(s, 1 + s % 9).problems()]
    r.append((not bad, f"the model: all 65,535 seeds make a level walkable from start to stairs"
              + (f"; NOT {len(bad)}, e.g. seed {bad[0]}: {gen.Level(bad[0]).problems()[:2]}" if bad else "")))
    fixed = [(d, f) for d in range(DEEP) for f in range(1, mkdata.DUNGEONS[d][2] + 1)
             if gen.Level(mkdata.floor_seed(d, f), f, d).problems()]
    r.append((not fixed, f"the model: every floor of the six lesser dungeons good" + (f"; NOT {fixed}" if fixed else "")))


def timed(lab):
    """Time each generator unit (FarCall 0), by GSTEP at its start, and Reveal as GEN_DONE:
    {gstep: longest cycles}."""
    m, sym = lab.m, lab.sym
    call, gstep, reveal = sym["FarCall"], sym["GSTEP"] & 0x7F, sym["Reveal"]
    longest, open_ = {}, []
    step = m.step

    def profiled():
        if m.pc == call and m.x == 0:                    # FarCall's routine 0: the generator
            open_.append((m.ram[gstep], m.clk, m.sp))
        elif m.pc == reveal and m.e3slice == 3:
            open_.append((sym["GEN_DONE"], m.clk, m.sp))
        step()
        while open_ and m.sp > open_[-1][2]:
            g, start, _ = open_.pop()
            longest[g] = max(longest.get(g, 0), m.clk - start)

    m.step = profiled
    return longest


def _until_made(lab, most=120):
    for n in range(most):
        if lab.z("RST") == 1:
            return n
        lab.frame()
    return None


def view(lev, px, py):
    """The 11 level lines the screen should show: the start's room lit and
    the tiles round the player seen."""
    seen = set()
    x0, y0, x1, y1 = lev.rooms[lev.start_room]
    seen |= {(x, y) for x in range(x0, x1 + 1) for y in range(y0, y1 + 1)}
    seen |= {(px + dx, py + dy) for dx in (-1, 0, 1) for dy in (-1, 0, 1)}
    rows = []
    for y in range(gen.H):
        s = "".join(mkdata.TERRAIN[lev.tiles[y][x] & 15][0] if (x, y) in seen else " " for x in range(gen.W))
        if y == py:
            s = s[:px] + "@" + s[px + 1:]
        rows.append(s)
    return rows


def lab_check(r, deep_games):
    """Every floor of the six lesser dungeons (each the same place every
    visit: its floors made from their fixed seeds), then the Deep, all nine
    floors, deep_games times. Each floor against the model."""
    lab = Lab(str(ROM), str(SYM))
    longest = timed(lab)
    lab.frames(40)
    sym = lab.sym
    made_, mismatches, frames, placed, records, prizes, guards, fixed = 0, [], [], 0, 0, 0, 0, 0
    plan = [(d, 0) for d in range(DEEP)] + [(DEEP, FOUR)] * deep_games
    for game, (site, world) in enumerate(plan):
        enter(lab, site, world)
        dun = mkdata.DUNGEONS[site]
        while True:
            n = made(lab)
            if n is None:
                r.append((False, f"{dun[0]}, floor {lab.z('DEPTH')}: never finished"))
                break
            frames.append(n)
            seed, depth = level_seed(lab), lab.z("DEPTH")
            lev = gen.Level(seed, depth, lab.z("DUNGEON"))
            if site != DEEP:
                fixed += seed == mkdata.floor_seed(site, depth)
            ram = level_ram(lab)
            tiles = [[ram[32 * y + x] & 0x7F for x in range(gen.W)] for y in range(gen.H)]
            rooms = [tuple(lab.z(t, i) for t in ("RoomX0", "RoomY0", "RoomX1", "RoomY1")) for i in range(6)]
            where = (lab.z("PX"), lab.z("PY"))
            mons = [None if ram[32 + mkdata.MON_COL + n] == 0xFF else [ram[32 * f + mkdata.MON_COL + n] for f in range(5)]
                    for n in range(gen.NMON)]
            placed += sum(1 for m in mons if m)
            rec = [ram[32 * mkdata.REC_ROW + x] for x in range(32)]
            record = (tuple(tuple(rec[6 * t + i] for t in range(4)) for i in range(6)),
                      tuple(rec[mkdata.REC_DOWN:mkdata.REC_DOWN + 2]), tuple(rec[mkdata.REC_UP:mkdata.REC_UP + 2]))
            records += record == (tuple(lev.rooms), lev.stairs, lev.start)
            if tiles != lev.tiles or rooms != lev.rooms or where != lev.start or mons != lev.monsters:
                mismatches.append((dun[0], depth, seed, tiles != lev.tiles, rooms != lev.rooms, where, lev.start))
                if len(mismatches) == 1:
                    print(f"{dun[0]}, floor {depth}, seed {seed:#06x}: the model")
                    print("\n".join(lev.text()))
                    print("the cartridge")
                    print("\n".join("".join(mkdata.TERRAIN[t & 15][0] for t in row) for row in tiles))
            made_ += 1
            if game == 0 and depth <= SCREEN_LEVELS:
                lab.frames(90)                           # time to draw the screen
                got = [lab.text(6 * (1 + y), G).replace("\\", "|") for y in range(gen.H)]
                want = view(lev, *lev.start)
                msg = lab.text(0, G).rstrip()
                want_msg = "INTO THE DARK YOU GO." if depth == 1 else "YOU GO DOWN THE STAIRS."
                r.append((got == want and msg == want_msg,
                          f"{dun[0]}, floor {depth} (seed {seed:#06x}) on screen: the start's room and round the "
                          f"player, message {msg!r}" + ("" if got == want else
                                                       "\n" + "\n".join(f"        |{g}|  |{w}|" for g, w in zip(got, want)))))
            if depth == (dun[5] or dun[2]):              # the guard floor: the guardian on the stairs or prize
                guards += any(m and m[2] == dun[4] and tuple(m[:2]) == lev.stairs for m in mons)
            if depth == dun[2]:                          # the last: the prize, no stairs down; a new game
                kinds = {t & 15 for row in tiles for t in row}
                prizes += gen.T_TREASURE in kinds and gen.T_STAIRS not in kinds
                lab.press(reset=True)
                break
            sx, sy = lev.stairs
            lab.m.ram[sym["PX"] & 0x7F] = sx             # onto the stairs, and down
            lab.m.ram[sym["PY"] & 0x7F] = sy
            lab.press(fire=True)
    lesser = sum(d[2] for d in mkdata.DUNGEONS[:DEEP])
    r.append((made_ == lesser + 9 * deep_games and not mismatches,
              f"{made_} floors ({lesser} of the six lesser dungeons, {9 * deep_games} of the Deep), each the "
              f"model's tile for tile, rooms, start and {placed} monsters included"
              + (f"; NOT {mismatches[:3]}" if mismatches else "")))
    r.append((fixed == lesser, f"{fixed} of the lesser dungeons' {lesser} floors made from their fixed seeds"))
    r.append((records == made_, f"{records} of {made_} floors' records (rooms, stairs down and up) the model's"))
    r.append((prizes == len(plan) and guards == len(plan),
              f"{prizes} of {len(plan)} last floors with the prize and no stairs down; "
              f"{guards} guardians asleep on their stairs or prize"))
    if frames:
        r.append((max(frames) <= 40, f"a level takes {min(frames)}-{max(frames)} frames to make"))
    table = sym["GenTicks"]
    want = [lab.rom[3 * 0x800 + (table - 0xF000) + g] for g in range(sym["GEN_DONE"] + 1)]
    names = ["plan a room", "clear a row", "draw a room row", "a corridor", "stairs, start, things, monsters",
             "the level's record", "a level entered again", "a level stirring", "Reveal, the level made"]
    for g in range(sym["GEN_DONE"] + 1):
        if g not in longest and g in (sym["GEN_LOAD"], sym["GEN_STIR"]):     # (tests/monsters.py's ending)
            continue
        need = longest.get(g, 0) / 64
        r.append((need + 2 <= want[g], f"unit {g} ({names[g]}): {need:.1f} ticks at most, asks for {want[g]}"))
    lab.finish(r)


def main():
    deep_games = int(sys.argv[1]) if len(sys.argv) > 1 else 4
    r = []
    model_check(r)
    lab_check(r, deep_games)
    report(r)


if __name__ == "__main__":
    main()
