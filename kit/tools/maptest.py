"""Drive a cartridge's map (src/kit_map.inc) beside its model (map_model.py).

    from maptest import MapTest
    t = MapTest(lab, spec)          # lab: a labtest.Lab at power on
    t.tour()                        # every place, every list, every room
    t.results                       # [(ok, text)]

After every push, once the map has finished drawing, every dot of the
picture and the two lines of text, the cursor, the walker, the screen, the
rooms visited and the picture's switch must be the model's.
"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import make_font                    # noqa: E402
import map_model as mm              # noqa: E402

MJ_IDLE = 3


class MapTest:
    def __init__(self, lab, spec):
        self.lab, self.s = lab, spec
        self.switch = "flicker" in lab.sym
        self.m = mm.Map(spec, self.switch)
        self.results = []
        self.slow = 0

    def z(self, name, i=0):
        return self.lab.z(name, i)

    def idle(self):
        return (self.z("room") == 0 and self.z("MJOB") == MJ_IDLE and self.z("MDIRTY") == 0
                and self.z("MDIRTY", 1) == 0 and self.z("MHALF") == 0)

    def settle(self, limit=600):
        """Frames until the map has drawn everything."""
        n = 0
        while not self.idle():
            if n == limit:
                self.slow += 1
                return
            self.lab.frame()
            n += 1

    def seen(self):
        bits = [self.z("MSEEN", i) for i in range(4)]
        return {r for r in self.s.names if bits[(r - 1) >> 3] & (0x80 >> ((r - 1) & 7))}

    def went(self, room):
        """The model went to `room`: 0 starts the map again; another room is
        checked, then left with SELECT."""
        if room is None:
            return
        if room:
            self.lab.frames(20)
            self.results.append((self.z("room") == room,
                                 f"  into room {room}, {self.s.names[room]}: room {self.z('room')}"))
            self.lab.press(select=True)
        self.m.open()

    def push(self, what):
        """One push on both: U, D, L, R, F(ire), X (RESET) or S (SELECT)."""
        m, lab, s = self.m, self.lab, self.s
        go = None
        if what == "F":
            lab.press(fire=True)
            chosen = None
            if m.screen == 0 and m.region() == s.NEW:
                lab.frames(20)
                chosen = self.z("room")
            go = m.fire(chosen)
            if chosen is not None:
                self.results.append((go == chosen, f"  somewhere new: room {chosen}, {s.names.get(chosen)}"))
        elif what == "X":
            lab.press(reset=True)
            go = m.reset()
        elif what == "S":
            lab.press(select=True)
            go = 0
        else:
            lab.press(what)
            if m.screen:
                if what in "UD":
                    m.updown(1 if what == "D" else -1)
                elif what == "L":
                    go = m.left()
            else:
                m.move(*{"U": (0, -1), "D": (0, 1), "L": (-1, 0), "R": (1, 0)}[what])
        self.went(go)
        self.settle()

    def walk(self, x, y):
        """Hold the stick towards (x, y), then push the last dots."""
        for _ in range(400):
            bx, by = self.z("MAPX"), self.z("MAPY")
            if abs(bx - x) <= 3 and abs(by - y) <= 3:
                break
            stick = ("R" if bx < x - 3 else "L" if bx > x + 3 else "") + ("D" if by < y - 3 else "U" if by > y + 3 else "")
            self.lab.frame(stick)
        self.lab.frames(3)
        self.settle()
        self.m.bx, self.m.by = self.z("MAPX"), self.z("MAPY")
        self.look(f"walked to {self.m.bx}, {self.m.by}")
        while (self.m.bx, self.m.by) != (x, y):
            self.push("R" if self.m.bx < x else "L" if self.m.bx > x else "D" if self.m.by < y else "U")

    def look(self, what):
        m, lab = self.m, self.lab
        bad = []
        pic = lab.picture(80)
        want = m.picture()
        if pic != want:
            bad.append(f"picture: {len(pic - want)} extra dots, {len(want - pic)} missing: "
                       f"{sorted(pic - want)[:4]} {sorted(want - pic)[:4]}")
        for row, t in m.lines().items():
            got = lab.text(row, make_font.G)
            if got != t:
                bad.append(f"row {row}: {got!r}, not {t!r}")
        cx, cy = m.cursor()
        if self.z("cur") != 79 - cy:
            bad.append(f"cursor row {79 - self.z('cur')}, not {cy}")
        state = (self.z("MSCREEN"), self.z("MAPX"), self.z("MAPY"), self.seen())
        if state != (m.screen, m.bx, m.by, m.seen):
            bad.append(f"screen, walker, seen {state[:3]} {sorted(state[3])}, not {m.screen, m.bx, m.by} {sorted(m.seen)}")
        if m.screen and self.z("MSEL") != m.sel:
            bad.append(f"chosen {self.z('MSEL')}, not {m.sel}")
        if self.switch and self.z("flicker") != m.flicker:
            bad.append(f"flicker {self.z('flicker')}, not {m.flicker}")
        lines = m.lines()
        say = lines[64].strip() + " | " + lines[72].strip()
        if m.screen:
            say = lines[0].strip() + " | " + say
        self.results.append((not bad, f"{what}: " + say + ("" if not bad else " -- " + "; ".join(bad[:3]))))

    def enter(self, room):
        """Into `room` the way a teacher would: every room's list, down to it, fire."""
        self.walk(*self.s.middle(self.s.ALL))
        self.push("F")
        while self.s.az[self.m.sel] != room:
            self.push("D")
        self.push("F")

    def tour(self):
        """Every place, every list both ways round, every room, the corners, RESET."""
        s, m = self.s, self.m
        self.settle()
        self.results.append((self.z("room") == 0 and self.lab.n < 90,
                             f"the cartridge opens on the map, drawn in {self.lab.n} frames"))
        self.look("power on: the walker at the start")
        for d in "ULDR":
            self.push(d)
            self.look(f"  {d}")
        for i, (name, rooms) in enumerate(s.regions):
            self.walk(*s.middle(i + 1))
            self.look(f"at region {i + 1}")
            self.push("F")
            self.look("  its list")
            for k in range(len(rooms) + 1):
                self.push("D")
                self.look(f"  down {k + 1}")
            self.push("U")
            self.push("U")
            self.look("  up two, round the top")
            self.push("F")                          # into a room, and back with SELECT
            self.look("  into the room chosen and back: its hut filled, the walker where it was")
            self.push("F")
            self.look("  the list again: the room starred")
            self.push("L")
            self.look("  left: back to the map")
        self.push("F")
        self.push("S")
        self.look("SELECT on a list: back to the map")
        self.walk(*s.middle(s.NEW))
        self.look("at somewhere new")
        for k in range(3):
            self.push("F")
            self.look("  fire: a room not yet seen, and back")
        self.walk(*s.middle(s.PIC))
        self.look("at the picture's switch")
        if self.switch:
            self.push("F")
            self.look("  fire: flicker")
            self.push("F")
            self.look("  fire: scanlines again")
        self.walk(*s.middle(s.ALL))
        self.push("F")
        self.look("every room, A to Z")
        for k in range(s.n):
            self.push("D")
            self.look(f"  down {k + 1}")
        self.push("U")
        self.look("  up from the first: the last")
        self.push("L")
        for room in s.az:
            if room not in m.seen:
                self.enter(room)
        self.look(f"every room seen: {len(m.seen)} of {s.n}")
        self.walk(*s.middle(s.NEW))
        self.push("F")
        self.look("somewhere new with every room seen: any room")
        x0, x1, y0, y1 = s.limits
        self.walk(x0, y0)
        self.push("L")
        self.push("U")
        self.look("the top left corner, pushed further")
        self.walk(x1, y1)
        self.push("R")
        self.push("D")
        self.look("the bottom right corner, pushed further")
        self.push("X")
        self.look("RESET: nothing seen, the walker at the start")
        self.results.append((self.slow == 0, f"every push's drawing done within 600 frames: {self.slow} not"))
        self.results += mm.checks(s)
