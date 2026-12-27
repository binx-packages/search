// The work of bench/bench.bx with Rust's memchr and aho-corasick, on the same
// texts. Prints "name nanoseconds answer" for each line of the README's table.
//
//     cd bench/rust && cargo run --release

use aho_corasick::{AhoCorasick, AhoCorasickKind, MatchKind};
use memchr::{memchr3, memmem};
use std::hint::black_box;
use std::time::Instant;

// The best of a few turns: for at least 300 ms, and three times.
fn time(name: &str, f: &mut dyn FnMut() -> usize) {
    let mut best = u128::MAX;
    let mut answer = 0;
    let started = Instant::now();
    let mut turns = 0;
    while turns < 3 || started.elapsed().as_millis() < 300 {
        let t = Instant::now();
        answer = black_box(f());
        best = best.min(t.elapsed().as_nanos());
        turns += 1;
    }
    println!("{name} {best} {answer}");
}

fn read(name: &str) -> String {
    std::fs::read_to_string(format!("{}/../data/{}", env!("CARGO_MANIFEST_DIR"), name)).unwrap()
}

fn lines(name: &str) -> Vec<String> {
    read(name).lines().map(|l| l.to_string()).collect()
}

fn build(words: &[String], fold: bool) -> AhoCorasick {
    AhoCorasick::builder().match_kind(MatchKind::LeftmostLongest).ascii_case_insensitive(fold).build(words).unwrap()
}

fn main() {
    let text = read("text.txt");
    let b = text.as_bytes();
    let hostile = read("hostile.txt");
    let comments = lines("comments.txt");
    let few = lines("few.txt");
    let hundred = lines("hundred.txt");
    let many = lines("words.txt");

    time("absent", &mut || memmem::find(b, b"Chicoutimi").map_or(0, |i| i + 1));
    time("common", &mut || memmem::find(b, b"entrepreneur").map_or(0, |i| i + 1));
    time("rare", &mut || memmem::find_iter(b, "Trois-Rivières").count());
    time("often", &mut || memmem::find_iter(b, "entrepôt").count());
    time("byte", &mut || memchr::memchr_iter(b'\n', b).count());
    time("three", &mut || memchr3(b'<', b'>', b'&', b).map_or(0, |i| i + 1));
    time("last", &mut || memmem::rfind(b, b"Chicoutimi").map_or(0, |i| i + 1));
    let mut needle = "a".repeat(500);
    needle.push('b');
    time("hostile", &mut || memmem::find(hostile.as_bytes(), needle.as_bytes()).map_or(0, |i| i + 1));

    let fold = build(&["Trois-Rivières".to_string()], true);
    time("fold", &mut || fold.find_iter(&text).count());
    let ac = build(&few, false);
    time("few", &mut || ac.find_iter(&text).count());
    let ac = build(&hundred, false);
    time("hundred", &mut || ac.find_iter(&text).count());
    let ac = build(&many, false);
    time("many", &mut || ac.find_iter(&text).count());
    let dfa = AhoCorasick::builder()
        .match_kind(MatchKind::LeftmostLongest)
        .kind(Some(AhoCorasickKind::DFA))
        .build(&many)
        .unwrap();
    time("many-dfa", &mut || dfa.find_iter(&text).count());
    let with: Vec<String> = many.iter().map(|w| w.to_uppercase()).collect();
    time("replace", &mut || ac.replace_all(&text, &with).len());
    let standard = AhoCorasick::new(&many).unwrap();
    time("which", &mut || {
        let mut there = vec![false; many.len()];
        for m in standard.find_overlapping_iter(&text) {
            there[m.pattern().as_usize()] = true;
        }
        there.iter().filter(|x| **x).count()
    });
    time("build", &mut || build(&many, false).patterns_len());
    let ac = build(&hundred, true);
    time("comments", &mut || comments.iter().filter(|c| ac.is_match(c.as_str())).count());
    let finder = memmem::Finder::new("entrepreneur");
    time("short", &mut || comments.iter().filter(|c| finder.find(c.as_bytes()).is_some()).count());
    println!("memory {} {}", build(&many, false).memory_usage(), dfa.memory_usage());
}
