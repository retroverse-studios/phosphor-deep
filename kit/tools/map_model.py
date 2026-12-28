"""The map: the reference model of room 0 when a cartridge opens on a map.

A cartridge describes its map as a Spec: its picture, its regions and their
rooms, and its three places (every room A to Z, somewhere new, the
picture's switch). This module is the model the cartridge's test drives
beside the 6507 (tools/maptest.py), and it writes the tables the 6507 reads
from the same Spec, so the two cannot drift apart:

    import map_model as mm
    SPEC = mm.Spec(...)
    mm.write(SPEC, "build/gen/map_tables.inc", "build/gen/map_pic.inc")

What the 6507 does (src/kit_map.inc), exactly:

- The walker is at (X, Y): its dots are (X + dx, Y + dy) for each (dx, dy)
  of the Spec's walker, each lit only if it was not lit already, and its
  head is the cursor at column X, row Y - 1. X and Y stay in the Spec's
  limits.
- Where it is: the first of the boxes that holds (X, Y): the regions', then
  every room's, somewhere new's and the picture's. Or nowhere.
- A list shows seven rooms a page. Line 0 is its title, lines 1 to 7 its
  rooms, then the status and knob lines. A room's line is two spaces, a
  star if it has been visited, a space and its name.
- Somewhere new: from frame & 31, less the number of rooms until it is a
  room, the first room not yet seen, counting on and round.
- Kept from room to room, in the cartridge's RAM: the walker, the rooms
  visited, and which screen to open next. SELECT, in a room or on a list,
  comes back to the map. RESET on the map forgets the rooms visited.
"""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import make_font                                    # noqa: E402

W, H = 96, 64                                       # the map's picture; the two text lines are under it
WIDTH = 24
PER_PAGE = 7
NOWHERE = 0


class Spec:
    """A cartridge's map.

    title     the status line when the walker is nowhere in particular
    names     {room number: name}, the rooms 1 to N, 20 characters at most
    regions   [(name, [room, ...])]: each region's name, its list's title
              and its status line, and its rooms in the list's order
    art       the picture: a set of lit (x, y), 96 by 64, with a ring round
              every hut (ring() draws one) and its middle dark
    huts      {room: (x, y)}: the middle of its hut, lit once it is visited
    boxes     one (x0, y0, x1, y1) for each region, then every room's,
              somewhere new's and the picture's
    start     where the walker starts
    walker    its dots, (dx, dy) from where it is; 8 at most
    limits    (xmin, xmax, ymin, ymax): where it may go
    places    the status line and the knob line of every room's place,
              somewhere new, and the picture: ((s, k), (s, k), (s, (k_scan, k_flick)))
    region_knob  the knob line on a region, before "SEEN 2 OF 5": 12 characters at most
    az_title  every room's list's title
    list_knob a list's knob line
    """

    def __init__(self, title, names, regions, art, huts, boxes, start, walker, limits, places,
                 region_knob="FIRE: GO IN", az_title="EVERY ROOM, A TO Z", list_knob="FIRE: GO IN. LEFT: MAP"):
        self.title, self.names, self.regions = title, dict(names), list(regions)
        self.art, self.huts, self.boxes = set(art), dict(huts), list(boxes)
        self.start, self.walker, self.limits = tuple(start), list(walker), tuple(limits)
        self.places, self.region_knob = places, region_knob
        self.az_title, self.list_knob = az_title, list_knob
        self.n = len(self.names)
        self.nreg = len(self.regions)
        self.ALL, self.NEW, self.PIC = self.nreg + 1, self.nreg + 2, self.nreg + 3
        self.az = sorted(self.names, key=lambda r: self.names[r])

    def where(self, x, y):
        for i, (x0, y0, x1, y1) in enumerate(self.boxes):
            if x0 <= x <= x1 and y0 <= y <= y1:
                return i + 1
        return NOWHERE

    def list_rooms(self, lst):
        return self.regions[lst - 1][1] if lst <= self.nreg else self.az

    def middle(self, place):
        """A point inside place's box, for a test to walk to."""
        x0, y0, x1, y1 = self.boxes[place - 1]
        return (x0 + x1) // 2, (y0 + y1) // 2


# --- drawing helpers for a cartridge's picture
def text(pic, s, x, y):
    """Light the characters of s, the kit's font, with their top left at (x, y)."""
    for i, ch in enumerate(s):
        for r, line in enumerate(make_font.G[ch]):
            for c, d in enumerate(line):
                if d == "#":
                    pic.add((x + 4 * i + c, y + r))


