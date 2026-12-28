"""A QR code of a link, as squares: version 7 or 4, the standard's mask 0.

From our Lot & Block, and before that NUMERON. tools/send.py uses it for the
code the cartridge draws, and the tests to check it. The link is in two
pieces: the site in capitals, which pack small, and then # and the report.
"""
ALNUM = "0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZ $%*+-./:"
LEVEL = {"L": 0b01, "M": 0b00}
# across, the middles of the small eyes, data bytes in each block, correction bytes a block
SIZES = {(4, "M"): (33, (6, 26), (32, 32), 18),
         (7, "L"): (45, (6, 22, 38), (78, 78), 20),
         (7, "M"): (45, (6, 22, 38), (31, 31, 31, 31), 18),
         (15, "M"): (77, (6, 26, 48, 70), (41,) * 5 + (42,) * 5, 24)}

EXP = [1]
for _ in range(254):
    v = EXP[-1] << 1
    EXP.append(v ^ 0x11D if v > 255 else v)
LOG = {v: i for i, v in enumerate(EXP)}


def mul(a, b):
    return EXP[(LOG[a] + LOG[b]) % 255] if a and b else 0


def correction(data, n):
    g = [1]
    for i in range(n):
        g = [a ^ mul(b, EXP[i]) for a, b in zip(g + [0], [0] + g)]
    r = [0] * n
    for d in data:
        f = d ^ r[0]
        r = [a ^ mul(f, c) for a, c in zip(r[1:] + [0], g[1:])]
    return r


def number(n, bits):
    return f"{n:0{bits}b}"


def alnum(s, kind=(7, "L")):
    out = "0010" + number(len(s), 9 if kind[0] < 10 else 11)
    for i in range(0, len(s), 2):
        p = [ALNUM.index(c) for c in s[i:i + 2]]
        out += number(p[0] * 45 + p[1], 11) if len(p) == 2 else number(p[0], 6)
    return out


def octets(s, kind=(7, "L")):
    return "0100" + number(len(s), 8 if kind[0] < 10 else 16) + "".join(number(ord(c), 8) for c in s)


def bch(value, bits, poly):
    """value with its check bits after it."""
    v = value << bits
    for i in range(v.bit_length() - 1, bits - 1, -1):
        if v >> i & 1:
            v ^= poly << (i - bits)
    return value << bits | v


def code(kind, bits):
    """The code as rows of squares, True for dark. Always the standard's mask 0."""
    version, level = kind
    n, eyes, blocks, ec = SIZES[kind]
    g = {}
    for r0, c0 in ((0, 0), (0, n - 7), (n - 7, 0)):                     # the three big eyes
        for r in range(-1, 8):
            for c in range(-1, 8):
                if 0 <= r0 + r < n and 0 <= c0 + c < n:
                    g[r0 + r, c0 + c] = 0 <= r < 7 and 0 <= c < 7 and max(abs(r - 3), abs(c - 3)) != 2
    for i in range(8, n - 8):                                           # the dotted lines between them
        g[6, i] = g[i, 6] = i % 2 == 0
    for er in eyes:                                                     # the small eyes
        for ec_ in eyes:
            if (er, ec_) in ((6, 6), (6, n - 7), (n - 7, 6)):
                continue
            for r in range(-2, 3):
                for c in range(-2, 3):
                    g[er + r, ec_ + c] = max(abs(r), abs(c)) != 1
    f = bch(LEVEL[level] << 3, 10, 0x537) ^ 0x5412                      # the level and the mask, twice
    a = [(8, c) for c in (0, 1, 2, 3, 4, 5, 7, 8)] + [(r, 8) for r in (7, 5, 4, 3, 2, 1, 0)]
    b = [(r, 8) for r in range(n - 1, n - 8, -1)] + [(8, c) for c in range(n - 8, n)]
    for spots in (a, b):
        for i, at in enumerate(spots):
            g[at] = bool(f >> (14 - i) & 1)
    g[n - 8, 8] = True
    if version >= 7:                                                    # and from 7 up, the version, twice
        f = bch(version, 12, 0x1F25)
        for i in range(18):
            g[i // 3, n - 11 + i % 3] = g[n - 11 + i % 3, i // 3] = bool(f >> i & 1)

    size = sum(blocks)
    bits += "0" * min(4, size * 8 - len(bits))
    assert len(bits) <= size * 8, "too long for this code"
    bits += "0" * (-len(bits) % 8)
    d = [int(bits[i:i + 8], 2) for i in range(0, len(bits), 8)]
    d += [(0xEC, 0x11)[i % 2] for i in range(size - len(d))]
    parts, at = [], 0
    for b_ in blocks:
        parts.append(d[at:at + b_])
        at += b_
    fixes = [correction(p, ec) for p in parts]
    stream = [p[i] for i in range(max(blocks)) for p in parts if i < len(p)] + [p[i] for i in range(ec) for p in fixes]
    flow = iter("".join(number(v, 8) for v in stream))
    up = True
    for right in range(n - 1, 0, -2):
        c = right if right > 6 else right - 1
        for r in range(n - 1, -1, -1) if up else range(n):
            for k in (c, c - 1):
                if (r, k) not in g:
                    g[r, k] = (next(flow, "0") == "1") ^ ((r + k) % 2 == 0)
        up = not up
    return [[g[r, c] for c in range(n)] for r in range(n)]
