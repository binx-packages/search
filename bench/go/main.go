// The work of bench/bench.bx with Go: strings, cloudflare/ahocorasick and
// petar-dambovaliev/aho-corasick, on the same texts. Prints "name nanoseconds
// answer" for each line of the README's table.
//
//	cd bench/go && go run .
package main

import (
	"fmt"
	"os"
	"strings"
	"time"

	"github.com/cloudflare/ahocorasick"
	petar "github.com/petar-dambovaliev/aho-corasick"
)

// The best of a few turns: for at least 300 ms, and three times.
func measure(name string, f func() int) {
	best := time.Duration(1 << 62)
	answer := 0
	started := time.Now()
	for turns := 0; turns < 3 || time.Since(started) < 300*time.Millisecond; turns++ {
		t := time.Now()
		answer = f()
		best = min(best, time.Since(t))
	}
	fmt.Println(name, best.Nanoseconds(), answer)
}

func read(name string) string {
	data, err := os.ReadFile("../data/" + name)
	if err != nil {
		panic(err)
	}
	return string(data)
}

func lines(name string) []string {
	return strings.Split(strings.TrimRight(read(name), "\n"), "\n")
}

func build(words []string, fold, dfa bool) petar.AhoCorasick {
	b := petar.NewAhoCorasickBuilder(petar.Opts{AsciiCaseInsensitive: fold, MatchKind: petar.LeftMostLongestMatch, DFA: dfa})
	return b.Build(words)
}

func main() {
	text := read("text.txt")
	hostile := read("hostile.txt")
	comments := lines("comments.txt")
	few := lines("few.txt")
	hundred := lines("hundred.txt")
	many := lines("words.txt")

	measure("absent", func() int { return strings.Index(text, "Chicoutimi") + 1 })
	measure("common", func() int { return strings.Index(text, "entrepreneur") + 1 })
	measure("rare", func() int { return strings.Count(text, "Trois-Rivières") })
	measure("often", func() int { return strings.Count(text, "entrepôt") })
	measure("byte", func() int { return strings.Count(text, "\n") })
	measure("three", func() int { return strings.IndexAny(text, "<>&") + 1 })
	measure("last", func() int { return strings.LastIndex(text, "Chicoutimi") + 1 })
	needle := strings.Repeat("a", 500) + "b"
	measure("hostile", func() int { return strings.Index(hostile, needle) + 1 })

	fold := build([]string{"Trois-Rivières"}, true, true)
	measure("fold", func() int { return len(fold.FindAll(text)) })
	ac := build(few, false, true)
	measure("few", func() int { return len(ac.FindAll(text)) })
	ac = build(hundred, false, true)
	measure("hundred", func() int { return len(ac.FindAll(text)) })
	ac = build(many, false, true)
	measure("many", func() int { return len(ac.FindAll(text)) })
	// petar's Replacer.ReplaceAll panics on this text (slice bounds out of
	// range), so replacing is measured with the standard library alone.
	pairs := make([]string, 0, 2*len(many))
	for _, w := range many {
		pairs = append(pairs, w, strings.ToUpper(w))
	}
	std := strings.NewReplacer(pairs...)
	measure("replace", func() int { return len(std.Replace(text)) })
	measure("build", func() int { b := build(many, false, true); return b.PatternCount() })
	cf := ahocorasick.NewStringMatcher(many)
	measure("which", func() int { return len(cf.Match([]byte(text))) })
	ac = build(hundred, true, true)
	measure("comments", func() int {
		n := 0
		for _, c := range comments {
			if ac.Iter(c).Next() != nil {
				n++
			}
		}
		return n
	})
	measure("short", func() int {
		n := 0
		for _, c := range comments {
			if strings.Contains(c, "entrepreneur") {
				n++
			}
		}
		return n
	})
}
