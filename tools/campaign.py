"""Whole adventures, played by a program with the rules of tools/rules.py.

    python3 tools/campaign.py [SEED]     play one and print how it went

The player goes from room to room until it finds the stairs, takes what lies
in a room it is in, fights what it can see, and rests when it is hurt and
alone. How long it rests, and how much of a floor it sees, are its own: see
Style. Every hero writes down what the cartridge does for its report
(tools/report.py, Log). The report page's simulated heroes come from here.
"""
import functools
import random
import sys
from collections import deque
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import gen  # noqa: E402
import mkdata  # noqa: E402
import password  # noqa: E402
import report  # noqa: E402
import rules  # noqa: E402

DEEP = mkdata.DEEP
GUARDS = {d[4] for d in mkdata.DUNGEONS}


class Hero(rules.Game):
    """The rules, with what the report needs written down as it happens."""
    log = None
    side = 0

    def __init__(self, lev, **k):
        super().__init__(lev, **k)
        self.lit, self.seen = set(), set()
        self.look()

    def look(self):
        """As the cartridge's Reveal: the tiles round the hero, and all of the room it is in."""
        for y in range(self.py - 1, self.py + 2):
            for x in range(self.px - 1, self.px + 2):
                if 0 <= x < gen.W and 0 <= y < gen.H:
                    self.seen.add((x, y))
        r = self.room(self.px, self.py)
        if r != 7:
            self.lit.add(r)

    def step(self, dx, dy):
        took = super().step(dx, dy)
        self.look()
        return took

    def turn(self, attack):
        if self.log:
            self.log.turns += 1
        super().turn(attack)

    def player_hits(self, n):
        kind = self.mons[n][2]
        super().player_hits(n)
        if self.mons[n] is None:
            self.log.killed(kind)

    def take(self):
        if self.tile(self.px, self.py) == gen.T_POTION:
            self.log.potions += 1
        super().take()

    def monster_turn(self, n):
        self.now = n
        super().monster_turn(n)

    def monster_hits(self, kind):
        super().monster_hits(kind)
        self.log.low = min(self.log.low, self.hp)
        if self.dead:
            m = self.mons[self.now]
            self.side = report.SIDES.index((m[0] - self.px, m[1] - self.py))

    def carry(self, other, new=True):
        super().carry(other, new)
        self.log = other.log
        self.look()
        return self


class Style:
    """rest: rest below this share of the most HP. home: the same, on the way back up. curious: the chance of
    looking into every room of a floor. door: with two or more awake in sight, fight from a doorway or a corridor
    if there is one to step back to. shun: rooms, as (floor, room), never to go into while there is another way. sure: see dread. patient: stand still
    and let a monster come, for the first blow. watch: called before each thing the hero does, for the study of them."""
    watch = None

    def __init__(self, rnd, rest=.6, curious=.5, hard=False, slow=False, home=None, door=False, shun=(), sure=None, patient=False):
        self.sure, self.patient = sure, patient
        self.door, self.shun = door, set(shun)
        self.rnd, self.rest, self.curious, self.hard, self.slow = rnd, rest, curious, hard, slow
        self.home = rest if home is None else home


@functools.lru_cache(None)
def duel(hp, it, atk, dfn, kind, hard=0):
    """One fight to the end, the hero striking first: (the chance to win it, the hit points left if they do, on average).
    it: the monster's hit points."""
    _, _, _, its, guard = mkdata.MONSTERS[kind]
    won = left = 0
    for r in range(3):
        rest = it - max(1, atk - guard + r)
        if rest <= 0:
            won += 1 / 3; left += hp / 3
            continue
        for q in range(3):
            me = hp - max(1, its + hard - dfn + q)
            if me > 0:
                w, h = duel(me, rest, atk, dfn, kind, hard)
                won += w / 9; left += w * h / 9
    return won, left / won if won else 0


def dread(g, st):
    """The rooms with something asleep in them that would likely kill the hero. The six lesser dungeons never
    change, so a player who has died there knows them. (In the Deep it is a guess, and a program's luck.) With
    st.sure, those it is not that sure to beat when it is well, by the real odds, and in the Deep, where nobody
    can know what sleeps behind a door, none."""
    if st.sure is not None:
        if g.lev.dungeon == DEEP:
            return set()
        return {g.room(m[0], m[1]) for m in g.mons if m and not m[4] & rules.AWAKE and m[2] not in GUARDS and duel(g.hpmax, m[3], g.atk, g.dfn, m[2], int(g.hard))[0] < st.sure}
    out = set()
    for m in g.mons:
        if m and not m[4] & rules.AWAKE and m[2] not in GUARDS:
            _, _, _, atk, dfn = mkdata.MONSTERS[m[2]]
            blows = m[3] / max(1, g.atk - dfn + 1)
            if blows * max(1, atk + g.hard - g.dfn + 1) > g.hpmax * .8:
                out.add(g.room(m[0], m[1]))
    return out


