#!/usr/bin/env python3
"""A headless Atari 2600 for checking a ROM's timing and memory use.

Copied from B3/S23 (retroverse-studios/b3s23, shared/tools/vcs.py), which
ported it from Stella's Evolution, and given the 3E cartridge for the lab
kit. What it models:

- The 6507 with the 151 documented opcodes, cycle exact, page crossings
  and branch penalties included. Any other opcode stops the run.
- The 13-bit address bus and its mirrors: ROM when A12 is set, otherwise
  TIA when A7 is clear, RAM when A7 is set and A9 clear, RIOT when A7 and
  A9 are set. So the stack in page 1 is the same 128 bytes as $80-$FF.
- The RIOT timer, including the count of one per cycle after it expires,
  the joystick port, the console switches and the fire buttons.
- The beam: a clock of CPU cycles, 76 to a scanline. WSYNC halts the CPU
  until the next line starts.

What it does not model: anything the TIA draws, its collision latches
(they read as 0), and the paddles. A register written after the beam has
passed is not noticed by the TIA model, because there is none. That is why
every TIA write is logged with the scanline and cycle it lands on, and the
gates compare those cycles with each kernel's table of windows.

Conventions:
- A write "lands at cycle L" when the instruction that makes it ends L
  cycles after the start of the scanline. L runs 1 to 76. After
  `sta WSYNC`, the next `sta HMOVE` lands at 3.
- A scanline is 76 cycles. Line boundaries are every 76 cycles of the
  clock from power-on.
"""
import random

# ---------------------------------------------------------------------
# The 151 documented opcodes: name, addressing mode, base cycles.
# ---------------------------------------------------------------------
_ALU = ["izx", "zp", "imm", "abs", "izy", "zpx", "aby", "abx"]
_ROWS = [("ORA", _ALU, "01 05 09 0D 11 15 19 1D"), ("AND", _ALU, "21 25 29 2D 31 35 39 3D"),
         ("EOR", _ALU, "41 45 49 4D 51 55 59 5D"), ("ADC", _ALU, "61 65 69 6D 71 75 79 7D"),
         ("STA", ["zp", "zpx", "abs", "aby", "abx", "izx", "izy"], "85 95 8D 99 9D 81 91"),
         ("LDA", _ALU, "A1 A5 A9 AD B1 B5 B9 BD"), ("CMP", _ALU, "C1 C5 C9 CD D1 D5 D9 DD"),
         ("SBC", _ALU, "E1 E5 E9 ED F1 F5 F9 FD"),
         ("ASL", ["acc", "zp", "zpx", "abs", "abx"], "0A 06 16 0E 1E"),
         ("ROL", ["acc", "zp", "zpx", "abs", "abx"], "2A 26 36 2E 3E"),
         ("LSR", ["acc", "zp", "zpx", "abs", "abx"], "4A 46 56 4E 5E"),
         ("ROR", ["acc", "zp", "zpx", "abs", "abx"], "6A 66 76 6E 7E"),
         ("STX", ["zp", "zpy", "abs"], "86 96 8E"),
         ("LDX", ["imm", "zp", "zpy", "abs", "aby"], "A2 A6 B6 AE BE"),
         ("DEC", ["zp", "zpx", "abs", "abx"], "C6 D6 CE DE"),
         ("INC", ["zp", "zpx", "abs", "abx"], "E6 F6 EE FE"),
         ("BIT", ["zp", "abs"], "24 2C"), ("JMP", ["abs", "ind"], "4C 6C"),
         ("STY", ["zp", "zpx", "abs"], "84 94 8C"),
         ("LDY", ["imm", "zp", "zpx", "abs", "abx"], "A0 A4 B4 AC BC"),
         ("CPY", ["imm", "zp", "abs"], "C0 C4 CC"), ("CPX", ["imm", "zp", "abs"], "E0 E4 EC")]
OPS = {}
for _name, _modes, _codes in _ROWS:
    for _mode, _code in zip(_modes, _codes.split()):
        OPS[int(_code, 16)] = (_name, _mode)
