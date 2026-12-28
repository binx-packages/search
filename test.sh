#!/bin/sh
# Runs the package's tests with coverage: ./test.sh [binx test arguments]
#
# Every line must run (100%). The files in tests/data/ hold what Rust, Go and
# PHP answer (tests/data/README.md): the tests compare BinX's answers with them.
# random_test.bx tries thousands of random texts, so a test may take up to a
# minute on a slow computer.
set -eu
cd "$(dirname "$0")"

binx test --coverage --min 100 --timeout 60 "$@"
