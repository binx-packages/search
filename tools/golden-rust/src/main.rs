// Random words and texts with what Rust's aho-corasick, memchr and standard
// library answer, for rust_test.bx. One case on each line, tabs between:
//
//   capitals matter (0 or 1), the words with | between them, the text,
//   find_iter with leftmost-longest, leftmost-first and standard matches,
//   every overlapping match by start then end then word,
//   for the first word: where it is (memmem), where it is last, rsplitn(3)

use aho_corasick::{AhoCorasick, MatchKind};
use memchr::memmem;

struct Dice(u64);

impl Dice {
    fn roll(&mut self, below: u64) -> u64 {
        self.0 ^= self.0 << 13;
        self.0 ^= self.0 >> 7;
        self.0 ^= self.0 << 17;
        (self.0 >> 20) % below
    }
}

const LETTERS: &[&[&str]] = &[
    &["a", "b"],
    &["a", "b", "c", "A", "B", "C"],
    &["a", "é", "É", " ", "-", "b"],
    &["a", "a", "a", "a", "a", "a", "a", "b"],
    &["Q", "x", "e", "t", "a", " ", "s", "i", "n", "r", "o", "l", "1", "_", "…", "😀"],
];

fn piece(d: &mut Dice, letters: &[&str], longest: u64) -> String {
    let n = d.roll(longest) + 1;
    (0..n).map(|_| letters[d.roll(letters.len() as u64) as usize]).collect()
}

fn shown(found: &[(usize, usize, usize)]) -> String {
    found.iter().map(|m| format!("{}:{}:{}", m.0, m.1, m.2)).collect::<Vec<_>>().join(" ")
}

fn chosen(words: &[String], text: &str, fold: bool, kind: MatchKind) -> String {
    let ac = AhoCorasick::builder().ascii_case_insensitive(fold).match_kind(kind).build(words).unwrap();
    let found: Vec<_> = ac.find_iter(text).map(|m| (m.pattern().as_usize(), m.start(), m.end())).collect();
    shown(&found)
}

fn main() {
    let mut d = Dice(1642);
    for case in 0..1000 {
        let letters = LETTERS[d.roll(LETTERS.len() as u64) as usize];
        let longest = d.roll(8) + 1;
        let count = d.roll(7) + 1;
        let words: Vec<String> = (0..count).map(|_| piece(&mut d, letters, longest)).collect();
        let text = piece(&mut d, letters, if case % 100 == 0 { 1500 } else { 60 });
        let fold = d.roll(2) == 1;

        let ac = AhoCorasick::builder().ascii_case_insensitive(fold).build(&words).unwrap();
        let mut every: Vec<_> =
            ac.find_overlapping_iter(&text).map(|m| (m.pattern().as_usize(), m.start(), m.end())).collect();
        every.sort_by_key(|m| (m.1, m.2, m.0));

        let word = &words[0];
        let places: Vec<String> = memmem::find_iter(text.as_bytes(), word).map(|i| i.to_string()).collect();
        let last = memmem::rfind(text.as_bytes(), word.as_bytes()).map_or(-1, |i| i as i64);
        let mut split: Vec<&str> = text.rsplitn(3, word.as_str()).collect();
        split.reverse();
        println!(
            "{}\t{}\t{}\t{}\t{}\t{}\t{}\t{}\t{}\t{}",
            if fold { 0 } else { 1 },
            words.join("|"),
            text,
            chosen(&words, &text, fold, MatchKind::LeftmostLongest),
            chosen(&words, &text, fold, MatchKind::LeftmostFirst),
            chosen(&words, &text, fold, MatchKind::Standard),
            shown(&every),
            places.join(" "),
            last,
            split.join("|"),
        );
    }
}