for _name, _code in [("BPL", "10"), ("BMI", "30"), ("BVC", "50"), ("BVS", "70"), ("BCC", "90"),
                     ("BCS", "B0"), ("BNE", "D0"), ("BEQ", "F0")]:
    OPS[int(_code, 16)] = (_name, "rel")
for _code, _name in [(0x18, "CLC"), (0x38, "SEC"), (0x58, "CLI"), (0x78, "SEI"), (0xB8, "CLV"),
                     (0xD8, "CLD"), (0xF8, "SED"), (0x48, "PHA"), (0x08, "PHP"), (0x68, "PLA"),
                     (0x28, "PLP"), (0xAA, "TAX"), (0xA8, "TAY"), (0xBA, "TSX"), (0x8A, "TXA"),
                     (0x9A, "TXS"), (0x98, "TYA"), (0xCA, "DEX"), (0x88, "DEY"), (0xE8, "INX"),
                     (0xC8, "INY"), (0xEA, "NOP")]:
    OPS[_code] = (_name, "imp")
OPS.update({0x00: ("BRK", "imp"), 0x20: ("JSR", "jsr"), 0x40: ("RTI", "rti"), 0x60: ("RTS", "rts")})
assert len(OPS) == 151
MNEMONICS = {n for n, _ in OPS.values()}
OPERAND_BYTES = {"imp": 0, "acc": 0, "imm": 1, "zp": 1, "zpx": 1, "zpy": 1, "izx": 1, "izy": 1,
                 "rel": 1, "abs": 2, "abx": 2, "aby": 2, "ind": 2, "jsr": 2, "rts": 0, "rti": 0}
_RMW = {"ASL", "ROL", "LSR", "ROR", "DEC", "INC"}
_STACK_CYCLES = {"PHA": 3, "PHP": 3, "PLA": 4, "PLP": 4, "BRK": 7}   # implied, but not 2
_BASE = {"imm": 2, "zp": 3, "zpx": 4, "zpy": 4, "abs": 4, "abx": 4, "aby": 4,
         "izx": 6, "izy": 5, "ind": 5, "imp": 2, "acc": 2, "rel": 2, "jsr": 6, "rts": 6, "rti": 6}

TIA_WRITE = ["VSYNC", "VBLANK", "WSYNC", "RSYNC", "NUSIZ0", "NUSIZ1", "COLUP0", "COLUP1",
             "COLUPF", "COLUBK", "CTRLPF", "REFP0", "REFP1", "PF0", "PF1", "PF2", "RESP0",
             "RESP1", "RESM0", "RESM1", "RESBL", "AUDC0", "AUDC1", "AUDF0", "AUDF1", "AUDV0",
             "AUDV1", "GRP0", "GRP1", "ENAM0", "ENAM1", "ENABL", "HMP0", "HMP1", "HMM0",
             "HMM1", "HMBL", "VDELP0", "VDELP1", "VDELBL", "RESMP0", "RESMP1", "HMOVE",
             "HMCLR", "CXCLR"]
TIA_REG = {n: i for i, n in enumerate(TIA_WRITE)}
VSYNC, VBLANK, WSYNC = 0x00, 0x01, 0x02

# console switches and stick, SWCHA and SWCHB bits (active low where noted)
STICK = {"R": 0x80, "L": 0x40, "D": 0x20, "U": 0x10}          # SWCHA, player 0, active low
STICK1 = {"R": 0x08, "L": 0x04, "D": 0x02, "U": 0x01}         # SWCHA, player 1, active low
SW_RESET, SW_SELECT, SW_COLOR, SW_LEFT_A, SW_RIGHT_A = 0x01, 0x02, 0x08, 0x40, 0x80


class Stop(Exception):
    """The ROM did something the harness refuses to continue past."""


