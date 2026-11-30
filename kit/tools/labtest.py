"""Drive a lab cartridge in the cycle-exact 6507 (vcs.py), for tests.

    from labtest import Lab
    lab = Lab("build/my-lab.bin", "build/my-lab.sym")
    lab.press("D"); lab.press(fire=True)        # the joystick, as a player would
    lab.frame()                                 # one TV frame
    lab.z("room")                               # a zero-page variable, by its name
    lab.picture()                               # the dots lit on screen

A test drives a room with the joystick, brings a Python model of the room
to the same point, and compares the room's variables and its picture with
the model's. finish() adds the three checks every room owes: every frame
262 lines, no read or write out of bounds, the stack clear of the variables.
"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import vcs  # noqa: E402


class Lab:
    def __init__(self, rom, sym):
        self.rom = open(rom, "rb").read()
        self.sym = vcs.symbols(sym)
        self.run = vcs.Run(self.rom, self.sym)
        self.m = self.run.m
        self.bad_frames = []
        self.n = 0

    def z(self, name, i=0):
        """Zero-page variable `name`, or the byte i after it."""
        return self.m.ram[((self.sym[name] & 0x7F) + i) & 0x7F]

    def frame(self, stick="", fire=False, reset=False, select=False):
        """One frame. stick: any of U, D, L, R."""
        lines = self.run.frame(stick=stick, fire=fire, reset=reset, select=select)
        if lines != 262:
            self.bad_frames.append((self.n, lines))
        self.n += 1

    def press(self, stick="", fire=False, reset=False, select=False):
        """Hold for 3 frames, let go for 3: one push."""
        for _ in range(3):
            self.frame(stick, fire, reset, select)
        for _ in range(3):
            self.frame()

    def frames(self, n):
        for _ in range(n):
            self.frame()

    def picture(self, rows=80, bank=0):
        """The dots lit in the 96 by 80 picture: a set of (column, row)."""
        ram = self.m.e3ram[bank]
        lit = set()
        for n in range(12):
            base = (n // 3) * 256 + (n % 3) * 81
            for row in range(rows):
                b = ram[base + 79 - row]
                for bit in range(8):
                    if b & (0x80 >> bit):
                        lit.add((n * 8 + bit, row))
        return lit

    def text(self, row, font):
        """The 24 characters on the text line whose top is picture row `row`.
        font: {character: [5 strings of 3, '#' lit]} as tools/make_font.py's G."""
        ram = self.m.e3ram[0]
        key = {tuple(sum(1 << (2 - i) for i, ch in enumerate(r) if ch == "#") for r in rows): c
               for c, rows in font.items()}
        out = ""
        for col in range(24):
            n, half = col // 2, col % 2
            base = (n // 3) * 256 + (n % 3) * 81
            glyph = []
            for r in range(5):
                b = ram[base + 79 - (row + r)]
                nyb = (b & 0x0F) if half else (b >> 4)
                glyph.append(nyb >> 1)
            out += key.get(tuple(glyph), "?")
        return out

    def finish(self, results):
        """Add the checks every cartridge owes to a list of (ok, text)."""
        m = self.m
        results.append((not self.bad_frames, f"{self.n} frames, all 262 lines"
                        + (f"; NOT: {self.bad_frames[:5]}" if self.bad_frames else "")))
        results.append((not m.bad_reads and not m.bad_writes,
                        f"reads and writes in bounds ({len(m.bad_reads)} bad reads, {len(m.bad_writes)} bad writes)"))
        end = self.sym.get("ZPEND", 0xF4)
        results.append((m.sp_low + 1 >= end,
                        f"the stack's lowest byte ${m.sp_low + 1:02X}, the deepest variables end below ${end:02X}"))


def report(results):
    """Print a list of (ok, text) and exit 0 if all are ok."""
    ok = True
    for good, text in results:
        print(("  ok    " if good else "  FAIL  ") + text)
        ok &= good
    print("ALL PASS" if ok else "SOMETHING FAILED")
    sys.exit(0 if ok else 1)
