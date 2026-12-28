"""Run a ROM in Gopher2600 without a window, print what cartridge type it
chose, and save a screenshot after a number of frames.

    python3 gopher_run.py ROM SHOT.png [FRAMES] [SHOT2.png]

With SHOT2, also saves the frame after.

Gopher2600 is looked for in $GOPHER2600, then in the deep-six and
game-of-life folders beside this one. The pseudo-terminal trick is from B3/S23's
shared/tools/scenes.py: Gopher2600's headless terminal reads its commands
in pieces of 255 bytes, and a terminal in line mode hands over one line per read.
"""
import os, pty, re, subprocess, sys, termios

HERE = os.path.dirname(os.path.abspath(__file__))
def _find():
    """Up from here until a folder with deep-six or game-of-life beside it, and .tools/gopher2600 in that."""
    d = HERE
    for _ in range(6):
        d = os.path.dirname(d)
        for folder in ("deep-six", "game-of-life"):
            p = os.path.join(d, folder, ".tools", "gopher2600")
            if os.path.exists(p):
                return p
    return "gopher2600"


DEFAULT = _find()


def main():
    rom, shot = sys.argv[1], os.path.abspath(sys.argv[2])
    frames = int(sys.argv[3]) if len(sys.argv) > 3 else 400
    exe = os.environ.get("GOPHER2600") or DEFAULT
    lines = ["CARTRIDGE", f"BREAK FR {frames}", "RUN", "TV FRAME", f"SCREENSHOT {shot}"]
    if len(sys.argv) > 4:
        lines += ["STEP FRAME", f"SCREENSHOT {os.path.abspath(sys.argv[4])}"]
    lines.append("QUIT")
    master, slave = pty.openpty()
    attrs = termios.tcgetattr(slave)
    attrs[3] &= ~termios.ECHO
    termios.tcsetattr(slave, termios.TCSANOW, attrs)
    proc = subprocess.Popen([exe, "headless", rom], stdin=slave, stdout=subprocess.PIPE,
                            stderr=subprocess.STDOUT, text=True)
    os.close(slave)
    for line in lines:
        os.write(master, (line + "\n").encode())
    try:
        out, _ = proc.communicate(timeout=300)
    finally:
        os.close(master)
    print(out.strip()[-1500:])
    print("screenshot:", shot if os.path.exists(shot) else "NONE")


if __name__ == "__main__":
    main()
