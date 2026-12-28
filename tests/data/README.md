# The test data

| File | What it is | How to write it again |
|---|---|---|
| `aho-corasick.txt` | the 227 cases of the Rust crate's own tests (`src/tests.rs`, version 1.1.5) | `tools/suites.py <aho-corasick>/src/tests.rs <memchr>/src/tests/substring/mod.rs` |
| `memchr.txt` | the 37 cases of the Rust crate's own tests for one word (version 2.8.4) | the same command |
| `rust.txt.gz` | 1,000 random texts with the answers of `aho-corasick`, `memchr::memmem` and `str::rsplitn` | `cd tools/golden-rust && cargo run --release \| gzip -9n > ../../tests/data/rust.txt.gz` |
| `go.txt.gz` | 1,000 random texts with the answers of Go's `strings` and `cloudflare/ahocorasick` | `cd tools/golden-go && go run . \| gzip -9n > ../../tests/data/go.txt.gz` |
| `php.txt.gz` | 500 random texts with the answers of PHP's `strtr` and `str_ireplace` | `php tools/golden.php \| gzip -9n > tests/data/php.txt.gz` |

What each line holds is written at the top of the program that makes the file. The first two are by Andrew Gallant, under the MIT License: see [NOTICE](../NOTICE).