def clear(pic, x0, y0, x1, y1):
    for x in range(x0, x1 + 1):
        for y in range(y0, y1 + 1):
            pic.discard((x, y))


def ring(x, y):
    """A hut: the eight dots round (x, y)."""
    return {(x + dx, y + dy) for dx in (-1, 0, 1) for dy in (-1, 0, 1)} - {(x, y)}


def line_dots(s, row):
    pic = set()
    text(pic, s.ljust(WIDTH), 0, row)
    return pic


class Map:
    """Room 0 as the player sees it, screen by screen."""

    def __init__(self, spec, switch=True):
        self.s = spec
        self.switch = switch                        # the cartridge has KIT_DISPLAY_SWITCH
        self.bx, self.by = spec.start
        self.seen = set()
        self.next_screen = 0                        # kept: 0 the map, 1 to ALL a list
        self.flicker = 0
        self.open()

    def open(self):
        """Room 0 starting: the screen it was asked for, then the map next time."""
        self.screen, self.next_screen = self.next_screen, 0
        self.sel = 0

    # --- what is on the screen
    def region(self):
        return self.s.where(self.bx, self.by)

    def counts(self, lst):
        rooms = self.s.list_rooms(lst)
        return sum(r in self.seen for r in rooms), len(rooms)

    def status(self):
        s, reg = self.s, self.region()
        if reg == NOWHERE:
            return s.title
        if reg <= s.nreg:
            return s.regions[reg - 1][0]
        return s.places[reg - s.ALL][0]

    def knob(self):
        s, reg = self.s, self.region()
        if reg == NOWHERE:
            return f"SEEN {len(self.seen):2d} OF {s.n} ROOMS"
        if reg <= s.nreg:
            k, n = self.counts(reg)
            return s.region_knob.ljust(13) + f"SEEN {k} OF {n}"
        if reg == s.PIC:
            return s.places[2][1][self.flicker]
        return s.places[reg - s.ALL][1]

    def lines(self):
        """The text lines: {row: 24 characters}."""
        s = self.s
        if self.screen == 0:
            return {64: self.status().ljust(WIDTH), 72: self.knob().ljust(WIDTH)}
        rooms = s.list_rooms(self.screen)
        page = self.sel // PER_PAGE
        out = {0: (s.regions[self.screen - 1][0] if self.screen <= s.nreg else s.az_title).ljust(WIDTH)}
        for k in range(PER_PAGE):
            i = page * PER_PAGE + k
            t = ""
            if i < len(rooms):
                r = rooms[i]
                t = "  " + ("*" if r in self.seen else " ") + " " + s.names[r]
            out[8 + 8 * k] = t.ljust(WIDTH)
        if self.screen <= s.nreg:
            k, n = self.counts(self.screen)
            out[64] = f"SEEN {k} OF {n}".ljust(WIDTH)
        else:
            pages = (len(rooms) + PER_PAGE - 1) // PER_PAGE
            out[64] = f"PAGE {page + 1} OF {pages}".ljust(WIDTH)
        out[72] = s.list_knob.ljust(WIDTH)
        return out

    def picture(self):
        """Every lit dot, rows 0 to 79."""
        pic = set()
        if self.screen == 0:
            pic = set(self.s.art) | {self.s.huts[r] for r in self.seen}
            pic |= {(self.bx + dx, self.by + dy) for dx, dy in self.s.walker}
        for row, t in self.lines().items():
            pic |= line_dots(t, row)
        return pic

    def cursor(self):
        """The cursor: (column, row)."""
        if self.screen == 0:
            return self.bx, self.by - 1
        return 1, 8 + 8 * (self.sel % PER_PAGE) + 2

    # --- what the player does. Each returns the room to go to, or None.
    def move(self, dx, dy):
        x0, x1, y0, y1 = self.s.limits
        self.bx = max(x0, min(x1, self.bx + dx))
        self.by = max(y0, min(y1, self.by + dy))

    def fire(self, chosen=None):
        """Fire. Somewhere new is given `chosen`, the room the cartridge chose:
        it must be one not seen, unless every room has been."""
        s = self.s
        if self.screen:
            r = s.list_rooms(self.screen)[self.sel]
            self.seen.add(r)
            return r
        reg = self.region()
        if 1 <= reg <= s.ALL:
            self.next_screen = reg
            return 0
        if reg == s.NEW:
            assert chosen in s.names and (chosen not in self.seen or len(self.seen) == s.n), chosen
            self.seen.add(chosen)
            return chosen
        if reg == s.PIC and self.switch:
            self.flicker ^= 1
        return None

    def updown(self, d):
        if self.screen:
            n = len(self.s.list_rooms(self.screen))
            self.sel = (self.sel + d) % n

    def left(self):
        if self.screen:
            return 0                                # back to the map
        self.move(-1, 0)
        return None

    def reset(self):
        if self.screen == 0:
            self.seen = set()
            self.bx, self.by = self.s.start
            return 0
        return None


