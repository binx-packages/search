// Random words and texts with what Go's strings package and
// cloudflare/ahocorasick answer, for go_test.bx. One case on each line, tabs
// between:
//
//	the words with | between them, the text,
//	strings.NewReplacer(word 0 -> "<0>", word 1 -> "<1>"...),
//	Count, LastIndex, SplitN 3 and SplitAfter for the first word (pieces with
//	| between them), Replace of the first word by "*", twice at most,
//	IndexAny and LastIndexAny for the first word's letters, IndexFunc and
//	LastIndexFunc for a letter that isn't one of them,
//	the words cloudflare's Match says are there (their numbers, in order)
//
//	cd tools/golden-go && go run . | gzip -9n > ../../tests/data/go.txt.gz
package main

import (
	"fmt"
	"math/rand"
	"slices"
	"strings"

	"github.com/cloudflare/ahocorasick"
)

var letters = [][]string{
	{"a", "b"},
	{"a", "b", "c", "A", "B", "C"},
	{"a", "é", "É", " ", "-", "b"},
	{"a", "a", "a", "a", "a", "a", "a", "b"},
	{"Q", "x", "e", "t", "a", " ", "s", "i", "n", "r", "o", "l", "1", "_", "…", "😀"},
}

func piece(d *rand.Rand, from []string, longest int) string {
	var b strings.Builder
	for range d.Intn(longest) + 1 {
		b.WriteString(from[d.Intn(len(from))])
	}
	return b.String()
}

func main() {
	d := rand.New(rand.NewSource(1642))
	for i := range 1000 {
		from := letters[d.Intn(len(letters))]
		longest := d.Intn(8) + 1
		var words []string
		for range d.Intn(7) + 1 {
			w := piece(d, from, longest)
			if !slices.Contains(words, w) {
				words = append(words, w)
			}
		}
		size := 60
		if i%100 == 0 {
			size = 1500
		}
		text := piece(d, from, size)

		var pairs []string
		for i, w := range words {
			pairs = append(pairs, w, fmt.Sprintf("<%d>", i))
		}
		word := words[0]
		other := func(r rune) bool { return !strings.ContainsRune(word, r) }
		there := ahocorasick.NewStringMatcher(words).Match([]byte(text))
		slices.Sort(there)
		var numbers []string
		for _, n := range there {
			numbers = append(numbers, fmt.Sprint(n))
		}
		fmt.Println(strings.Join([]string{
			strings.Join(words, "|"),
			text,
			strings.NewReplacer(pairs...).Replace(text),
			fmt.Sprint(strings.Count(text, word)),
			fmt.Sprint(strings.LastIndex(text, word)),
			strings.Join(strings.SplitN(text, word, 3), "|"),
			strings.Join(strings.SplitAfter(text, word), "|"),
			strings.Replace(text, word, "*", 2),
			fmt.Sprint(strings.IndexAny(text, word)),
			fmt.Sprint(strings.LastIndexAny(text, word)),
			fmt.Sprint(strings.IndexFunc(text, other)),
			fmt.Sprint(strings.LastIndexFunc(text, other)),
			strings.Join(numbers, " "),
		}, "\t"))
	}
}
