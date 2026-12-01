#!/usr/bin/env python3
"""Passwords: the hero and the dungeons conquered, as 8 characters.

    python3 tools/password.py WORLD HPMAX ATK DEF GOLD     make one (numbers in decimal)
    python3 tools/password.py PASSWORD                    read one back

The cartridge (src/rooms/world.inc, MakePass and TryPass) follows this
exactly; tests/monsters.py checks the two against each other.

Forty bits, five bytes, as the cartridge keeps them:

    b0  the most HP (BCD, 12-99)
    b1  attack (high nibble, 1-9), defence (low nibble, 1-9)
    b2  gold, the thousands and hundreds (BCD)
    b3  gold, the tens (high nibble; gold always ends in 0), and the
        dungeons conquered 0-3 (low nibble)
    b4  the dungeons conquered 4-5 (bits 7-6), and a check (bits 5-0)

The check is the sum of b0-b3 and b4's top two bits, the low six bits of
it, exclusive-or CHECK_KEY. Then each byte is exclusive-or'd with KEY and
chained, from b4 back to b0 (b3 with b4's nibbles swapped, then b2 with b3's
as it now is, and so on), so the check, which any change moves, reaches every
bit and
neighbouring passwords look nothing alike. The 40 bits are read off five at
a time, from b0's top bit, as letters of ALPHABET (no I or O, no 0 or 1).
"""
import sys

ALPHABET = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"
KEY = [0x5A, 0xC3, 0x96, 0x3D, 0xE7]
CHECK_KEY = 0x2B
LENGTH = 8


def bcd(v):
    return (v // 10) << 4 | v % 10


def unbcd(b):
    return (b >> 4) * 10 + (b & 15)


def swap(v):
    return (v << 4 | v >> 4) & 0xFF


def check(b):
    return ((b[0] + b[1] + b[2] + b[3] + (b[4] & 0xC0)) & 63) ^ CHECK_KEY


def make(world, hpmax, atk, dfn, gold):
    """The password for a hero (gold a multiple of 10, below 10000)."""
    b = [bcd(hpmax), atk << 4 | dfn, (gold // 1000 % 10) << 4 | gold // 100 % 10,
         (gold // 10 % 10) << 4 | (world & 15), (world >> 4 & 3) << 6]
    b[4] |= check(b)
    b = [x ^ k for x, k in zip(b, KEY)]
    for i in range(3, -1, -1):
        b[i] ^= swap(b[i + 1])
    bits = int.from_bytes(bytes(b), "big")
    return "".join(ALPHABET[bits >> (35 - 5 * i) & 31] for i in range(LENGTH))


def read(word):
    """The hero a password holds: (world, hpmax, atk, dfn, gold), or None if
    it is no password."""
    if len(word) != LENGTH or any(c not in ALPHABET for c in word):
        return None
    bits = 0
    for c in word:
        bits = bits << 5 | ALPHABET.index(c)
    b = list(bits.to_bytes(5, "big"))
    for i in range(4):
        b[i] ^= swap(b[i + 1])
    b = [x ^ k for x, k in zip(b, KEY)]
    if b[4] & 63 != check(b):
        return None
    hp, atk, dfn = b[0], b[1] >> 4, b[1] & 15
    digits = [hp >> 4, hp & 15, b[2] >> 4, b[2] & 15, b[3] >> 4]
    world = b[3] & 15 | (b[4] >> 6) << 4
    if any(d > 9 for d in digits) or not 1 <= atk <= 9 or not 1 <= dfn <= 9 or unbcd(hp) < 12 or not world:
        return None
    gold = (b[2] >> 4) * 1000 + (b[2] & 15) * 100 + (b[3] >> 4) * 10
    return world, unbcd(hp), atk, dfn, gold


if __name__ == "__main__":
    if len(sys.argv) == 2:
        print(read(sys.argv[1]))
    else:
        print(make(*map(int, sys.argv[1:6])))