class Machine:
    """One console. `rom` is the cartridge: 4,096 bytes, or 8,192 for an
    F8 cartridge with a Superchip (F8SC).

    F8SC: two banks of 4K. Any access to $1FF8 maps bank 0, to $1FF9 bank
    1. The Superchip is 128 bytes of RAM in both banks, written at
    $1000-$107F and read back at $1080-$10FF. A read of the write half is
    logged in bad_reads, because on a real cartridge it corrupts the byte.

    16,384 bytes is an M-Network cartridge (E7): eight slices of 2K.
    $1000-$17FF shows slice 0-6, chosen by any access to $1FE0-$1FE6, or
    after $1FE7 it is 1K of RAM, written at $1000-$13FF and read at
    $1400-$17FF. $1800-$19FF is one of four 256-byte pages of RAM, chosen
    by $1FE8-$1FEB, written at $1800-$18FF and read at $1900-$19FF.
    $1A00-$1FFF is always the last 1.5K of the ROM. `bank` is the slice.
    """

    def __init__(self, rom, ram_fill=None, seed=None):
        if len(rom) not in (4096, 8192, 16384) and not (len(rom) > 16384 and len(rom) % 2048 == 0):
            raise Stop(f"ROM is {len(rom)} bytes, not 4096, 8192, 16384 or a 3E size")
        self.rom = bytes(rom)
        self.banked = len(rom) == 8192
        self.e7 = len(rom) == 16384
        # 3E (Hands-on AI Lab): any size over 16K. $F800-$FFFF is the last 2K
        # slice. A write to $3F puts a ROM slice at $F000-$F7FF; a write to
        # $3E puts a 1K RAM bank there instead, read at $F000, written at $F400.
        self.e3 = len(rom) > 16384
        self.e3slices = len(rom) // 2048
        self.e3slice = 0
        self.e3bank = None                # None: ROM in the window
        self.e3ram = [bytearray(1024) for _ in range(32)] if self.e3 else []
        self.bank = 0
        self.sc = bytearray(128)
        self.e7ram = bytearray(1024)
        self.e7pages = [bytearray(256) for _ in range(4)]
        self.e7page = 0
        self.ram = bytearray(128)
        q = random.Random(seed)
        if ram_fill == "random":
            self.ram[:] = bytes(q.randrange(256) for _ in range(128))
            if self.banked:
                self.sc[:] = bytes(q.randrange(256) for _ in range(128))
                self.bank = q.randrange(2)
            if self.e7:
                self.e7ram[:] = bytes(q.randrange(256) for _ in range(1024))
                for pg in self.e7pages:
                    pg[:] = bytes(q.randrange(256) for _ in range(256))
                self.bank = q.randrange(8)
                self.e7page = q.randrange(4)
        self.a = self.x = self.y = 0
        self.sp = 0xFD
        if ram_fill == "random":
            self.a, self.x, self.y, self.sp = (q.randrange(256) for _ in range(4))
        self.n = self.v = self.d = self.i = self.z = self.c = 0
        if self.e3:
            last = (self.e3slices - 1) * 2048
            self.pc = self.rom[last + 0x7FC] | self.rom[last + 0x7FD] << 8
        else:
            base = 0x3000 if self.e7 else self.bank * 4096
            self.pc = self.rom[base + 0xFFC] | self.rom[base + 0xFFD] << 8
        self.clk = 0                      # CPU cycles since power-on, WSYNC halts included
        self.op_pc = self.pc              # address of the instruction being run
        # RIOT timer, computed lazily from the clock
        self.t_write = 0
        self.t_value = 0
        self.t_shift = 10                 # log2 of the interval; 1024 at power-on
        self.t_flag_cleared_at = -1       # clock of the last INTIM read or timer write
        self.t_armed = False              # a timer write has happened
        self.t_first_read = True          # next timer read is the first since the write
        # inputs
        self.swcha = 0xFF
        self.swchb = 0xFF & ~(SW_LEFT_A | SW_RIGHT_A)   # colour, both difficulties at B
        self.inpt4 = 0x80
        self.inpt5 = 0x80
        self.tia = bytearray(64)          # last value written to each TIA register
        # what the gates read
        self.writes = []                  # TIA writes while logging: (line, landing, reg, value, pc)
        self.logging = False
        self.on_tia = None                # callback(line, landing, reg, value, pc), or None
        self.vsync_lines = []             # line index of every VSYNC on
        self.vsync_cycles = []            # (line, landing cycle) of every VSYNC write
        self.vsync_off_lines = []
        self.vblank_on_lines = []
        self.vblank_off_lines = []
        self.bad_writes = []              # (pc, address, value): outside RAM, TIA, RIOT
        self.bad_reads = []               # (pc, address): bankswitch hotspot area
        self.timer_overruns = []          # (pc, line): logic still running when the timer expired
        self.timer_headroom = []          # (pc, cycles left on the timer at the first wait)
        self.sp_low = self.sp
        self.started = False              # set by the caller once the reset routine is over
        self.fast_wait = True             # skip whole `bit TIMINT / bpl` loops exactly

    # ---- the beam ------------------------------------------------------
    def line(self, clk=None):
        return (self.clk if clk is None else clk) // 76

    # ---- the RIOT timer ------------------------------------------------
    def _timer(self, at):
        """(INTIM value, expired?) at clock `at`."""
        if not self.t_armed:
            return 0, False
        el = at - self.t_write
        whole = self.t_value << self.t_shift
        if el <= whole:
            return (self.t_value - (el >> self.t_shift) - (1 if el & ((1 << self.t_shift) - 1) else 0)) & 0xFF \
                if el else self.t_value, False
        return (0xFF - (el - whole - 1)) & 0xFF, True

    def _timer_expires_at(self):
        return self.t_write + (self.t_value << self.t_shift) + 1

    # ---- the bus -------------------------------------------------------
    def read(self, addr):
        a = addr & 0x1FFF
        if a & 0x1000:
            if self.e3:
                return self._e3_read(a & 0xFFF)
            if self.e7:
                return self._e7_read(a & 0xFFF)
            if self.banked:
                off = a & 0xFFF
                value = self.rom[self.bank * 4096 + off]
                if off in (0xFF8, 0xFF9):
                    self.bank = off - 0xFF8
                elif off < 0x80:
                    self.bad_reads.append((self.op_pc, a))
                    value = self.sc[off]
                elif off < 0x100:
                    value = self.sc[off - 0x80]
                return value
            if 0x1FE0 <= a <= 0x1FFB:
                self.bad_reads.append((self.op_pc, a))
            return self.rom[a & 0xFFF]
        if a & 0x80:
            if not a & 0x200:
                return self.ram[a & 0x7F]
            if not a & 0x04:
                return (self.swcha, 0, self.swchb, 0)[a & 3]
            at = self.clk
            value, expired = self._timer(at)
            # The margin that matters is at the wait for the timer, which reads
            # TIMINT. A game may read INTIM earlier to see how much time is left,
            # and that read is not the end of its logic.
            if (a & 1) and self.t_first_read and self.t_armed and self.started:
                self.t_first_read = False
                if expired:
                    self.timer_overruns.append((self.op_pc, self.line()))
                else:
                    self.timer_headroom.append((self.op_pc, self._timer_expires_at() - at))
            if a & 1:                                     # TIMINT
                flag = expired and self.t_flag_cleared_at < self._timer_expires_at()
                return 0x80 if flag else 0
            self.t_flag_cleared_at = at                   # INTIM
            return value
        r = a & 0x0F
        if r == 0x0C:
            return self.inpt4
        if r == 0x0D:
            return self.inpt5
        if r >= 0x08:
            return 0x80
        return 0                                          # collision latches: not modelled

    def write(self, addr, v):
        a = addr & 0x1FFF
        if a & 0x1000:
            off = a & 0xFFF
            if self.e3:
                if self.e3bank is not None and 0x400 <= off < 0x800:
                    self.e3ram[self.e3bank][off - 0x400] = v
                else:
                    self.bad_writes.append((self.op_pc, a, v))
                return
            if self.e7:
                self._e7_write(off, v)
                return
            if self.banked and off in (0xFF8, 0xFF9):
                self.bank = off - 0xFF8
            elif self.banked and off < 0x80:
                self.sc[off] = v
            else:
                self.bad_writes.append((self.op_pc, a, v))
            return
        if a & 0x80:
            if not a & 0x200:
                self.ram[a & 0x7F] = v
                return
            if a & 0x04:
                if a & 0x10:                              # a timer
                    self.t_write = self.clk
                    self.t_value = v
                    self.t_shift = (0, 3, 6, 10)[a & 3]
                    self.t_armed = True
                    self.t_first_read = True
                    self.t_flag_cleared_at = self.clk
                elif self.started:
                    self.bad_writes.append((self.op_pc, a, v))    # edge-detect control
            return                                        # SWCHA/SWACNT/SWCHB/SWBCNT
        if self.e3 and a in (0x3E, 0x3F):                 # 3E's two hotspots
            if a == 0x3F:
                self.e3slice = v % self.e3slices
                self.e3bank = None
            else:
                self.e3bank = v % 32
            return
        r = a & 0x3F
        if r > 0x2C:
            if self.started:
                self.bad_writes.append((self.op_pc, a, v))
            return
        self.tia[r] = v
        line, landing = divmod(self.clk - 1, 76)
        landing += 1
        if r == VSYNC:
            (self.vsync_lines if v & 2 else self.vsync_off_lines).append(line)
            self.vsync_cycles.append((line, landing))
        elif r == VBLANK:
            (self.vblank_on_lines if v & 2 else self.vblank_off_lines).append(line)
        if self.on_tia is not None:
            self.on_tia(line, landing, r, v, self.op_pc)
        if self.logging:
            self.writes.append((line, landing, r, v, self.op_pc))
        if r == WSYNC:
            nxt = (line + 1) * 76
            if nxt > self.clk:
                self.clk = nxt

    # ---- the 3E cartridge -----------------------------------------------
    def _e3_read(self, off):
        if off >= 0x800:
            return self.rom[(self.e3slices - 1) * 2048 + off - 0x800]
        if self.e3bank is None:
            return self.rom[self.e3slice * 2048 + off]
        if off >= 0x400:                                  # the RAM's write half
            self.bad_reads.append((self.op_pc, 0x1000 | off))
            return 0
        return self.e3ram[self.e3bank][off]

    # ---- the M-Network cartridge ----------------------------------------
    def _e7_hot(self, off):
        if 0xFE0 <= off <= 0xFE7:
            self.bank = off - 0xFE0
        elif 0xFE8 <= off <= 0xFEB:
            self.e7page = off - 0xFE8

    def _e7_read(self, off):
        self._e7_hot(off)
        if off < 0x800:
            if self.bank < 7:
                return self.rom[self.bank * 2048 + off]
            if off < 0x400:                               # the 1K RAM's write half
                self.bad_reads.append((self.op_pc, 0x1000 | off))
            return self.e7ram[off & 0x3FF]
        if off < 0x900:                                   # a page's write half
            self.bad_reads.append((self.op_pc, 0x1000 | off))
            return self.e7pages[self.e7page][off & 0xFF]
        if off < 0xA00:
            return self.e7pages[self.e7page][off & 0xFF]
        return self.rom[0x3000 + off]

    def _e7_write(self, off, v):
        self._e7_hot(off)
        if off < 0x400 and self.bank == 7:
            self.e7ram[off] = v
        elif 0x800 <= off < 0x900:
            self.e7pages[self.e7page][off & 0xFF] = v
        elif not 0xFE0 <= off <= 0xFEB:
            self.bad_writes.append((self.op_pc, 0x1000 | off, v))

    def cart_ram(self):
        """All the cartridge's RAM, for comparing two runs."""
        return (bytes(self.sc) + bytes(self.e7ram) + b"".join(bytes(p) for p in self.e7pages)
                + b"".join(bytes(b) for b in self.e3ram))

    def push(self, v):
        self.write(0x100 | self.sp, v & 0xFF)
        self.sp = (self.sp - 1) & 0xFF
        if 0x80 <= self.sp < self.sp_low:      # below $80 the stack is in the TIA:
            self.sp_low = self.sp               # a kernel's php trick, not the stack

    def pull(self):
        self.sp = (self.sp + 1) & 0xFF
        return self.read(0x100 | self.sp)

    def fetch(self):
        b = self.read(self.pc)
        self.pc = (self.pc + 1) & 0xFFFF
        return b

    # ---- one instruction -------------------------------------------------
    def step(self):
        """Run one instruction. Writes land at the end of the instruction,
        so the clock is advanced before them."""
        self.op_pc = pc0 = self.pc
        op = self.fetch()
        entry = OPS.get(op)
        if entry is None:
            raise Stop(f"opcode ${op:02X} at ${pc0:04X} is not one of the 151 documented ones")
        name, mode = entry
        cyc = _BASE[mode]
        if name in _STACK_CYCLES:
            cyc = _STACK_CYCLES[name]
        elif name == "JMP" and mode == "abs":
            cyc = 3
        e = None
        if mode in ("imm",):
            e = self.pc
            self.pc = (self.pc + 1) & 0xFFFF
        elif mode in ("zp", "zpx", "zpy"):
            b = self.fetch()
            e = b if mode == "zp" else (b + (self.x if mode == "zpx" else self.y)) & 0xFF
        elif mode == "izx":
            z = (self.fetch() + self.x) & 0xFF
            e = self.read(z) | self.read((z + 1) & 0xFF) << 8
        elif mode == "izy":
            z = self.fetch()
            base = self.read(z) | self.read((z + 1) & 0xFF) << 8
            e = (base + self.y) & 0xFFFF
            if (e ^ base) & 0xFF00 and name not in ("STA",):
                cyc += 1
            elif name == "STA":
                cyc += 1
        elif mode in ("abs", "abx", "aby", "jsr", "ind"):
            lo = self.fetch()
            base = lo | self.fetch() << 8
            if mode == "abs" or mode == "jsr":
                e = base
            elif mode == "ind":
                e = self.read(base) | self.read((base & 0xFF00) | ((base + 1) & 0xFF)) << 8
            else:
                e = (base + (self.x if mode == "abx" else self.y)) & 0xFFFF
                if name in ("STA",) or name in _RMW:
                    cyc += 1
                elif (e ^ base) & 0xFF00:
                    cyc += 1
        elif mode == "rel":
            off = self.fetch()
            e = off - 256 if off > 127 else off
        if name in _RMW and mode != "acc":
            cyc += 2                      # read, modify, write: memory only

        # the fast path for the frame's timer waits: `bit TIMINT` then
        # `bpl` back to it, inside one page, so 7 cycles a turn. Move the
        # clock on to the turn that first sees the flag, exactly as
        # running every turn would. The first read after the timer was
        # set always runs, so the overrun check still sees it.
        if self.fast_wait and name == "BIT" and mode == "abs" and self.t_armed and not self.t_first_read:
            a = e & 0x1FFF
            if (not a & 0x1000 and a & 0x80 and a & 0x200 and a & 0x04 and a & 1
                    and self.rom[self.pc & 0xFFF] == 0x10 and self.rom[(self.pc + 1) & 0xFFF] == 0xFB
                    and (pc0 & 0xFF00) == ((self.pc + 2) & 0xFF00)):
                exp = self._timer_expires_at()
                if self.t_flag_cleared_at < exp:
                    k = (exp - (self.clk + 4) + 6) // 7
                    if k > 0:
                        self.clk += 7 * k

        self.clk += cyc
        if name in ("LDA", "LDX", "LDY"):
            m = self.read(e)
            self.z = int(m == 0)
            self.n = m >> 7
            if name == "LDA":
                self.a = m
            elif name == "LDX":
                self.x = m
            else:
                self.y = m
        elif name == "STA":
            self.write(e, self.a)
        elif name == "STX":
            self.write(e, self.x)
        elif name == "STY":
            self.write(e, self.y)
        elif name in ("AND", "ORA", "EOR"):
            m = self.read(e)
            r = self.a & m if name == "AND" else self.a | m if name == "ORA" else self.a ^ m
            self.a = r
            self.z = int(r == 0)
            self.n = r >> 7
        elif name in ("ADC", "SBC"):
            m = self.read(e)
            a = self.a
            mm = m if name == "ADC" else m ^ 0xFF
            t = a + mm + self.c
            if not self.d:
                self.v = int(bool(~(a ^ mm) & (a ^ t) & 0x80))
                self.c = int(t > 0xFF)
                self.a = t & 0xFF
                self.z = int(self.a == 0)
                self.n = self.a >> 7
            elif name == "ADC":                       # NMOS decimal mode
                lo = (a & 0x0F) + (m & 0x0F) + self.c
                if lo > 9:
                    lo += 6
                hi = (a >> 4) + (m >> 4) + (lo > 0x0F)
                self.z = int((t & 0xFF) == 0)
                self.n = (hi >> 3) & 1
                self.v = int(bool(~(a ^ m) & (a ^ (hi << 4)) & 0x80))
                if hi > 9:
                    hi += 6
                self.c = int(hi > 0x0F)
                self.a = ((hi << 4) | (lo & 0x0F)) & 0xFF
            else:
                lo = (a & 0x0F) - (m & 0x0F) - (1 - self.c)
                hi = (a >> 4) - (m >> 4)
                if lo & 0x10:
                    lo -= 6
                    hi -= 1
                if hi & 0x10:
                    hi -= 6
                self.v = int(bool((a ^ m) & (a ^ t) & 0x80))
                self.c = int(t > 0xFF)
                self.z = int((t & 0xFF) == 0)
                self.n = (t >> 7) & 1
                self.a = ((hi << 4) | (lo & 0x0F)) & 0xFF
        elif name in ("CMP", "CPX", "CPY"):
            m = self.read(e)
            r = self.a if name == "CMP" else self.x if name == "CPX" else self.y
            self.c = int(r >= m)
            t = (r - m) & 0xFF
            self.z = int(t == 0)
            self.n = t >> 7
        elif name == "BIT":
            m = self.read(e)
            self.z = int((self.a & m) == 0)
            self.n = m >> 7
            self.v = (m >> 6) & 1
        elif name in _RMW:
            m = self.a if mode == "acc" else self.read(e)
            if name == "DEC":
                v = (m - 1) & 0xFF
            elif name == "INC":
                v = (m + 1) & 0xFF
            elif name == "ASL":
                self.c, v = m >> 7, (m << 1) & 0xFF
            elif name == "LSR":
                self.c, v = m & 1, m >> 1
            elif name == "ROL":
                self.c, v = m >> 7, ((m << 1) | self.c) & 0xFF
            else:
                self.c, v = m & 1, (m >> 1) | (self.c << 7)
            if mode == "acc":
                self.a = v
            else:
                self.write(e, v)
            self.z = int(v == 0)
            self.n = v >> 7
        elif mode == "rel":
            taken = {"BPL": not self.n, "BMI": self.n, "BVC": not self.v, "BVS": self.v,
                     "BCC": not self.c, "BCS": self.c, "BNE": not self.z, "BEQ": self.z}[name]
            if taken:
                t = (self.pc + e) & 0xFFFF
                extra = 1 + int((t ^ self.pc) & 0xFF00 != 0)
                self.clk += extra
                self.pc = t
        elif name == "JMP":
            self.pc = e
        elif name == "JSR":
            r = (self.pc - 1) & 0xFFFF
            self.push(r >> 8)
            self.push(r)
            self.pc = e
        elif name == "RTS":
            lo = self.pull()
            self.pc = (((self.pull() << 8) | lo) + 1) & 0xFFFF
        elif name == "RTI":
            self._pull_p()
            lo = self.pull()
            self.pc = self.pull() << 8 | lo
        elif name == "BRK":
            raise Stop(f"BRK at ${pc0:04X}")
        elif name == "PHA":
            self.push(self.a)
        elif name == "PHP":
            self.push(0x30 | self.n << 7 | self.v << 6 | self.d << 3 | self.i << 2 | self.z << 1 | self.c)
        elif name == "PLA":
            self.a = self.pull()
            self.z = int(self.a == 0)
            self.n = self.a >> 7
        elif name == "PLP":
            self._pull_p()
        elif name in ("TAX", "TAY", "TSX", "TXA", "TYA", "DEX", "DEY", "INX", "INY"):
            if name == "TAX":
                self.x = r = self.a
            elif name == "TAY":
                self.y = r = self.a
            elif name == "TSX":
                self.x = r = self.sp
            elif name == "TXA":
                self.a = r = self.x
            elif name == "TYA":
                self.a = r = self.y
            elif name == "DEX":
                self.x = r = (self.x - 1) & 0xFF
            elif name == "DEY":
                self.y = r = (self.y - 1) & 0xFF
            elif name == "INX":
                self.x = r = (self.x + 1) & 0xFF
            else:
                self.y = r = (self.y + 1) & 0xFF
            self.z = int(r == 0)
            self.n = r >> 7
        elif name == "TXS":
            self.sp = self.x
            if self.started and 0x80 <= self.sp < self.sp_low:
                self.sp_low = self.sp
        elif name == "CLC":
            self.c = 0
        elif name == "SEC":
            self.c = 1
        elif name == "CLI":
            self.i = 0
        elif name == "SEI":
            self.i = 1
        elif name == "CLV":
            self.v = 0
        elif name == "CLD":
            self.d = 0
        elif name == "SED":
            self.d = 1
        # NOP: nothing

    def _pull_p(self):
        p = self.pull()
        self.n, self.v, self.d, self.i, self.z, self.c = [(p >> k) & 1 for k in (7, 6, 3, 2, 1, 0)]

    # ---- inputs --------------------------------------------------------
    def set_inputs(self, stick="", fire=False, select=False, reset=False,
                   left_a=False, right_a=False, bw=False, stick1="", fire1=False):
        self.swcha = 0xFF
        for k in stick:
            self.swcha &= ~STICK[k] & 0xFF
        for k in stick1:
            self.swcha &= ~STICK1[k] & 0xFF
        self.inpt4 = 0 if fire else 0x80
        self.inpt5 = 0 if fire1 else 0x80
        b = 0xFF
        if reset:
            b &= ~SW_RESET
        if select:
            b &= ~SW_SELECT
        if bw:
            b &= ~SW_COLOR
        if not left_a:
            b &= ~SW_LEFT_A
        if not right_a:
            b &= ~SW_RIGHT_A
        self.swchb = b & 0xFF


