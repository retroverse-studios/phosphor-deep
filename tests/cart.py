"""What the tests share: reaching a dungeon through the world map, the level's
RAM bank and seed, and the model brought level with the cartridge."""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "kit" / "tools"))
sys.path.insert(0, str(ROOT / "tools"))
import gen                             # noqa: E402
import mkdata                          # noqa: E402
import rules                           # noqa: E402

ROM, SYM = ROOT / "build/phosphor-deep.bin", ROOT / "build/phosphor-deep.sym"
DEEP = mkdata.DEEP
FOUR = 0x0F                            # four dungeons conquered: the Deep open


def level_ram(lab):
    """The cartridge RAM bank the level is in: bank DEPTH."""
    return lab.m.e3ram[lab.z("DEPTH")]


def level_seed(lab):
    """The seed the level was made from, from its record."""
    rec = 32 * mkdata.REC_ROW + mkdata.REC_SEED
    ram = level_ram(lab)
    return ram[rec] | ram[rec + 1] << 8


def poke(lab, name, value, i=0):
    lab.m.ram[((lab.sym[name] & 0x7F) + i) & 0x7F] = value


def enter(lab, site=0, world=0):
    """From the title or the world map into dungeon `site`, with `world` (the
    dungeons conquered, a bit each) as a test's shortcut: on the map, the
    choice and the conquests set, then fire."""
    if lab.z("room") != 1 or lab.z("RST") != 4:
        lab.press(fire=True)                         # the title's first entry
        lab.frames(10)
    poke(lab, "WORLD", world)
    poke(lab, "RoomX0", site)                        # SITE
    poke(lab, "RoomX0", bin(world & 0x3F).count("1"), 2)   # MSHARDS
    lab.press(fire=True)


def made(lab, most=120):
    """Frames until the level is made (RST 1). The frames it took, or None."""
    for n in range(most):
        if lab.z("RST") == 1:
            return n
        lab.frame()
    return None


def sync(lab, g):
    """The model's random numbers the cartridge's: they are stirred once a
    level is made, so the fights are not the same every visit."""
    g.rng.lo, g.rng.hi = lab.z("RNG"), lab.z("RNG", 1)
    return g


def new_level(lab, g=None):
    """The level made, and its model; the player as g left it (None: a new
    hero, the cartridge's conquests)."""
    made(lab)
    lev = gen.Level(level_seed(lab), lab.z("DEPTH"), lab.z("DUNGEON"))
    if g is None:
        g = rules.Game(lev)
        g.world = lab.z("WORLD") & 0x3F
    else:
        g = rules.Game(lev).carry(g)
    return lev, sync(lab, g)
