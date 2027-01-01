# search

Finding text in text, fast, for [BinX](https://github.com/binx-lang/compiler), written in BinX: one word, a few characters, or thousands of words in one pass. It replaces them, splits on them, highlights them, and does it on a stream or a file too big for memory.

```sh
binx add github.com/binx-packages/search
```

```binx
import search

fn main() -> ! {
  // One line, like Laravel's Str.
  print(search.contains_any("Gagnez au casino!", ["loterie", "casino"]))     // true
  print(search.replace("Mtl, Qc", {"Mtl": "Montréal", "Qc": "Québec"}))      // Montréal, Québec
  print(search.highlight("Poutine & café à Laval", ["laval", "café"]))
  // Poutine &amp; <mark>café</mark> à <mark>Laval</mark>

  // A filter with thousands of words: built once, used for every comment.
  let filter = search.words_with(["casino", "loterie"], search.Options(ignore_case: true, whole_words: true))
  print(filter.found_in("CASINO et casinos").join(", "))                     // casino
  print(filter.mask("Un CASINO à Laval", "*"))                               // Un ****** à Laval
}
```

- **One pass, whatever the number of words.** 5,000 words are found in 10 MB of text in 19 ms. The built-in `contains` would read the text 5,000 times.
- **No text makes it slow.** The time grows with the text's length, never with its square, even for a text made on purpose. Building the words has a limit on memory.
- **You choose which word wins**: the longest, the first in the list, or the one that ends first.
- **Streams.** A match can lie across two pieces, and only a few bytes wait between them.
- **Letters stay whole.** Replacing in a String never cuts an `é` in half.
- **The same answers as Rust, Go and PHP** on thousands of random texts, and on the own tests of Rust's `aho-corasick` and `memchr`.
- **Every line of the package is run by its tests.**

## Contents

- [Is it the right tool?](#is-it-the-right-tool)
- [Positions are bytes](#positions-are-bytes)
- [In one line](#in-one-line)
- [One word: Finder](#one-word-finder)
- [Some characters: Chars](#some-characters-chars)
- [Many words: Words](#many-words-words)
- [Options](#options)
- [Capitals, accents and whole words](#capitals-accents-and-whole-words)
- [Streams and big files](#streams-and-big-files)
- [Words from strangers](#words-from-strangers)
- [How it works](#how-it-works)
- [Compared with Go, Rust and PHP](#compared-with-go-rust-and-php)
- [Speed](#speed)
- [Limits](#limits)
- [Testing](#testing)

## Is it the right tool?

The methods that `String` already has are often enough. Use them first:

| You want | Use |
|---|---|
| Is one word in a text? Where is it first, last, or from a position on? | `text.contains(word)`, `text.find(word)`, `text.find_last(word)`, `text.find(word, 10)`. They're built in, need no package, and are as fast as this one. |
| One word replaced everywhere, or a split on one word | `text.replace(a, b)`, `text.split(sep)` |
| All the places of a word, a count, whole words, or capitals that don't matter | this package |
| The first `n` replaced, a split from the end, both sides of a mark | this package |
| Many words | this package |
| A pattern, like "three digits, then a dash" | [regex](https://github.com/binx-packages/regex) |
| "Montreal" that finds "Montréal" | [text](https://github.com/binx-packages/text): `text.contains_match` |

## Positions are bytes

Every position is a **byte**, as everywhere in BinX. `é` takes two bytes, so in `"é Laval"` the word `Laval` starts at 3. `start` is the first byte of a match and `end` is the byte after it, so `text.slice(m.start, m.end)` is the match.

A word that is text never matches inside a letter. So a String is cut only between letters, and the result is always valid text.

## In one line

For a short list of words and one text. Each builds what it needs, then forgets it: for many texts, build [Words](#many-words-words) once.

```binx
search.contains_any("Gagnez au casino", ["loterie", "casino"])       // true
search.contains_all("Gagnez au casino", ["Gagnez", "crypto"])        // false
search.starts_with_any("https://binx-lang.org", ["http://", "https://"])   // true
search.ends_with_any("photo.webp", [".jpg", ".webp"])                // true

search.count("banana", "an")                                         // 2
search.find_from("Laval, Lévis, Laval", "Laval", 1)                  // 15
search.find_last("Laval, Lévis, Laval", "Laval")                     // 15
search.find_all("banana", "an")                                      // [1, 3]

search.before("ana@example.com", "@")                                // ana
search.after("ana@example.com", "@")                                 // example.com
search.before_last("photo.min.js", ".")                              // photo.min
search.after_last("photo.min.js", ".")                               // js
search.between("[Laval] [QC]", "[", "]")                             // Laval

search.replace("Mtl, Qc", {"Mtl": "Montréal", "Qc": "Québec"})       // Montréal, Québec
search.replace_first("a-b-c", "-", "+")                              // a+b-c
search.replace_last("a-b-c", "-", "+")                               // a-b+c
search.remove("1 234,56 $", [" ", "$"])                              // 1234,56
search.fill('Bonjour {name}, à {city}!', {"name": "Ana", "city": "Laval"})   // Bonjour Ana, à Laval!
search.fill_with("Bonjour :name", {"name": "Ana"}, ":", "")          // Bonjour Ana

search.highlight("<b>Laval</b>", ["laval"])                          // &lt;b&gt;<mark>Laval</mark>&lt;/b&gt;
search.excerpt("Un café à Laval", ["laval"])                         // Un café à Laval
```

- An **empty word** in a list is never found. An empty key of `replace` is left out.
- `find_from` and `find_last` give an `Int?`: `none` when the word isn't there. `between` gives a `String?`.
- `before`, `after`, `before_last` and `after_last` give the whole text when the mark isn't there, as in Laravel.
- `between` stops at the first `close` after `open`: it's Laravel's `Str::betweenFirst`.
- `replace` is PHP's `strtr` with an array: one pass, the longest key wins, and what was put in is never replaced again. `{"a": "b", "b": "a"}` swaps the two letters.
- `fill` works in one pass too. A visitor named `{city}` stays `{city}`. A name without a value stays in the text.
- `highlight` gives HTML, with everything else escaped, so it can go straight to `http.html`. Capitals don't matter for `highlight` and `excerpt`.
- `excerpt` gives a `String?`: about 100 characters on each side of the first word found, `none` when no word is there. [More choices](#showing) with `Words`.

## One word: Finder

`search.finder(word)` prepares one word, to look for it in many texts.

```binx
let f = search.finder("ana")
f.contains("banana, ananas")                // true
f.find("banana, ananas")                    // 1
f.find_from("banana, ananas", 2)            // 3
f.find_last("banana, ananas")               // 10
f.find_last_before("banana, ananas", 6)     // 3: it ends at byte 6 or before
f.find_all("banana, ananas")                // [1, 8]
f.find_overlapping("banana, ananas")        // [1, 3, 8, 10]
f.count("banana, ananas")                   // 2
f.count_overlapping("banana, ananas")       // 4
f.replace("banana, ananas", "o")            // bona, onas
f.replace_n("banana, ananas", "o", 1)       // bona, ananas
f.replace_last("banana, ananas", "o")       // banana, anos
```

Without `overlapping` in the name, two places never share a byte: `ana` is found at 1 in `banana`, not at 1 and 3.

Splitting:

```binx
let comma = search.finder(", ")
comma.split("Laval, Lévis, Gatineau")             // ["Laval", "Lévis", "Gatineau"]
comma.split_n("Laval, Lévis, Gatineau", 2)        // ["Laval", "Lévis, Gatineau"]
comma.split_last_n("Laval, Lévis, Gatineau", 2)   // ["Laval, Lévis", "Gatineau"]
comma.split_after("Laval, Lévis, Gatineau")       // ["Laval, ", "Lévis, ", "Gatineau"]
```

`cut(text)` and `cut_last(text)` give both sides of the first or the last place, as Go's `strings.Cut`: a `search.Cut?` with `before` and `after`.

```binx
match search.finder("=").cut("city=Laval") {
  some(c) -> print("{c.before} is {c.after}")     // city is Laval
  none -> print("no =")
}
```

`search.finder_with(word, options)` takes the [options](#options) `ignore_case`, `whole_words` and `word_chars`.

`search.finder_bytes(word, options)` looks for `Bytes`. These methods take `Bytes` instead of a String: `contains_bytes`, `find_bytes`, `find_from_bytes`, `find_last_bytes`, `find_last_before_bytes`, `find_all_bytes`, `find_overlapping_bytes`, `count_bytes`, `count_overlapping_bytes`, `replace_bytes`, `replace_n_bytes`, `split_bytes`.

An **empty word** is found before every letter and at the end, as in Go and Rust: `search.finder("").count("été")` is 4.

## Some characters: Chars

`search.chars(set)` finds any of a few characters.

```binx
let marks = search.chars(",;…")
marks.contains("Laval; Lévis")          // true
marks.find("Laval; Lévis, QC")          // 5
marks.find_from("Laval; Lévis, QC", 6)  // 13
marks.find_last("Laval; Lévis, QC")     // 13
marks.find_all("Laval; Lévis, QC")      // [5, 13]
marks.count("Laval; Lévis, QC")         // 2
marks.split("Laval;Lévis,QC")           // ["Laval", "Lévis", "QC"]

let digits = search.chars("0123456789")
digits.find_other("2026-06-24")         // 4: the first character that isn't one
digits.find_last_other("2026-06-24")    // 7
```

`search.any_byte([10, 13])` does it for byte values, in data that isn't text. The methods for `Bytes` are `find_from_bytes`, `find_last_bytes`, `find_other_bytes`, `find_last_other_bytes`, `find_all_bytes` and `count_bytes`.

For any other rule, give a function. It gets the character's code point (233 for `é`):

```binx
search.find_where("à Laval, QC", fn(c) => c >= 65 and c <= 90)          // 3
search.find_last_where("à Laval, QC", fn(c) => c >= 65 and c <= 90)     // 11
```

## Many words: Words

`search.words(list)` prepares all the words at once. It can fail (an empty word, too much memory), so call it in a function that can fail. For a list written in the program, `search.must(list)` stops the program with the reason instead.

```binx
let w = search.words(["Saint", "Saint-Laurent", "Laval"])
```

A match is a `search.Match`: `start`, `end`, and `index`, the word's place in the list. `m.len()` is how many bytes it has, and `m.of(text)` is its text (`m.of_bytes(data)` for `Bytes`).

```binx
for m in w.find_all("Saint-Laurent, Laval") {
  print("{m.start}..{m.end} {w.word(m.index)}")
}
```

```
0..13 Saint-Laurent
15..20 Laval
```

### Finding

| | Gives |
|---|---|
| `w.contains(text)` | is any of them there? |
| `w.find(text)`, `w.find_from(text, from)` | the first match, a `Match?` |
| `w.find_all(text)` | every match, from left to right; they never share a byte |
| `w.find_overlapping(text)` | every word everywhere it is, inside others too, by where they start, the shortest first |
| `w.count(text)`, `w.count_overlapping(text)` | how many |
| `w.at(text, at)` | the word that starts exactly at a byte, a `Match?`: for reading a text step by step |
| `w.found_in(text)` | the words that are there, each once, in the list's order, those inside others too |
| `w.indexes_in(text)` | the same as places in the list |
| `w.contains_all(text)`, `w.missing_from(text)` | are they all there, and the ones that aren't |

```binx
w.count_overlapping("Saint-Laurent")        // 2
w.found_in("Laval, Saint-Laurent, Laval")   // ["Saint", "Saint-Laurent", "Laval"]
w.missing_from("Laval")                     // ["Saint", "Saint-Laurent"]
w.contains_all("Laval")                     // false
```

### Replacing

```binx
let short = search.words(["Mtl", "Qc"])
short.replace("Mtl, Qc", "?")                                // ?, ?
short.replace_each("Mtl, Qc", ["Montréal", "Québec"])        // Montréal, Québec
short.replace_with("Mtl, Qc", fn(m) => "[{m.index}]")        // [0], [1]
short.remove("Mtl, Qc")                                      // , 
short.mask("Mtl, Qc", "*")                                   // ***, **
short.wrap("Mtl, Qc", "**", "**")                            // **Mtl**, **Qc**
short.split("un Mtl deux Qc trois")                          // ["un ", " deux ", " trois"]
short.split_n("un Mtl deux Qc trois", 2)                     // ["un ", " deux Qc trois"]
```

- `replace_each` puts for each word the text at the same place in the second list. It fails with `Invalid` when the lists aren't as long.
- `replace_with` asks a function for each match. To leave one as it is, give `m.of(text)`.
- `mask` puts one mark for each letter, so `été` becomes three.

### Showing

```binx
let shown = search.must_with(["laval"], search.Options(ignore_case: true))
shown.highlight("Laval & co")                                // <mark>Laval</mark> &amp; co
shown.highlight_as("Laval", "<b class=\"hit\">", "</b>")     // <b class="hit">Laval</b>
shown.excerpt_with("Une très bonne poutine à Laval hier soir", search.Excerpt(radius: 12))   // ...poutine à Laval hier soir
```

| `search.Excerpt` | Default | |
|---|---|---|
| `radius` | `100` | how many characters to keep on each side of the first match |
| `omission` | `"..."` | what says that the text goes on |
| `cut_words` | `false` | `true` cuts in the middle of a word, to have exactly `radius` characters |

The tags of `highlight_as` are put in as they are. The compiler refuses tags made of a visitor's text.

### Bytes, and about the words

`search.words_bytes(list, options)` takes words that needn't be text. These methods take `Bytes`: `contains_bytes`, `find_bytes`, `find_from_bytes`, `at_bytes`, `find_all_bytes`, `find_overlapping_bytes`, `count_bytes`, `count_overlapping_bytes`, `indexes_in_bytes`, `replace_bytes`, `replace_each_bytes`, `replace_with_bytes`, `split_bytes`. A word that isn't valid UTF-8 is never found in a String.

`w.len()` is how many words there are, `w.word(i)` one of them, `w.shortest()` and `w.longest()` their lengths in bytes, `w.memory()` about how many bytes of memory they take, and `w.all_in_table()` whether the [fast table](#options) holds everything.

## Options

`search.words_with(list, options)`, `search.must_with(list, options)` and `search.words_bytes(list, options)` take a `search.Options`. Name only what you change: `search.Options(ignore_case: true)`.

| Setting | Default | |
|---|---|---|
| `ignore_case` | `false` | `A` to `Z` match `a` to `z` |
| `whole_words` | `false` | only whole words: `Laval` isn't found in `Lavallois` |
| `word_chars` | `""` | characters that belong to words, beyond letters, digits and `_` |
| `wins` | `search.Longest` | which word wins, below |
| `max_memory` | `268_435_456` | the most bytes of memory that building may take (256 MB); past it, `Invalid` |
| `table_memory` | `16_777_216` | how many of them the fast table may take (16 MB); past it, rarer states go in a form that's smaller and slower |
| `rare_pairs` | `8` | skip quickly over text without the words' rare letters, when this many pairs of letters are enough; `0` turns it off |
| `piece` | `65_536` | how many bytes are searched at once, at most |

Which word wins, when several match in the same place:

```binx
let list = ["Mont", "Montréal", "ré"]
search.must(list).replace("Montréal", "-")                                                 // -
search.must_with(list, search.Options(wins: search.FirstInList)).replace("Montréal", "-")  // --al
search.must_with(list, search.Options(wins: search.EndsFirst)).replace("Montréal", "-")    // --al
```

- `search.Longest`: the match that starts first; of those, the longest. PHP's `strtr`.
- `search.FirstInList`: the match that starts first; of those, the first in the list. Go's `strings.NewReplacer`.
- `search.EndsFirst`: the match that ends first; of those, the longest. Rust calls it "standard".

## Capitals, accents and whole words

**`ignore_case` is for `A` to `Z` only.** `CAFÉ` is found with `cafÉ`, not with `café`: `É` and `é` are two different letters for it. Put both in the list, or use the [text](https://github.com/binx-packages/text) package, whose `search_key` takes capitals and accents off any alphabet.

**`whole_words`** looks at the character before and the character after. Neither may be part of a word: a letter, a digit, an accent or `_`, in any alphabet (Unicode 17.0). It's the rule of `grep -w`:

```binx
let whole = search.Options(whole_words: true)
search.finder_with("Laval", whole).contains("Lavallois")                 // false
search.finder_with("caf", whole).contains("café")                        // false
search.finder_with("C++", whole).contains("C++, Go")                     // true
search.finder_with("Saint", whole).contains("Saint-Laurent")             // true
let dash = search.Options(whole_words: true, word_chars: "-")
search.finder_with("Saint", dash).contains("Saint-Laurent")              // false
```

When the longest word isn't whole, a shorter one can win: in `new yorkers`, with `new` and `new york`, `new` is found.

## Streams and big files

**A file, or anything read piece by piece.** `scan` calls a function for every match. Only a piece or two are in memory:

```binx
import fs
import search

fn main() -> ! {
  let errors = search.words(["failed", "timeout"])
  let f = fs.open("access.log")
  errors.scan(fn() => f.read_block(65_536), fn(m) -> ! {
    print("{errors.word(m.index)} at byte {m.start}")
  })
  f.close()
}
```

The first function gives the next piece, and `none` at the end: a file's `read_block`, a connection's read, anything. The package itself asks for no permission to read files.

**Replacing in a stream.** The second function gets the result, piece by piece:

```binx
let secrets = search.words(["mtl-1234", "qc-5678"])
let from = fs.open("access.log")
let to = fs.create("clean.log")
secrets.replace_stream(fn() => from.read_block(65_536), fn(part) => to.write_block(part), ["[key 1]", "[key 2]"])
from.close()
to.close()
```

`replace_stream_with(read, write, make)` asks `make(m, found)` for each match: `found` is its bytes, and it gives `Bytes`.

**When you're the one who's called**, with each piece as it arrives:

```binx
var s = words.stream()
s.add(piece)                 // for each piece
for m in s.found { ... }     // the matches this piece made certain
s.finish()                   // at the end
for m in s.found { ... }     // the last ones
```

- Positions count from the first piece's first byte.
- A match is certain once as many bytes as the longest word has have come after its start (four more with `whole_words`). Until then those bytes wait. With words of 20 bytes, that's 20 bytes.
- With words of more than 4,096 bytes, small pieces wait for each other, so `found` can come later. `finish` gives all that's left.
- `words.stream_overlapping()` gives every word everywhere it is.
- `words.replacer(with)` and `words.replacer_with(make)` do the same for replacing: after each `add`, and after `finish`, `out` has the bytes that are ready.

## Words from strangers

Text from strangers is safe: no text takes more than linear time.

A list of words from strangers is safe with `search.words_with(list, search.Options(max_memory: ...))`: past the limit it fails with `Invalid`, and you decide what to say. The functions in one line and `must` stop with a panic instead, which ends the process that called them (a web server answers that request with a 500, and goes on). So for such lists, use `words_with`.

Each byte of the words takes 56 bytes at most, plus the fast table. 5,000 words of 9 letters take 6 MB; 100,000 take 62 MB.

## How it works

**One word** (`matching/needle.bx`). A word taken as it is goes to the search that BinX has built in, 64 bytes of text at a time. For whole words, capitals that don't matter and overlapping places, the word's two rarest letters are looked for first, 256 bytes of text at a time, with calculations on eight bytes at once. The word is compared only where they are. When a text has too many false hopes, the search goes on with the Knuth-Morris-Pratt algorithm, which looks at each byte once.

**Many words** (`matching/automaton.bx`). It's the automaton of Aho and Corasick, with two changes. The words are written backward, and the text is read backward, one piece at a time. So at each byte the automaton knows which words *start* there, and who wins was decided while building. Nothing is read twice because a longer word didn't work out, which other libraries do. And a piece needs only a few bytes of what follows it, so four pieces are read side by side, and a stream works like a text in memory.

With few words, the text without any of their rare letters is passed over first, as for one word.

## Compared with Go, Rust and PHP

| | Go | Rust | PHP and Laravel | BinX |
|---|---|---|---|---|
| One word: first, last, from a position, all, count | ✅ `strings` | ✅ `memchr` | ✅ | ✅ |
| Overlapping places of one word | ❌ | ❌ | ❌ | ✅ |
| One of a few bytes or characters, and the opposite | ✅ | ✅ (`bstr`) | ✅ `strpbrk` | ✅ |
| Split: n pieces, from the end, keeping the word, cut in two | ✅ | ✅ | some | ✅ |
| Many words in one pass | ✅ cloudflare, petar-dambovaliev | ✅ `aho-corasick` | ✅ `strtr` | ✅ |
| Longest wins, first in the list wins, ends first | ✅ petar-dambovaliev | ✅ | longest | ✅ |
| Overlapping matches | ✅ | ✅ | ❌ | ✅ |
| Which words are there, each once | ✅ cloudflare | ❌ | ❌ | ✅ |
| Whole words | ✅ petar-dambovaliev | ❌ | ❌ | ✅, and a shorter word can win |
| Ignoring capitals | ✅ ASCII | ✅ ASCII | ✅ | ✅ ASCII |
| Match exactly at a position | ❌ | ✅ anchored | ❌ | ✅ `at` |
| Replace many: a list, a map, a function | ✅ | ✅ | ✅ | ✅ |
| Streams: find | ❌ | ✅ only "ends first" | ❌ | ✅ every choice, and overlapping |
| Streams: replace | ✅ `Replacer.WriteString` (the text in memory) | ✅ only "ends first" | ❌ | ✅ every choice |
| Linear time, however long the words are | ❌ | ❌ except "ends first" | not checked | ✅ |
| A limit on memory | ❌ | ✅ | ❌ | ✅ |
| Highlight, excerpt, mask, fill in names | ❌ | ❌ | ✅ some | ✅ |
| An empty word among many | ✅ | ✅ | ❌ | ❌ refused |
| Few words, 16 bytes at a time (SIMD) | ❌ | ✅ | ❌ | ✅ up to 16 words |

## Speed

10 MB of made-up French and English prose, on an Apple M1, December 2026. `bench/run.sh` runs the BinX, Go 1.25 and Rust 1.100 programs in turns, three times, and keeps the best time of each. BinX and Rust find the same matches.

| | BinX | BinX, tuned | Go | Rust |
|---|---|---|---|---|
| **5,000 words**, all matches (19,782) | **18.0 ms** | 16.0 ms | 43.8 ms | 50.2 ms (18.9 ms with its larger DFA) |
| 5,000 words, all replaced | **24.0 ms** | 22.0 ms | 69.6 ms | 51.2 ms |
| 5,000 words, which ones are there | **18.5 ms** | 16.5 ms | 59.8 ms | 50.2 ms |
| 100 words, all matches (429) | 16.5 ms | 14.5 ms | 37.4 ms | **15.8 ms** |
| 5 words, all matches (136) | **0.73 ms** | 0.73 ms | 37.4 ms | 1.12 ms |
| Building 5,000 words | 7.8 ms | 7.3 ms | 109 ms | **3.2 ms** |
| 100 words in 1,000 comments, ignoring capitals | 0.55 ms | 0.53 ms | 0.96 ms | **0.35 ms** |
| One word that isn't there | **0.25 ms** | 0.25 ms | 0.26 ms | 0.31 ms |
| One word that isn't there, with common letters | 0.52 ms | 0.52 ms | 3.2 ms | **0.43 ms** |
| One word, every place (8,632) | 0.72 ms | 0.70 ms | 4.4 ms | **0.47 ms** |
| One word ignoring capitals | 0.52 ms | 0.50 ms | 15.0 ms | **0.43 ms** |
| One word from the end | **0.25 ms** | 0.25 ms | 12.5 ms | 2.9 ms |
| One byte, counted | 0.41 ms | 0.41 ms | **0.21 ms** | 0.23 ms |
| The first of three characters | 0.34 ms | 0.33 ms | 5.1 ms | **0.33 ms** |
| `aaa...b` in 1 MB of `a` | **0.02 ms** | 0.02 ms | 1.3 ms | 1.3 ms |

- **BinX** has every check on. **BinX, tuned** is the same program built with `--unchecked`, which turns off the checks on lists and numbers. It gains little here, and some loops are even slower: there's no reason to use it for this package.
- **With many words, BinX is first**, because it reads four pieces of text side by side. Rust's default for 5,000 words uses much less memory: 0.4 MB, against 6 MB here.
- **Up to 16 words, and up to 16 characters of `A` to `Z` and the like, are looked for 16 bytes at a time**, with BinX's own `find_any`. So 5 words take hardly longer than one, and are found before Rust finds them. One plain word is a close race: Rust is ahead when the word is there often or has common letters, BinX when it isn't there or is looked for from the end. **Rust is first with one byte, with short texts, with 100 words by a little, and in building a list of words.**
- Go's `petar-dambovaliev/aho-corasick` counts 19,886 matches with the 5,000 words, and its `ReplaceAll` stops with a panic on this text. So the replacing line is Go's own `strings.NewReplacer`, and "which ones are there" is `cloudflare/ahocorasick`.

A text made to be slow: two words, `a` and many `a` followed by a `b`, in 300,000 `a`. The longest wins. The others read the same text again after each match:

| Length of the second word | BinX | Go (`petar-dambovaliev`) | Rust (`aho-corasick`) |
|---|---|---|---|
| 1,001 | **8 ms** | 1,822 ms | 513 ms |
| 4,001 | **7 ms** | 8,197 ms | 2,010 ms |
| 16,001 | **6 ms** | 28,653 ms | 8,161 ms |

Go's `strings.NewReplacer` takes 17, 28 and 103 ms for it.

One plain word, without options, is given to `String`'s own `find` and `replace`, so this package is as fast as they are: 0.26 ms and 0.25 ms for a word that isn't there, 1.6 ms for both to replace one that's there 8,632 times. Looking for it in 1,000 comments of 200 bytes costs a little more here: 0.040 ms against 0.032 ms.

## Limits

- **Bytes that aren't text**: a visitor's text (`req.body`) may hold some. Searching takes them as they are. In a new text, each becomes `�`.
- **An empty word among many is refused** with `Invalid`. Rust and Go find it between all letters. In a filter it's nearly always a mistake: an empty line at the end of a file.
- `ignore_case` is for `A` to `Z`. See [Capitals](#capitals-accents-and-whole-words).
- `find_overlapping` can give many matches: 1,000 words that are each other's beginnings give 1,000 matches at each place. Its time grows with the text and with the number of matches.
- One `find_from` far into a long text costs a few microseconds before it starts (nothing for one word without options). To go over all the matches, use `find_all`, not `find_from` in a loop.
- Words nearly alike ("Montrael") aren't found: that's another kind of search.
- Rust's low-level parts have no equivalent: walking the automaton by hand, and its choice between three kinds of automaton (`table_memory` chooses here).
- `text.search_key` and this package work together, but positions are then those of the key, not of the text.

## Testing

```sh
./test.sh
```

runs the tests and requires every line of the package to run.

- `tests/others_test.bx`: the 227 tests of `aho-corasick` (those without an empty word) and the 37 of `memchr`, each with several settings, then 2,500 random texts with the answers of Rust, Go and PHP. [tests/data/README.md](tests/data/README.md) says how they're made.
- `tests/random_test.bx`: 3,000 random texts against the plainest search there is, every word tried at every place, with every setting: whole words, capitals, the three winners, small tables, small pieces, and the text cut at random for the streams.
- `tests/stream_test.bx`: files, streams, and texts and lists of words made to be slow.
- `tests/api_test.bx`: every function and setting.

`bench/run.sh` writes the speed table again. It needs Go, Rust and Python.

## License

[Apache License 2.0](LICENSE). The test data of `aho-corasick` and `memchr`, and the table of letters from Unicode, have their own licenses: see [NOTICE](NOTICE).
