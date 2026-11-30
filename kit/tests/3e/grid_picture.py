"""The test picture for gridtest.asm, 96 by 80, and its bytes.

    python3 grid_picture.py            writes grid.inc
    import grid_picture; grid_picture.lit(r, c)

A border, both diagonals, and a chequerboard of 4 by 4 squares in the middle,
so that a column or a row out of place shows.
"""
ROWS, COLS = 80, 96


def lit(r, c):
    if r in (0, ROWS - 1) or c in (0, COLS - 1):
        return True
    if c == r + 8 or c == COLS - 9 - r:
        return True
    if 28 <= r < 52 and 32 <= c < 64:
        return (r // 4 + c // 4) % 2 == 0
    return False


def column_bytes(n):
    """Column array n: 80 bytes, index y is screen row 79 - y, bit 7 leftmost."""
    out = []
    for y in range(ROWS):
        r = ROWS - 1 - y
        b = 0
        for bit in range(8):
            if lit(r, 8 * n + bit):
                b |= 0x80 >> bit
        out.append(b)
    return out


if __name__ == "__main__":
    with open("grid.inc", "w") as f:
        f.write("; made by grid_picture.py: twelve column arrays of 80 bytes\n")
        for n in range(12):
            f.write(f"PicCol{n}\n")
            bs = column_bytes(n)
            for i in range(0, 80, 16):
                f.write("        .byte " + ",".join(f"${b:02X}" for b in bs[i:i + 16]) + "\n")
    print("wrote grid.inc")