def path(g, goal, avoid=()):
    """The first step of the shortest way to a tile that `goal` likes, or None. avoid: rooms not to go through."""
    start, prev, todo = (g.px, g.py), {(g.px, g.py): None}, deque([(g.px, g.py)])
    while todo:
        at = todo.popleft()
        if at != start and goal(*at):
            while prev[at] != start:
                at = prev[at]
            return at[0] - start[0], at[1] - start[1]
        x, y = at
        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1), (1, 1), (1, -1), (-1, 1), (-1, -1)):
            q = (x + dx, y + dy)
            if q in prev or not (0 <= q[0] < gen.W and 0 <= q[1] < gen.H) or g.tile(*q) not in rules.WALK:
                continue
            if dx and dy and gen.T_DOOR in (g.tile(*q), g.tile(x, y)) or g.room(*q) in avoid:
                continue
            prev[q] = at
            todo.append(q)
    return None


def rest(g):
    """Wait a turn. On stairs that go somewhere fire is not a wait, so step off them first."""
    if g.tile(g.px, g.py) == gen.T_STAIRS or g.tile(g.px, g.py) == gen.T_UP and g.got:
        s = path(g, lambda x, y: g.tile(x, y) == gen.T_FLOOR and g.monster_at(x, y) is None)
        if s:
            g.step(*s)
            return
    g.wait()


def backed(g, near):
    """With several awake in sight: step back to a doorway or a corridor if it is close and the way is clear. True if it did."""
    narrow = lambda x, y: g.tile(x, y) in (gen.T_DOOR, gen.T_CORR)                      # noqa: E731
    if narrow(g.px, g.py):
        return False
    s = path(g, lambda x, y: narrow(x, y) and max(abs(x - g.px), abs(y - g.py)) <= 3)
    if s is None or g.monster_at(g.px + s[0], g.py + s[1]) is not None:
        return False
    g.step(*s)
    return True


def slanted(g, m):
    """Is m on the slant across a doorway, where neither can strike?"""
    return m[0] != g.px and m[1] != g.py and gen.T_DOOR in (g.tile(m[0], m[1]), g.tile(g.px, g.py))


def back(g, m):
    """One step away from m, and a turn to let it come straight on, in sight or not. True if there was somewhere to go."""
    for dx, dy in ((0, -1), (0, 1), (-1, 0), (1, 0)):
        x, y = g.px + dx, g.py + dy
        if max(abs(m[0] - x), abs(m[1] - y)) == 2 and g.monster_at(x, y) is None and g.step(dx, dy):
            if max(abs(m[0] - g.px), abs(m[1] - g.py)) > 1:
                rest(g)
            return True
    return False


def floor(g, st):
    """Play one floor until it is left ('down', 'up', 'out') or the hero is dead (None)."""
    want = st.rnd.random() < st.curious     # look into every room before going down?
    shun = {n for depth, n in st.shun if depth == g.lev.depth}
    bold = False                            # no way round: through the room it dreads
    stood, far = 0, 99                      # turns stood still for a monster that comes no closer, and how far off it was
    for _ in range(4000):
        if g.dead:
            return None
        if st.watch:
            st.watch(g)
        near = [m for m in g.mons if m and m[4] & rules.SHOWN and m[4] & rules.AWAKE]
        if near:
            if st.door and len(near) > 1 and backed(g, near):
                continue
            m = min(near, key=lambda m: max(abs(m[0] - g.px), abs(m[1] - g.py)))
            off = max(abs(m[0] - g.px), abs(m[1] - g.py))
            stood, far = stood + 1 if off >= far else 0, off
            if st.patient and off > 1 and stood < 4:      # one that steps up beside the hero cannot strike in the same turn
                rest(g)
                continue
            if st.patient and off == 1 and slanted(g, m) and back(g, m):
                continue
            s = path(g, lambda x, y: (x, y) == (m[0], m[1]))
            if s:
                g.step(*s)
            else:
                rest(g)
            continue
        stood, far = 0, 99
        guard = next((m for m in g.mons if m and m[2] in GUARDS), None)
        met = guard and g.room(guard[0], guard[1]) in g.lit
        if g.hp < g.hpmax * (st.home if g.got else .95 if met else st.rest) and not any(m and m[4] & rules.AWAKE and g.visible(m[0], m[1]) for m in g.mons):
            rest(g)
            continue
        here = g.room(g.px, g.py)
        things = {(x, y) for y in range(gen.H) for x in range(gen.W) if g.tile(x, y) >= gen.T_GOLD and g.room(x, y) in g.lit
                  and (g.tile(x, y) != gen.T_POTION or g.hp < g.hpmax * .7) and (g.tile(x, y) != gen.T_TREASURE or not guard)}
        if things and (not g.got or here in {g.room(*t) for t in things}):
            goal = lambda x, y: (x, y) in things                                        # noqa: E731
        elif g.got:
            if (g.px, g.py) == g.lev.start:
                return g.fire()
            goal = lambda x, y: (x, y) == g.lev.start                                   # noqa: E731
        elif (want or g.room(*g.lev.stairs) not in g.lit) and set(range(6)) - g.lit - (set() if g.room(*g.lev.stairs) not in g.lit else dread(g, st)) - shun and not (bold and g.room(*g.lev.stairs) in g.lit):
            goal = lambda x, y: g.room(x, y) != 7 and g.room(x, y) not in g.lit | shun  # noqa: E731
        else:
            if (g.px, g.py) == g.lev.stairs and g.tile(g.px, g.py) == gen.T_STAIRS:
                return g.fire()
            goal = lambda x, y: (x, y) == g.lev.stairs                                  # noqa: E731
        s = path(g, goal, () if bold else dread(g, st) | shun)
        if s:
            g.step(*s)
        elif not bold:
            bold = True
        else:
            g.wait()
    raise RuntimeError("the program is lost")


