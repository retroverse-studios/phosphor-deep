"""Build a small ROM of routines and call them one at a time in the
cycle-exact 6507 (vcs.py). For testing arithmetic away from a cartridge.

    from harness import build, call
    rom, sym = build("tests/harness_mul.asm", include=["src"], make={"squares.inc": "make_squares.py"})
    m = vcs.Machine(rom); [m.step() for _ in range(100)]        # through Reset
    cycles = call(m, sym, "MulQS")                               # JSR to RTS

The harness ROM must have a label Halt (`Halt jmp Halt`): call() pushes its
address as the return address and runs until the 6507 gets there.
"""
import os, subprocess, sys, tempfile
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import vcs  # noqa: E402


def dasm_include():
    exe = subprocess.run(["which", "dasm"], capture_output=True, text=True).stdout.strip()
    return os.path.join(os.path.dirname(os.path.dirname(os.path.realpath(exe))), "machines", "atari2600")


def build(asm, include=(), make=None, generated=()):
    """Assemble `asm`. include: folders of source. make: {file: kit tool that
    writes it}. generated: (file, [command...]) pairs for other tables, the
    command given the output path as its last argument. -> (rom bytes, symbols)."""
    out = tempfile.mkdtemp()
    for name, tool in (make or {}).items():
        subprocess.run([sys.executable, os.path.join(HERE, tool), os.path.join(out, name)], check=True, capture_output=True)
    for name, cmd in generated:
        subprocess.run(list(cmd) + [os.path.join(out, name)], check=True, capture_output=True)
    rom, sym = os.path.join(out, "harness.bin"), os.path.join(out, "harness.sym")
    args = ["dasm", asm, "-I" + dasm_include(), "-I" + out] + ["-I" + d for d in include] + ["-f3", "-v0", "-o" + rom, "-s" + sym]
    r = subprocess.run(args, capture_output=True, text=True)
    if r.returncode:
        sys.exit(r.stdout + r.stderr)
    return open(rom, "rb").read(), vcs.symbols(sym)


def call(m, sym, routine):
    """Run one routine from a JSR to its RTS. -> cycles, JSR and RTS included."""
    ret = sym["Halt"] - 1
    m.push(ret >> 8)
    m.push(ret & 0xFF)
    m.pc = sym[routine]
    start = m.clk - 6               # the JSR that would have called it
    while m.pc != sym["Halt"]:
        m.step()
    return m.clk - start
