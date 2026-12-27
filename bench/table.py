#!/usr/bin/env python3
"""The best of each program's runs, side by side: called by run.sh."""
import glob
import os
import sys

best, answers, names = {}, {}, []
for path in sorted(glob.glob(os.path.join(sys.argv[1], "*.*"))):
    program = os.path.basename(path).split(".")[0]
    for line in open(path, encoding="utf-8"):
        name, ns, answer = line.split()
        if name not in names:
            names.append(name)
        key = (name, program)
        best[key] = min(best.get(key, 1 << 62), int(ns))
        answers.setdefault(name, {})[program] = answer


def shown(ns):
    if ns is None:
        return "-"
    return f"{ns / 1e6:.2f} ms" if ns >= 1e6 else f"{ns / 1e3:.0f} us"


programs = ["binx", "tuned", "go", "rust"]
print(f"{'':22}" + "".join(f"{p:>12}" for p in programs))
for name in names:
    print(f"{name:22}" + "".join(f"{shown(best.get((name, p))):>12}" for p in programs), end="")
    print("   answers differ: " + str(answers[name]) if len(set(answers[name].values())) > 1 else "")
