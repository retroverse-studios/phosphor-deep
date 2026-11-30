"""Run a lab cartridge frame by frame in the cycle-exact 6507 (vcs.py) and
report every frame that is not 262 lines, bad reads and writes, and the
longest each watched routine took.

    python3 run_rom.py ROM SYM [--frames N] [--watch Label@slice,...] [--split Label:var] [press...]

A press is BUTTON@FRAME, e.g. fire@60. Buttons: fire, select, reset, up, down, left, right.
--watch  routines to time, from their first instruction to their return.
         Slices share addresses, so a routine below $F800 is given with its
         slice: IcedUnit@2. One in the fixed slice needs none: DrawStr.
--split  time a watched routine separately for each value of a zero-page
         variable at its entry, or of X: KmUnit:X, IcedUnit:kk.
If the 6507 stops (a bad opcode), the last instructions are printed.
"""
import argparse, collections, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import vcs  # noqa: E402

STICK = (("up", "U"), ("down", "D"), ("left", "L"), ("right", "R"))


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("rom")
    ap.add_argument("sym")
    ap.add_argument("--frames", type=int, default=600)
    ap.add_argument("--watch", default="")
    ap.add_argument("--split", action="append", default=[])
    ap.add_argument("--dump", default="ROOMZP", help="a symbol: print 48 bytes of zero page from it at the end")
    ap.add_argument("presses", nargs="*")
    a = ap.parse_intermixed_args()         # presses may come after the options
    presses = {}
    for p in a.presses:
        b, f = p.split("@")
        presses.setdefault(int(f), []).append(b)
    rom = open(a.rom, "rb").read()
    sym = vcs.symbols(a.sym)
    names = sorted((v, k) for k, v in sym.items() if v >= 0xF000)

    def where(pc):
        best = None
        for v, k in names:
            if v <= pc:
                best = (k, pc - v)
        return f"${pc:04X} ({best[0]}+{best[1]})" if best else f"${pc:04X}"

    run = vcs.Run(rom, sym)
    m = run.m
    watch = {}
    for w in filter(None, a.watch.split(",")):
        name, _, sl = w.partition("@")
        if name in sym:
            watch[(sym[name], int(sl) if sl else None)] = name
    split = dict(s.split(":") for s in a.split)
    longest, open_ = {}, []
    trail = collections.deque(maxlen=40)
    step = m.step

    def profiled_step():
        trail.append((m.pc, m.sp, m.a, m.x, m.y))
        key = (m.pc, None if m.pc >= 0xF800 else (None if m.e3bank is not None else m.e3slice))
        if key in watch:
            name = watch[key]
            if name in split:
                v = m.x if split[name] == "X" else m.ram[sym[split[name]] & 0x7F]
                name = f"{name} {split[watch[key]]}={v}"
            open_.append((name, m.clk, m.sp))
        step()
        while open_ and m.sp > open_[-1][2]:
            name, start, _ = open_.pop()
            longest[name] = max(longest.get(name, 0), m.clk - start)

    m.step = profiled_step
    held, odd = {}, 0
    for f in range(a.frames):
        for b in presses.get(f, []):
            held[b] = f + 8
        on = [b for b, until in held.items() if until > f]
        stick = "".join(k for x, k in STICK if x in on)
        try:
            lines = run.frame(stick=stick, fire="fire" in on, select="select" in on, reset="reset" in on)
        except vcs.Stop as e:
            print(f"STOPPED in frame {f}: {e}. The last instructions:")
            for pc, sp, ra, rx, ry in trail:
                print(f"  {where(pc):<28} sp {sp:02X}  a {ra:02X} x {rx:02X} y {ry:02X}")
            return
        if lines != 262:
            odd += 1
            if odd <= 15:
                print(f"frame {f}: {lines} lines")
    print(f"{a.frames} frames, {odd} not 262 lines. Bad reads: {len(m.bad_reads)}, bad writes: {len(m.bad_writes)}")
    for pc, addr in m.bad_reads[:5]:
        print(f"  bad read of ${addr:04X} at {where(pc)}")
    for pc, addr, v in m.bad_writes[:5]:
        print(f"  bad write of ${v:02X} to ${addr:04X} at {where(pc)}")
    if longest:
        print("longest, in cycles (a timer tick is 64):")
        for name, c in sorted(longest.items(), key=lambda x: -x[1]):
            print(f"  {name:<22} {c:>6}  {c / 64:5.1f} ticks")
    if a.dump in sym:
        z = sym[a.dump] & 0x7F
        print(f"zero page from {a.dump}:", " ".join(f"{b:02X}" for b in m.ram[z:z + 48]), " lowest sp:", hex(m.sp_low))


if __name__ == "__main__":
    main()