def make(d, depth, st):
    """A floor of dungeon d nobody has been on."""
    seed = st.rnd.randrange(1, 65536) if d == DEEP else mkdata.floor_seed(d, depth)
    lev = gen.Level(seed, depth, d)
    lev.seed = seed
    lev.rng = gen.Rng(st.rnd.randrange(1, 65536))           # the fights are stirred by the frame it is made on
    return lev


def dungeon(d, was, log, st):
    """Go into dungeon d as the hero `was` (None: a new one). Returns (state, hero, its floors)."""
    g = Hero(make(d, 1, st), hard=st.hard)
    g.log, g.slow = log, st.slow
    if was:
        for k in ("hp", "hpmax", "turns", "atk", "dfn", "gold", "world"):
            setattr(g, k, getattr(was, k))
    log.enter(g.hp)
    return onward(g, [g], log, st)


def onward(g, floors, log, st):
    """Play on from where g is, on the last floor it came to of `floors`, until the dungeon is done with it."""
    d = g.lev.dungeon
    while True:
        st.floors = floors
        went = floor(g, st)
        if went is None:
            return report.DEAD, g, floors
        if went == "out":
            break
        depth = g.lev.depth + (1 if went == "down" else -1)
        new = depth > len(floors)
        if new:
            floors.append(Hero(make(d, depth, st)))
        g = floors[depth - 1].carry(g, new)
    if d == DEEP:
        return report.WON, g, floors
    g.conquer()
    log.done.append((d, log.turns, log.low))
    log.password = (g.world, g.hpmax, g.atk, g.dfn, g.gold)
    return report.MAP, g, floors


def play(order, st, hero=None):
    """An adventure: the dungeons of `order` one after another, while the hero lives. hero: a password's.
    Returns [(state, hero, log, floors)], the last what became of it, and those before it the map after each dungeon."""
    log, was, out = report.Log(hero), None, []
    if hero:
        class Was:
            world, hpmax, atk, dfn, gold = hero
            hp, turns = hpmax, 0
        was = Was
    for d in order:
        state, was, floors = dungeon(d, was, log, st)
        out.append((state, was, floors, report.pack(state, was, log, floors, was.side), truth(state, was, log, floors)))
        if state != report.MAP:
            break
    return out


def truth(state, g, log, floors):
    """The same hero in plain words, to hold the page to."""
    return dict(state=state, dungeon=g.lev.dungeon, depth=g.lev.depth, world=g.world & 63, hpmax=g.hpmax, atk=g.atk, dfn=g.dfn, gold=g.gold,
                hard=bool(g.hard), slow=bool(g.slow), began=log.began, got=bool(g.got), guard=log.guard,
                at=[g.px, g.py], killer=g.name if state == report.DEAD else None,
                killerAt=[g.px + report.SIDES[g.side][0], g.py + report.SIDES[g.side][1]] if state == report.DEAD else None,
                lit=[sorted(f.lit) for f in floors], seen=[sorted(f.seen & set(report.corridors(f.lev))) for f in floors], kills=[log.kills[k] for k in report.KINDS],
                potions=log.potions, turns=log.turns, low=log.low, word=password.make(*log.password) if log.password else None,
                done=[list(x) for x in log.done], floors=[f.lev.text() for f in floors],
                left=sorted(mkdata.TERRAIN[t & 15][0] for row in g.tiles for t in row if gen.T_GOLD <= t & 15 <= gen.T_ARMOUR))


if __name__ == "__main__":
    rnd = random.Random(int(sys.argv[1]) if len(sys.argv) > 1 else 1)
    for state, g, floors, code, t in play([0, 1, 2, 3, 4, 5, 6], Style(rnd)):
        print(["on the map", "dead", "won"][state], mkdata.DUNGEONS[t["dungeon"]][0], "floor", t["depth"], "turns", t["turns"], "HP", t["hpmax"], "low", t["low"],
              "gold", t["gold"], t["killer"] is not None and mkdata.NAMES[t["killer"]] or "", len(code), code)
