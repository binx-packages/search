#!/usr/bin/env python3
"""Writes NOT_LETTERS of edges.bx: the characters past ASCII that aren't part
of a word, from the Unicode data in Python's unicodedata.

    tools/letters.py > letters.txt

A character is part of a word when its category is a letter (L*), a mark
(M*), a number (N*) or a connector like the underscore (Pc). Variation
selectors (U+FE00 to U+FE0F) aren't: they follow emoji. Code points without a
character go with their neighbours, which keeps the list short.
"""
import unicodedata


def in_word(code):
    category = unicodedata.category(chr(code))
    if category in ("Cn", "Cs", "Co"):
        return None
    if 0xFE00 <= code <= 0xFE0F:
        return False
    return category[0] in "LMN" or category == "Pc"


ranges = []
for code in range(0x80, 0x110000):
    kind = in_word(code)
    if kind is None:
        continue
    if ranges and ranges[-1][0] == kind:
        ranges[-1][2] = code
    else:
        ranges.append([kind, code, code])

numbers = [n for kind, first, last in ranges if not kind for n in (first, last)]
print("// Unicode " + unicodedata.unidata_version + ".")
print("let NOT_LETTERS = [")
for i in range(0, len(numbers), 12):
    print("  " + ", ".join(str(n) for n in numbers[i : i + 12]) + ",")
print("]")
