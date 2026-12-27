#!/bin/sh
# The README's speed table: the BinX, Go and Rust programs in turns, three
# times, and the best time of each. Needs Go, Rust and Python.
set -eu
cd "$(dirname "$0")"

[ -f data/text.txt ] || python3 make_input.py
mkdir -p data/runs
binx build bench.bx -o data/bench-binx >&2
binx build --unchecked bench.bx -o data/bench-tuned >&2
(cd go && go build -o ../data/bench-go .)
(cd rust && cargo build --release --quiet && cp target/release/bench-rust ../data/bench-rust)

for turn in 1 2 3; do
  data/bench-binx > data/runs/binx.$turn
  data/bench-tuned > data/runs/tuned.$turn
  (cd go && ../data/bench-go) > data/runs/go.$turn
  data/bench-rust > data/runs/rust.$turn
done
python3 -I table.py data/runs
