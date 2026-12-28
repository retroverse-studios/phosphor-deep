"""The lists of colours for a cartridge with KIT_ROW_COLOUR (KIT.md, "A
colour for every row"). A cartridge's own tool describes its screens and
calls write(); kit_far.inc reads what it writes.

    from rows import bands, write
    lists = [bands((0, 0xCA), (64, 0x0E), (72, 0x1C)), ...]
    write("build/gen/rows.inc", lists, help_of=[0, 5, 5, 6], map_rows=7)
"""
ROWS = 80
MOST = 0x7D                     # nextroom's $FD to $FF have other uses


def bands(*pairs):
    """(first row, colour) pairs, from row 0, to a list of (rows, colour)."""
    ends = [row for row, _ in pairs[1:]] + [ROWS]
    out = [(end - row, col) for (row, col), end in zip(pairs, ends)]
    if pairs[0][0] != 0 or any(n < 1 for n, _ in out):
        raise ValueError(f"bands must start at row 0 and go down: {pairs}")
    return out


def colours(lst):
    """A list of (rows, colour) as the 80 rows' colours, the top row first."""
    return [c for n, c in lst for _ in range(n)]


def write(path, lists, help_of, map_rows=None):
    """lists: list n is room n's own (0 the menu's or the map's sea), then any
    others. help_of: for each room, its help page's list; the first is not
    used. map_rows: with KIT_MAP, the number of the map's list 1's colours."""
    if len(lists) > MOST:
        raise ValueError(f"{len(lists)} lists, and {MOST} is the most")
    if len(help_of) > len(lists) or max(help_of) >= len(lists):
        raise ValueError("a room without a list of its own, or a help page without one")
    for l in lists:
        if sum(n for n, _ in l) != ROWS:
            raise ValueError(f"not {ROWS} rows: {l}")
    out = ["; Colours of the rows, written by a cartridge's tool with the kit's tools/rows.py.",
           "; A list is pairs, how many rows and their colour, from the top."]
    if map_rows is not None:
        out.append(f"MAP_ROWS = {map_rows}")
    seen, body, names = {}, [], []
    for l in lists:
        k = tuple(l)
        if k not in seen:
            seen[k] = f"RowL{len(seen)}"
            body.append(f"{seen[k]} .byte " + ", ".join(f"{n},${c:02X}" for n, c in l))
        names.append(seen[k])
    table = lambda label, items: [(label if i == 0 else "").ljust(9) + ".byte " + ", ".join(items[i:i + 12])
                                  for i in range(0, len(items), 12)]
    out += table("RowsLo", ["<" + n for n in names]) + table("RowsHi", [">" + n for n in names])
    out += table("HelpRows", [str(h) for h in help_of])
    open(path, "w").write("\n".join(out + body) + "\n")
