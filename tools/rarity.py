#!/usr/bin/env python3
"""Counts how often each byte shows up in some files, for COMMON in blocks.bx.

    tools/rarity.py file... > rarity.txt

Prints 256 numbers: 0 for the rarest byte, 255 for the most common. Bytes
that never show up are ordered so that ASCII control characters come first,
then the bytes UTF-8 never uses, then the others.
"""
import sys

counts = [0] * 256
for path in sys.argv[1:]:
    with open(path, "rb") as f:
        data = f.read()
    # Every file counts the same, whatever its size.
    for byte in range(256):
        counts[byte] += data.count(byte) / max(1, len(data))


def rank_of_missing(byte):
    if byte in (0xC0, 0xC1) or byte >= 0xF5:
        return 0
    return 1 if byte < 0x20 else 2


order = sorted(range(256), key=lambda b: (counts[b], rank_of_missing(b), b))
rank = [0] * 256
for place, byte in enumerate(order):
    rank[byte] = place

print("let COMMON = [")
for row in range(0, 256, 16):
    print("  " + ", ".join(str(n) for n in rank[row : row + 16]) + ",")
print("]")
