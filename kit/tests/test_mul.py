"""Test the kit's multiply routines (src/mul.inc) and count their cycles.

    python3 tests/test_mul.py

Calls each routine in the cycle-exact 6507 for every b and a few hundred w,
every edge case among them, and compares each 24-bit product with Python's.
"""
import os, random, sys
HERE = os.path.dirname(os.path.abspath(__file__))
KIT = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(KIT, "tools"))
import vcs                              # noqa: E402
from harness import build, call         # noqa: E402


def main():
    rom, sym = build(os.path.join(HERE, "harness_mul.asm"), include=[os.path.join(KIT, "src")],
                     make={"squares.inc": "make_squares.py"})
    m = vcs.Machine(rom)
    for _ in range(100):                # through Reset and Init
        m.step()
    z = lambda name: sym[name] & 0x7F

    q = random.Random(2600)
    edge = [0, 1, -1, 2, -2, 127, 128, -128, -129, 255, 256, -255, -256, 257,
            32767, -32768, -32767, 0x00FF, 0x7F00, -0x7F00, 0x5555, -0x5556]
    ws = edge + [q.randrange(-32768, 32768) for _ in range(200)]
    cases = {"MulSA": range(256), "MulQS": range(256), "MulSSigned": range(-128, 128)}
    ok = True
    for routine, bs in cases.items():
        cyc, bad, n = [], [], 0
        for w in ws:
            for b in bs:
                m.ram[z("mw")] = w & 0xFF
                m.ram[z("mw") + 1] = (w >> 8) & 0xFF
                m.ram[z("mb")] = b & 0xFF
                cyc.append(call(m, sym, routine))
                got = m.ram[z("r0")] | m.ram[z("r1")] << 8 | m.ram[z("r2")] << 16
                want = (w * b) & 0xFFFFFF
                kept = (m.ram[z("mw")] | m.ram[z("mw") + 1] << 8, m.ram[z("mb")])
                if got != want or kept != (w & 0xFFFF, b & 0xFF):
                    bad.append((w, b, hex(got), hex(want)))
                n += 1
        cyc.sort()
        status = "PASS" if not bad else f"FAIL {len(bad)}, first {bad[:3]}"
        print(f"{routine:<11} {n:>6} products {status}. Cycles, JSR and RTS included: "
              f"least {cyc[0]}, median {cyc[len(cyc) // 2]}, mean {sum(cyc) / len(cyc):.1f}, most {cyc[-1]}")
        ok &= not bad
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