def new_choice(spec, frame, seen):
    """The 6507's choice for somewhere new."""
    n = spec.n
    r = frame & 31
    while r >= n:
        r -= n
    for k in range(n):
        room = (r + k) % n + 1
        if room not in seen:
            return room
    return r + 1


def checks(spec):
    """What must hold of any map. [(ok, text)]"""
    s, out = spec, []
    x0, x1, y0, y1 = s.limits
    out.append((sorted(s.names) == list(range(1, s.n + 1)) and s.n <= 32, f"the rooms are 1 to {s.n}, 32 at most"))
    out.append((all(len(n) <= 20 for n in s.names.values()), "every room's name fits 20 characters"))
    lists = [r for _, rooms in s.regions for r in rooms]
    sizes = [len(rooms) for _, rooms in s.regions]
    out.append((sorted(lists) == sorted(s.names) and max(sizes) <= PER_PAGE,
                f"every room is in one region, and each region's list fits a page: {sizes}"))
    strings = [s.title, s.az_title, s.list_knob] + [n for n, _ in s.regions] + [p[0] for p in s.places] \
        + [s.places[0][1], s.places[1][1]] + list(s.places[2][1])
    out.append((all(len(t) <= WIDTH for t in strings) and len(s.region_knob) <= 12 and len(s.boxes) == s.nreg + 3,
                "every line fits 24 characters, and there is a box for each region and place"))
    out.append((all(s.where(*s.huts[r]) == i + 1 for i, (_, rooms) in enumerate(s.regions) for r in rooms),
                "every hut is inside its region's box"))
    out.append((all(h not in s.art for h in s.huts.values()), "every hut's middle is dark until its room is visited"))
    over = [(i, j) for i in range(len(s.boxes)) for j in range(i + 1, len(s.boxes))
            if not (s.boxes[i][2] < s.boxes[j][0] or s.boxes[j][2] < s.boxes[i][0]
                    or s.boxes[i][3] < s.boxes[j][1] or s.boxes[j][3] < s.boxes[i][1])]
    out.append((not over, f"no box overlaps another: {over}"))
    reach = all(0 <= x + dx < W and 0 <= y + dy < H for x in (x0, x1) for y in (y0, y1) for dx, dy in s.walker)
    out.append((reach and y0 >= 1 and len(s.walker) <= 8 and x0 <= s.start[0] <= x1 and y0 <= s.start[1] <= y1,
                "the walker, its head and its start stay on the picture"))
    out.append((all(0 <= x < W and 0 <= y < H for x, y in s.art), "the picture is 96 by 64"))
    return out


# --- the tables for the 6507
def strings(spec):
    """The 6507's strings, in order, and the numbers it knows them by."""
    s = spec
    st = [s.title] + [n for n, _ in s.regions] + [p[0] for p in s.places]
    num = {}

    def add(name, t):
        num[name] = len(st)
        st.append(t)
    add("K_OPEN", f"SEEN  0 OF {s.n} ROOMS")
    add("K_REG", s.region_knob.ljust(13) + "SEEN 0 OF 0")
    add("K_ALL", s.places[0][1])
    add("K_NEW", s.places[1][1])
    add("K_PIC", s.places[2][1][0])
    add("K_PIC1", s.places[2][1][1])
    add("S_AZ", s.az_title)
    add("S_BLANK", "")
    add("S_SEEN", "SEEN 0 OF 0")
    add("S_PAGE", "PAGE 0 OF 0")
    add("S_LISTKNOB", s.list_knob)
    return [t.ljust(WIDTH) for t in st], num


