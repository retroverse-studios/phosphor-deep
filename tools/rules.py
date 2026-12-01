#!/usr/bin/env python3
"""The game's rules, in Python: what a move, a bump or a wait does, and the
monsters' turn after it. The cartridge (src/rooms/deep.inc for the player,
src/rooms/turn.inc for the turn) follows it draw for draw, so a test can
play both and compare them after every turn.

    python3 tools/rules.py SEED [DEPTH]      play the level at random and print it

A turn: the player moves, attacks (moves into a monster) or waits (fire,
off the stairs; on the stairs up without the treasure too). Bumping a wall
is not a turn. Fire on the stairs down, or on the stairs up with the
treasure, changes level and is not a turn (fire() says which way; the
caller makes or finds the level and carries the player there, carry()).
Then:

1. Every 8th turn the player heals 1 HP, up to the most (every 16th if
   healing is slow: the HEALING option, or the right difficulty switch).
2. The player's attack, if it was one: damage is the player's attack less
   the monster's defence, plus 0-2, at least 1. A monster hit wakes; one at
   0 HP or under is killed, and the player's most HP and HP grow by its
   kind's gain (mkdata.MON_GAIN: only guardians'), to 99 at most. Otherwise what the player stands on is taken:
   gold (10 pieces), a potion (HP to the most), a sword (attack + 1),
   armour (defence + 1), each up to 9, or the dungeon's prize, a shard or
   the Phosphor (its gold, and the way is up; a shard adds 1 to attack and
   defence too).
3. Each monster, 0 to 5. Asleep, it wakes if it can see the player (the
   player can see it): it is next to the player, or in the room the player
   is in. Awake and next to the player, it attacks (not diagonally into or
   out of a doorway), with the same damage rule, plus 1 if the left
   difficulty switch is at A (or the MONSTERS option says HARD). Awake
   and further off, it steps towards the player: diagonally if it can,
   else across, else up or down. It can't
   step onto a wall, another monster, or diagonally through a doorway.
   Last, it is shown (SHOWN) if the player can see it now.

The player dies at 0 HP; the rest of the turn doesn't happen.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import gen  # noqa: E402
import mkdata  # noqa: E402

AWAKE, SHOWN = mkdata.AWAKE, mkdata.SHOWN
WALK = {i for i, (m, _) in enumerate(mkdata.TERRAIN) if m in mkdata.PASSABLE}


def sign(v):
    return (v > 0) - (v < 0)


class Game:
    def __init__(self, lev, hp=12, hpmax=12, turns=0, hard=False, atk=mkdata.P_ATK, dfn=mkdata.P_DEF, gold=0):
        self.lev, self.rng, self.hard = lev, lev.rng, hard
        self.atk, self.dfn, self.gold, self.got = atk, dfn, gold, False
        self.world = 0            # the dungeons conquered, a bit each
        self.slow = False         # healing every 16th turn, not 8th
        self.tiles = [row[:] for row in lev.tiles]
        self.px, self.py = lev.start
        self.hp, self.hpmax, self.turns = hp, hpmax, turns
        self.mons = [m[:] if m else None for m in lev.monsters]
        self.dead = False
        self.name = None          # the last message's monster kind

    def tile(self, x, y):
        return self.tiles[y][x] & 15

    def room(self, x, y):
        return self.tiles[y][x] >> 4 & 7

    def monster_at(self, x, y):
        for n in range(gen.NMON - 1, -1, -1):
            m = self.mons[n]
            if m and (m[0], m[1]) == (x, y):
                return n
        return None

    def visible(self, x, y):
        if abs(x - self.px) <= 1 and abs(y - self.py) <= 1:
            return True
        r = self.room(self.px, self.py)
        return r != 7 and self.room(x, y) == r

    def damage(self, atk, dfn):
        d = atk - dfn + self.rng.rand(3)
        return max(d, 1)

    # ------------------------------------------------------------ the player
    def step(self, dx, dy):
        """A move of the stick: True if it took a turn."""
        if self.dead:
            return False
        x, y = self.px + dx, self.py + dy
        if not (0 <= x < gen.W and 0 <= y < gen.H) or self.tile(x, y) not in WALK:
            return False
        if dx and dy and gen.T_DOOR in (self.tile(x, y), self.tile(self.px, self.py)):
            return False
        n = self.monster_at(x, y)
        if n is not None:
            self.turn(n)
            return True
        self.px, self.py = x, y
        self.turn(None)
        return True

    def wait(self):
        if not self.dead:
            self.turn(None)

    def fire(self):
        """The button: 'down', 'up' or 'out' (from level 1, which wins), or
        None for a wait."""
        t = self.tile(self.px, self.py)
        if t == gen.T_STAIRS:
            return "down"
        if t == gen.T_UP and self.got:
            return "out" if self.lev.depth == 1 else "up"
        self.wait()
        return None

    def carry(self, other, new=True):
        """The player of `other` (another level) is now on this one: on its
        start if it is new, else on the stairs the way they came (down:
        the stairs up; up: the stairs down). A level made before keeps the
        random numbers going from `other`."""
        for k in ("hp", "hpmax", "turns", "hard", "slow", "atk", "dfn", "gold", "got", "world"):
            setattr(self, k, getattr(other, k))
        if not new:
            self.rng = other.rng
            up = other.lev.depth > self.lev.depth
            self.px, self.py = self.lev.stairs if up else self.lev.start
            if self.got:
                self.stir()
        return self

    def stir(self):
        """A level entered again with the prize: every monster on it wakes,
        and each empty place but the player's room may get one of the
        dungeon's risen dead, awake (its chance in 8; in the Deep, one less
        for each shard beyond those that opened it), in its room, unless
        another monster stands where it would go."""
        here = self.room(self.px, self.py)
        dun = mkdata.DUNGEONS[self.lev.dungeon]
        kind, chance = dun[6], dun[7]
        if self.lev.dungeon == mkdata.DEEP:
            chance -= max(0, self.shards() - mkdata.SHARDS_NEEDED)
        for n in range(gen.NMON):
            m = self.mons[n]
            if m:
                m[4] |= AWAKE
                continue
            if n == here or self.rng.rand(8) >= chance:
                continue
            x0, y0, x1, y1 = self.lev.rooms[n]
            x = x0 + 1 + self.rng.rand(x1 - x0 - 1)
            y = y0 + 1 + self.rng.rand(y1 - y0 - 1)
            if self.monster_at(x, y) is None:
                self.mons[n] = [x, y, kind, mkdata.MONSTERS[kind][2], AWAKE]

    # ------------------------------------------------------------ the turn
    def turn(self, attack):
        self.turns = (self.turns + 1) & 255
        if self.turns & (15 if self.slow else 7) == 0 and self.hp < self.hpmax:
            self.hp += 1
        if attack is not None:
            self.player_hits(attack)
        else:
            self.take()
        for n in range(gen.NMON):
            if self.dead:
                break
            self.monster_turn(n)

    def shards(self):
        return bin(self.world & 0x3F).count("1")

    def conquer(self):
        """Out of a lesser dungeon with its shard: it is conquered, and the
        road back to the map heals."""
        self.world |= 1 << self.lev.dungeon
        self.got = False
        self.hp = self.hpmax

    def take(self):
        x, y = self.px, self.py
        t = self.tile(x, y)
        if t < gen.T_GOLD:
            return
        if t == gen.T_TREASURE:
            prize = mkdata.DUNGEONS[self.lev.dungeon][9]
            self.gold += (prize >> 4) * 1000 + (prize & 15) * 100
            self.got = True
            if self.lev.dungeon != mkdata.DEEP:   # a shard's light: stronger, harder to hurt
                self.atk = min(self.atk + mkdata.SHARD_GAIN, mkdata.GEAR_MAX)
                self.dfn = min(self.dfn + mkdata.SHARD_GAIN, mkdata.GEAR_MAX)
        elif t == gen.T_GOLD:
            self.gold += 10
        elif t == gen.T_POTION:
            self.hp = self.hpmax
        elif t == gen.T_SWORD:
            self.atk = min(self.atk + 1, mkdata.GEAR_MAX)
        else:
            self.dfn = min(self.dfn + 1, mkdata.GEAR_MAX)
        self.tiles[y][x] = self.tiles[y][x] & 0xF0 | gen.T_FLOOR

    def player_hits(self, n):
        m = self.mons[n]
        m[3] -= self.damage(self.atk, mkdata.MONSTERS[m[2]][4])
        self.name = m[2]
        if m[3] <= 0:
            self.mons[n] = None
            gain = mkdata.MON_GAIN[m[2]]
            self.hpmax = min(mkdata.HP_MAX, self.hpmax + gain)
            self.hp = min(mkdata.HP_MAX, self.hp + gain)
        else:
            m[4] |= AWAKE

    def monster_turn(self, n):
        m = self.mons[n]
        if not m:
            return
        x, y, kind, _, flags = m
        if not flags & AWAKE:
            if self.visible(x, y):
                flags |= AWAKE
        else:
            dx, dy = self.px - x, self.py - y
            if max(abs(dx), abs(dy)) <= 1:
                if not (dx and dy and gen.T_DOOR in (self.tile(x, y), self.tile(self.px, self.py))):
                    self.monster_hits(kind)
            else:
                sx, sy = sign(dx), sign(dy)
                tries = ([(sx, sy)] if sx and sy else []) + ([(sx, 0)] if sx else []) + ([(0, sy)] if sy else [])
                for a, b in tries:
                    t = self.tile(x + a, y + b)
                    if t not in WALK:
                        continue
                    if a and b and gen.T_DOOR in (t, self.tile(x, y)):
                        continue
                    if self.monster_at(x + a, y + b) is not None:
                        continue
                    x, y = x + a, y + b
                    break
        flags = flags & ~SHOWN | (SHOWN if self.visible(x, y) else 0)
        m[0], m[1], m[4] = x, y, flags

    def monster_hits(self, kind):
        self.hp -= self.damage(mkdata.MONSTERS[kind][3] + self.hard, self.dfn)
        self.name = kind
        if self.hp <= 0:
            self.hp = 0
            self.dead = True

    def text(self):
        rows = []
        for y in range(gen.H):
            s = [mkdata.TERRAIN[t & 15][0] for t in self.tiles[y]]
            for m in self.mons:
                if m and m[1] == y:
                    s[m[0]] = mkdata.MONSTERS[m[2]][1] if m[4] & SHOWN else s[m[0]].lower()
            if y == self.py:
                s[self.px] = "@"
            rows.append("".join(s))
        return rows


if __name__ == "__main__":
    import random
    lev = gen.Level(int(sys.argv[1], 0), int(sys.argv[2]) if len(sys.argv) > 2 else 1)
    g = Game(lev)
    pick = random.Random(1)
    for i in range(200):
        if g.dead:
            break
        g.step(pick.choice((-1, 0, 1)), pick.choice((-1, 0, 1)))
    print("\n".join(g.text()))
    print(f"turn {g.turns}, HP {g.hp}, {'dead' if g.dead else 'alive'}")
