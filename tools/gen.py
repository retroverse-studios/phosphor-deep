#!/usr/bin/env python3
"""The dungeon generator, in Python: the model the cartridge's generator
(src/rooms/gen.inc) follows draw for draw, so a test can check the one
against the other.

    python3 tools/gen.py SEED [DEPTH [DUNGEON]]    print the level the seed makes
    python3 tools/gen.py --check N       N seeds: every level can be walked
                                         from the start to the stairs

The level is 24 by 11 tiles, cut into a 3 by 2 grid of cells. Columns
0-7, 8-15 and 16-23; rows 0-4 and 6-10, with row 5 always free for
corridors. Each cell gets one room, walls included, 4-7 wide and 3-5 tall,
leaving at least one free column at the cell's right edge, so neighbouring
rooms never touch. Corridors join each room to the one on its right, and
1-3 columns (at random) join their top room to the one below, so every
room can be reached. The player starts in a random room, and the stairs
are in a room of the other row of cells (on a dungeon's last floor, its
shard or the Phosphor is there instead, and there are no stairs down). Then gold, a potion, a
sword and armour, each perhaps. Last, each room but the start's
may get a monster, of a kind the depth allows (mkdata.MONSTERS); monster n is
always room n's, so there are six places for them. A floor's monsters are
those of row floor + the dungeon's ROW_ADD (mkdata.DUNGEONS). On the guard
floor (the last, or the Deep's 8th) the stairs' room's monster is the
guardian, asleep on the stairs or the shard, with no random numbers drawn
for it. The stairs up (where the player starts) are put in
after everything else.

The random numbers are a 16-bit xorshift (7, 9, 8), as six 6502
instructions; rand(n) is (byte * n) >> 8, a number from 0 to n-1.
"""
import sys
from collections import deque
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import mkdata  # noqa: E402

W, H = 24, 11
NMON = 6
(T_ROCK, T_FLOOR, T_CORR, T_HWALL, T_VWALL, T_DOOR, T_STAIRS, T_UP, T_GOLD, T_POTION, T_SWORD, T_ARMOUR,
 T_TREASURE) = range(13)
NOROOM = 7 << 4

MONSTERS, MON_CHANCE, MON_FIRST, MON_KINDS = mkdata.MONSTERS, mkdata.MON_CHANCE, mkdata.MON_FIRST, mkdata.MON_KINDS


class Rng:
    def __init__(self, seed):
        self.lo, self.hi = seed & 0xFF, seed >> 8

    def byte(self):
        """The xorshift step, as the 6502 does it. Returns the new high byte."""
        c = self.hi & 1                      # lda hi / lsr
        a = (self.lo >> 1) | (c << 7)        # lda lo / ror
        c = self.lo & 1
        a ^= self.hi                         # eor hi / sta hi
        self.hi = a
        a, c = (a >> 1) | (c << 7), a & 1    # ror
        a ^= self.lo                         # eor lo / sta lo
        self.lo = a
        a ^= self.hi                         # eor hi / sta hi
        self.hi = a
        return a

    def rand(self, n):
        return (self.byte() * n) >> 8