def write(spec, tables, pic, source="a cartridge's map"):
    s = spec
    for ok, t in checks(s):
        if not ok:
            sys.exit("the map: " + t)
    st, num = strings(s)
    x0, x1, y0, y1 = s.limits
    lists = [r for _, rooms in s.regions for r in rooms] + s.az
    starts, lens, at = [0], [0], 0
    for rooms in [r for _, r in s.regions] + [s.az]:
        starts.append(at)
        lens.append(len(rooms))
        at += len(rooms)
    pages = [0] * (s.nreg + 1) + [(s.n + PER_PAGE - 1) // PER_PAGE]
    knobs = [num["K_OPEN"]] + [num["K_REG"]] * s.nreg + [num["K_ALL"], num["K_NEW"], num["K_PIC"]]

    def b(xs):
        return ", ".join(str(x & 255) for x in xs)
    o = [f"; Written by kit/tools/map_model.py from {source}: the map's tables (kit_map.inc).",
         f"NROOMS_MAP = {s.n}", f"MAP_NREG = {s.nreg}", f"MP_ALL = {s.ALL}", f"MP_NEW = {s.NEW}",
         f"MP_PIC = {s.PIC}", f"NBOXES = {len(s.boxes)}", f"PER_PAGE = {PER_PAGE}",
         f"MAP_X0 = {s.start[0]}", f"MAP_Y0 = {s.start[1]}", f"MAP_XMIN = {x0}", f"MAP_XMAX = {x1}",
         f"MAP_YMIN = {y0}", f"MAP_YMAX = {y1}", f"MAP_HULLN = {len(s.walker)}"]
    o += [f"{k} = {v}" for k, v in num.items() if k.startswith("S_")]
    o += [f"RegX0   .byte {b(bx[0] for bx in s.boxes)}", f"RegY0   .byte {b(bx[1] for bx in s.boxes)}",
          f"RegX1   .byte {b(bx[2] for bx in s.boxes)}", f"RegY1   .byte {b(bx[3] for bx in s.boxes)}",
          f"HutX    .byte 0, {b(s.huts[r][0] for r in range(1, s.n + 1))}",
          f"HutY    .byte 0, {b(s.huts[r][1] for r in range(1, s.n + 1))}",
          f"HullDX  .byte {b(d[0] for d in s.walker)}", f"HullDY  .byte {b(d[1] for d in s.walker)}",
          f"ListStart .byte {b(starts)}", f"ListLen .byte {b(lens)}", f"ListPages .byte {b(pages)}",
          f"ListRooms .byte {b(lists)}", f"KnobS   .byte {b(knobs)}",
          "MStrLo  .byte " + ", ".join(f"<MS{i}" for i in range(len(st))),
          "MStrHi  .byte " + ", ".join(f">MS{i}" for i in range(len(st))),
          "MNameLo .byte " + ", ".join(f"<MN{r}" for r in range(1, s.n + 1)),
          "MNameHi .byte " + ", ".join(f">MN{r}" for r in range(1, s.n + 1))]
    o += [f'MS{i:<5} .byte "{t}"' for i, t in enumerate(st)]
    with open(tables, "w") as f:
        f.write("\n".join(o) + "\n")
    rows = []
    for y in range(H):
        bytes_ = []
        for c in range(12):
            v = 0
            for bit in range(8):
                if (c * 8 + bit, y) in s.art:
                    v |= 0x80 >> bit
            bytes_.append(v)
        rows.append("        .byte " + ", ".join(f"${v:02X}" for v in bytes_))
    with open(pic, "w") as f:
        f.write(f"; Written by kit/tools/map_model.py from {source}: the map's picture, 64 rows of 12 bytes,\n")
        f.write("; and the rooms' names, 20 characters each.\n")
        f.write("MapPic\n" + "\n".join(rows) + "\n")
        f.write("; The rooms' names, read through FarRd (kit_map.inc, MBuild).\n")
        f.write("\n".join(f'MN{r:<5} .byte "{s.names[r].ljust(20)}"' for r in range(1, s.n + 1)) + "\n")


def preview(path, pic, rows=80):
    """The picture as a PNG, a dot a little taller than wide, as on a television."""
    from PIL import Image
    S, T = 6, 8
    img = Image.new("RGB", (W * S, rows * T), (0, 0, 0))
    px = img.load()
    for (x, y) in pic:
        if 0 <= y < rows and 0 <= x < W:
            for i in range(S - 1):
                for j in range(T - 1):
                    px[x * S + i, y * T + j] = (90, 200, 90)
    img.save(path)
