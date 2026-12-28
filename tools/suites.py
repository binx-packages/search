#!/usr/bin/env python3
"""Copies the test tables of Rust's aho-corasick and memchr into tests/data.

    tools/suites.py aho-corasick/src/tests.rs memchr/src/tests/substring/mod.rs

tests/data/aho-corasick.txt, one test on each line, tabs between:
    its group, its name, the words with | between them, the text, and the
    matches (the word's number, start and end) with spaces between them.
tests/data/memchr.txt:
    the word, the text, where it's first and where it's last (-1: nowhere).
"""
import os
import re
import sys

here = os.path.dirname(os.path.abspath(__file__))
data = os.path.join(here, "..", "tests", "data")
STRING = r'"(?:[^"\\]|\\.)*"'


def text(literal):
    def one(m):
        if m.group(1):
            return chr(int(m.group(1), 16))
        if m.group(2):
            return chr(int(m.group(2), 16))
        return {"n": "\n", "t": "\t", '"': '"', "\\": "\\", "0": "\0"}[m.group(3)]

    s = re.sub(r"\\u\{([0-9a-fA-F]+)\}|\\x([0-9a-fA-F]{2})|\\(.)", one, literal[1:-1])
    assert "\t" not in s and "\n" not in s and "|" not in s, s
    return s


source = open(sys.argv[1], encoding="utf-8").read()
source = re.sub(r"/\*.*?\*/", "", source, flags=re.S)
out = []
for group in re.finditer(r"^const (\w+): &'static \[SearchTest\] = &\[(.*?)^\];", source, re.S | re.M):
    for t in re.finditer(
        r"t!\(\s*(\w+),\s*&\[((?:\s*" + STRING + r"\s*,?)*)\s*\],\s*(" + STRING + r"),\s*&\[(.*?)\]\s*,?\s*\)",
        group.group(2),
        re.S,
    ):
        words = [text(w) for w in re.findall(STRING, t.group(2))]
        found = re.findall(r"\((\d+),\s*(\d+),\s*(\d+)\)", t.group(4))
        out.append(
            "\t".join([group.group(1), t.group(1), "|".join(words), text(t.group(3)), " ".join(":".join(m) for m in found)])
        )
    count = len(re.findall(r"t!\(", group.group(2)))
    assert count == sum(1 for line in out if line.startswith(group.group(1) + "\t")), group.group(1)
with open(os.path.join(data, "aho-corasick.txt"), "w", encoding="utf-8") as f:
    f.write("\n".join(out) + "\n")

source = open(sys.argv[2], encoding="utf-8").read()
out = []
PLACE = r"(Some\((\d+)\)|None)"
for t in re.finditer(r"Seed::new\(\s*(" + STRING + r"),\s*(" + STRING + r"),\s*" + PLACE + r",\s*" + PLACE, source):
    out.append("\t".join([text(t.group(1)), text(t.group(2)), t.group(4) or "-1", t.group(6) or "-1"]))
assert len(out) == source.count("    Seed::new(")
with open(os.path.join(data, "memchr.txt"), "w", encoding="utf-8") as f:
    f.write("\n".join(out) + "\n")
