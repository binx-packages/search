#!/usr/bin/env python3
"""Writes the benchmarks' texts in bench/data: the same bytes on every run.

    text.txt     10 MB of made-up prose, in French and English, with city names
    words.txt    5,000 made-up words; about one word in a hundred of the text
                 is one of them
    few.txt      5 cities
    hundred.txt  the first 100 of words.txt
    comments.txt 1,000 comments of about 200 bytes
    hostile.txt  1 MB of the letter a
"""
import os
import random

here = os.path.dirname(os.path.abspath(__file__))
out = os.path.join(here, "data")
os.makedirs(out, exist_ok=True)
dice = random.Random(1642)

COMMON = """le la les de des du un une et à en pour dans sur avec par est sont ne pas qui que
the of and to in is that for on with as was are be this from by at or an it not have
commande livraison client facture colis rue avenue entrepôt magasin restaurant café poutine
prix total taxes reçu heure jour semaine demain hier matin soir nouveau grande petite ouvert
order shipped customer warehouse street coffee price total receipt morning evening open closed
fleuve pont montagne hiver neige été quartier marché école bibliothèque université musée""".split()
CITIES = ["Montréal", "Québec", "Laval", "Gatineau", "Longueuil", "Sherbrooke", "Lévis"]
SYLLABLES = """ba be bi bo bu ca ce ci co cu da de di do du fa fe fi fo ga go gra gri la le li lo lu
ma me mi mo mu na ne ni no pa pe pi po pu ra re ri ro ru sa se si so su ta te ti to tu va ve vi vo
bra bri cha che chi cho cla cre dra fra gne pla pra pre tra tre tri vra""".split()

words = set()
while len(words) < 5000:
    words.add("".join(dice.choice(SYLLABLES) for _ in range(dice.randint(3, 5))))
words = sorted(words)
dice.shuffle(words)

weights = [1 / (i + 3) for i in range(len(COMMON))]


def sentence():
    n = dice.randint(6, 18)
    parts = dice.choices(COMMON, weights, k=n)
    for i in range(n):
        r = dice.random()
        if r < 0.01:
            parts[i] = dice.choice(words)
        elif r < 0.02:
            parts[i] = dice.choice(CITIES)
        elif r < 0.05:
            parts[i] = str(dice.randint(1, 99999))
        elif r < 0.10:
            # A word that's in no list.
            parts[i] = "".join(dice.choice(SYLLABLES) for _ in range(dice.randint(2, 4)))
    text = " ".join(parts)
    return text[0].upper() + text[1:] + dice.choice([". ", ". ", ", ", " ; ", ".\n"])


def write(name, text):
    with open(os.path.join(out, name), "w", encoding="utf-8", newline="") as f:
        f.write(text)


pieces, size = [], 0
while size < 10_000_000:
    s = sentence()
    # Once in about 100 KB.
    if dice.random() < 0.0008:
        s += "Trois-Rivières. "
    pieces.append(s)
    size += len(s.encode())
write("text.txt", "".join(pieces))
write("words.txt", "\n".join(words) + "\n")
write("few.txt", "\n".join(["Rimouski", "Shawinigan", "Trois-Rivières", "Drummondville", "Baie-Comeau"]) + "\n")
write("hundred.txt", "\n".join(words[:100]) + "\n")
comments = []
for _ in range(1000):
    c = ""
    while len(c) < 200:
        c += sentence().replace("\n", " ")
    comments.append(c.strip())
write("comments.txt", "\n".join(comments) + "\n")
write("hostile.txt", "a" * 1_000_000)