def symbols(path):
    """dasm's symbol file (-s): name -> value."""
    out = {}
    for line in open(path):
        parts = line.split()
        if len(parts) >= 2 and len(parts[1]) == 4:
            try:
                out[parts[0]] = int(parts[1], 16)
            except ValueError:
                pass
    return out


class Run:
    """A powered-on machine, driven a frame at a time. A frame ends where
    the next VSYNC starts."""

    def __init__(self, rom, sym, ram_fill=None, seed=None, max_boot=200000):
        self.m = Machine(rom, ram_fill, seed)
        self.sym = sym
        self.frames = 0
        n = 0
        while not self.m.vsync_lines:
            self.m.step()
            n += 1
            if n > max_boot:
                raise Stop("no VSYNC within the first 200,000 instructions")
        self.m.started = True
        self.m.sp_low = self.m.sp

    def frame(self, max_steps=400000, **inputs):
        """Run from one VSYNC start to the next. -> frame length in lines."""
        m = self.m
        m.set_inputs(**inputs)
        start = len(m.vsync_lines)
        n = 0
        while len(m.vsync_lines) == start:
            m.step()
            n += 1
            if n > max_steps:
                raise Stop(f"frame {self.frames} never ended (pc ${m.pc:04X})")
        self.frames += 1
        return m.vsync_lines[-1] - m.vsync_lines[-2]

    def ram(self, name):
        return self.m.ram[self.sym[name] & 0x7F]