class Level:
    def __init__(self, seed, depth=1, dungeon=mkdata.DEEP):
        dun = mkdata.DUNGEONS[dungeon]
        self.dungeon, self.last = dungeon, dun[2]
        row = min(mkdata.ROW_MAX, depth + dun[3])
        guard, gfloor = dun[4], dun[5] or dun[2]
        r = self.rng = Rng(seed)
        self.tiles = [[T_ROCK | NOROOM] * W for _ in range(H)]
        # the plan: rooms, then which columns join top to bottom, start and stairs
        self.rooms = []
        for c in range(6):
            w = 4 + r.rand(4)
            h = 3 + r.rand(3)
            x0 = 8 * (c % 3) + r.rand(8 - w)
            y0 = 6 * (c // 3) + r.rand(6 - h)
            self.rooms.append((x0, y0, x0 + w - 1, y0 + h - 1))
        self.down = 1 + r.rand(7)            # bit c: column c joins top to bottom
        self.start_room = r.rand(6)
        self.stairs_room = r.rand(3) + (0 if self.start_room >= 3 else 3)
        # the rooms drawn
        for n, (x0, y0, x1, y1) in enumerate(self.rooms):
            for y in range(y0, y1 + 1):
                for x in range(x0, x1 + 1):
                    t = T_HWALL if y in (y0, y1) else T_VWALL if x in (x0, x1) else T_FLOOR
                    self.tiles[y][x] = t | n << 4
        # corridors: across, then down
        for a in (0, 1, 3, 4):
            self.across(a)
        for c in range(3):
            if self.down >> c & 1:
                self.downward(c)
        # stairs, the start, gold, a potion, a sword and armour
        sx, sy = self.stairs = self.spot(self.stairs_room)
        self.put(sx, sy, T_TREASURE if depth == self.last else T_STAIRS, self.stairs_room)
        self.start = self.spot(self.start_room)
        for t, n in ((T_GOLD, 6), (T_GOLD, 6), (T_POTION, 8), (T_SWORD, 12), (T_ARMOUR, 12)):
            room = r.rand(n)
            if room < 6:
                x, y = self.spot(room)
                if room != self.start_room and self.tiles[y][x] & 15 == T_FLOOR:
                    self.put(x, y, t, room)
        # monsters: [x, y, kind, HP, flags], or None
        self.monsters = [None] * NMON
        for n in range(NMON):
            if n == self.start_room:
                continue
            if depth == gfloor and n == self.stairs_room:
                self.monsters[n] = [sx, sy, guard, MONSTERS[guard][2], 0]
                continue
            if r.rand(8) >= MON_CHANCE[row]:
                continue
            kind = MON_FIRST[row] + r.rand(MON_KINDS[row])
            x, y = self.spot(n)
            self.monsters[n] = [x, y, kind, MONSTERS[kind][2], 0]
        self.put(*self.start, T_UP, self.start_room)
        self.depth = depth

    def put(self, x, y, t, room=7):
        self.tiles[y][x] = t | room << 4

    def spot(self, n):
        """A random tile inside room n, walls not included."""
        x0, y0, x1, y1 = self.rooms[n]
        return x0 + 1 + self.rng.rand(x1 - x0 - 1), y0 + 1 + self.rng.rand(y1 - y0 - 1)

    def walk(self, pos, to):
        """Corridor from pos to `to`: along the row first, then the column."""
        x, y = pos
        while True:
            self.put(x, y, T_CORR)
            if x == to[0]:
                break
            x += 1 if x < to[0] else -1
        while y != to[1]:
            y += 1 if y < to[1] else -1
            self.put(x, y, T_CORR)
        return x, y

    def across(self, a):
        r, (ax0, ay0, ax1, ay1), (bx0, by0, bx1, by1) = self.rng, self.rooms[a], self.rooms[a + 1]
        ya = ay0 + 1 + r.rand(ay1 - ay0 - 1)
        yb = by0 + 1 + r.rand(by1 - by0 - 1)
        xm = ax1 + 1 + r.rand(bx0 - ax1 - 1)
        self.put(ax1, ya, T_DOOR, a)
        self.put(bx0, yb, T_DOOR, a + 1)
        p = self.walk((ax1 + 1, ya), (xm, yb))
        self.walk(p, (bx0 - 1, yb))

    def downward(self, c):
        r, (tx0, ty0, tx1, ty1), (ux0, uy0, ux1, uy1) = self.rng, self.rooms[c], self.rooms[c + 3]
        xt = tx0 + 1 + r.rand(tx1 - tx0 - 1)
        xu = ux0 + 1 + r.rand(ux1 - ux0 - 1)
        ym = ty1 + 1 + r.rand(uy0 - ty1 - 1)
        self.put(xt, ty1, T_DOOR, c)
        self.put(xu, uy0, T_DOOR, c + 3)
        p = self.walk((xt, ty1 + 1), (xt, ym))
        self.walk(p, (xu, uy0 - 1))

    def text(self):
        rows = []
        for y in range(H):
            s = "".join(mkdata.TERRAIN[t & 15][0] for t in self.tiles[y])
            for m in self.monsters:
                if m and m[1] == y:
                    s = s[:m[0]] + MONSTERS[m[2]][1] + s[m[0] + 1:]
            if y == self.start[1]:
                s = s[:self.start[0]] + "@" + s[self.start[0] + 1:]
            rows.append(s)
        return rows

    def reach(self):
        """Tiles the player can walk to from the start, by the cartridge's rules:
        eight ways, passable tiles only, never diagonally into or out of a door."""
        ok = {i for i, (m, _) in enumerate(mkdata.TERRAIN) if m in mkdata.PASSABLE}
        seen, todo = {self.start}, deque([self.start])
        while todo:
            x, y = todo.popleft()
            for dy in (-1, 0, 1):
                for dx in (-1, 0, 1):
                    q = (x + dx, y + dy)
                    if q in seen or not (0 <= q[0] < W and 0 <= q[1] < H):
                        continue
                    t = self.tiles[q[1]][q[0]] & 15
                    if t not in ok:
                        continue
                    if dx and dy and T_DOOR in (t, self.tiles[y][x] & 15):
                        continue
                    seen.add(q)
                    todo.append(q)
        return seen

    def problems(self):
        """Everything wrong with the level, as text (none: an empty list)."""
        bad = []
        reach = self.reach()
        for y in range(H):
            for x in range(W):
                t = self.tiles[y][x] & 15
                if t in (T_FLOOR, T_CORR, T_DOOR, T_STAIRS, T_UP, T_GOLD, T_POTION, T_SWORD, T_ARMOUR,
                         T_TREASURE) and (x, y) not in reach:
                    bad.append(f"({x},{y}) can't be reached")
        for n, (x0, y0, x1, y1) in enumerate(self.rooms):
            for y in range(y0, y1 + 1):
                for x in range(x0, x1 + 1):
                    if self.tiles[y][x] >> 4 != n:
                        bad.append(f"room {n} tile ({x},{y}) belongs to {self.tiles[y][x] >> 4}")
            doors = sum(self.tiles[y][x] & 15 == T_DOOR for y in range(y0, y1 + 1) for x in range(x0, x1 + 1))
            if not doors:
                bad.append(f"room {n} has no door")
            for x in range(x0, x1 + 1):
                for y in (y0, y1):
                    if (x in (x0, x1)) and self.tiles[y][x] & 15 == T_DOOR:
                        bad.append(f"room {n} has a door in a corner")
        if self.start_room // 3 == self.stairs_room // 3:
            bad.append("the stairs are in the start's row of cells")
        down = T_TREASURE if self.depth == self.last else T_STAIRS
        stairs = [(x, y) for y in range(H) for x in range(W) if self.tiles[y][x] & 15 == down]
        if len(stairs) != 1:
            bad.append(f"{len(stairs)} stairs down (or treasure)")
        if self.depth == self.last and any(t & 15 == T_STAIRS for row in self.tiles for t in row):
            bad.append("stairs down on the last level")
        if self.tiles[self.start[1]][self.start[0]] & 15 != T_UP:
            bad.append("the start is not the stairs up")
        for n, m in enumerate(self.monsters):
            if m and (self.tiles[m[1]][m[0]] >> 4 & 7 != n or (m[0], m[1]) not in reach):
                bad.append(f"monster {n} is not in its room")
        dun = mkdata.DUNGEONS[self.dungeon]
        guards = [m for m in self.monsters if m and m[2] == dun[4]]
        gfloor = dun[5] or dun[2]
        if self.depth == gfloor and (len(guards) != 1 or tuple(guards[0][:2]) != self.stairs):
            bad.append("the guardian is not on the stairs")
        if self.depth != gfloor and guards:
            bad.append("a guardian off its floor")
        return bad


def check(n):
    worst, failed = 0, 0
    for seed in range(1, n + 1):
        lev = Level(seed)
        p = lev.problems()
        if p:
            failed += 1
            if failed <= 5:
                print(f"seed {seed}: {p[:3]}")
                print("\n".join(lev.text()))
    print(f"{n} seeds, {failed} with problems")
    return failed == 0


if __name__ == "__main__":
    if sys.argv[1] == "--check":
        sys.exit(0 if check(int(sys.argv[2])) else 1)
    lev = Level(int(sys.argv[1], 0), int(sys.argv[2]) if len(sys.argv) > 2 else 1,
                int(sys.argv[3]) if len(sys.argv) > 3 else mkdata.DEEP)
    print("\n".join(lev.text()))
