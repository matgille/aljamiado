#!/usr/bin/env python3
"""Translittération de corpus par règles, fondée uniquement sur la page Wikipédia
https://en.wikipedia.org/wiki/Aljamiado (règles codées en dur dans
dicts/wikipedia_rules.json).

Usage :
    python transliterate.py --to-aljamia corpus.txt            # fichier latin -> aljamiado
    python transliterate.py --to-aljamia "phrase en latin"      # phrase directe -> aljamiado
    python transliterate.py --to-latin corpus.txt               # fichier aljamiado -> latin (approché)
    python transliterate.py --to-latin "phrase en aljamiado"    # phrase directe -> latin
"""

import argparse
import json
import os
import re
import sys
import unicodedata

RULES_PATH = "dicts/wikipedia_rules.json"

FATHA = "َ"
KASRA = "ِ"
DAMMA = "ُ"
SUKUN = "ْ"
SHADDA = "ّ"
ALIF = "ا"
HAMZA = "ء"

VOWELS = "aeiou"
ACCENTS = {"á": "a", "é": "e", "í": "i", "ó": "o", "ú": "u", "ü": "u"}

CONSONANTS = re.compile(r"[\u0621-\u063A\u0641-\u064A\u06A2\u06A7]")
COMBINING = re.compile(r"[\u064B-\u0652\u0670]")


def load_rules(path=RULES_PATH):
	with open(path, encoding="utf-8") as f:
		return json.load(f)


def normalize_latin(text):
	text = text.lower()
	for accented, base in ACCENTS.items():
		text = text.replace(accented, base)
	return text


def to_aljamiado_word(word, rules):
	consonants = sorted(rules["consonants"], key=lambda r: -len(r["latin"]))
	sequences = sorted(rules["vowel_sequences"], key=lambda r: -len(r["latin"]))
	mid = rules["vowels_mid_word"]
	initial = rules["vowels_word_initial"]
	out = []
	i, n = 0, len(word)
	while i < n:
		ch = word[i]
		if ch in VOWELS:
			seq = next((s for s in sequences if word.startswith(s["latin"], i)), None)
			if seq and i == 0:
				carrier = (HAMZA + ALIF) if ch == "e" else ALIF
				out.append(carrier + seq["aljamiado"])
				i += len(seq["latin"])
				continue
			if seq:
				out.append(seq["aljamiado"])
				i += len(seq["latin"])
				continue
			if i == 0:
				out.append(initial[ch])
			else:
				out.append(mid[ch])
			i += 1
			continue
		rule = next((r for r in consonants if word.startswith(r["latin"], i)), None)
		if rule is None:
			i += 1
			continue
		latin = rule["latin"]
		if latin == "d":
			prev = word[i - 1] if i > 0 else ""
			out.append("د" if i == 0 or prev in "mnl" else "ذ")
		elif latin == "g":
			out.append(rule["aljamiado"])
		elif latin == "gu" and i + 2 < n and word[i + 2] in "ei":
			out.append("غ")
		elif latin == "qu" and i + 2 < n and word[i + 2] in "aou":
			out.append("ك" + DAMMA + "و")
		elif latin == "x" and i + 1 < n and word[i + 1] not in VOWELS:
			out.append("ك" + SUKUN + "س")
		else:
			out.append(rule["aljamiado"])
		i += len(latin)
	result = "".join(out)
	if rules["final_sukun"]["enabled"]:
		result = add_sukun(result)
	# dans les exemples de la page, la voyelle précède le shadda (بُّ, شَّ)
	result = re.sub(SHADDA + "([" + FATHA + KASRA + DAMMA + "])", r"\1" + SHADDA, result)
	return result


def add_sukun(word):
	chars = list(word)
	result = []
	for idx, c in enumerate(chars):
		result.append(c)
		if CONSONANTS.match(c) and c not in (ALIF, HAMZA) and idx > 0:
			nxt = chars[idx + 1] if idx + 1 < len(chars) else None
			if nxt is None or (CONSONANTS.match(nxt) and nxt != ALIF):
				if nxt is None or not COMBINING.match(nxt):
					result.append(SUKUN)
	return "".join(result)


def to_aljamiado(text, rules):
	text = normalize_latin(text)
	return re.sub(r"[a-zñç]+", lambda m: to_aljamiado_word(m.group(0), rules), text)


def to_latin(text, rules):
	rev = rules["reverse"]
	letter_map = sorted(rev["letter_map"].items(), key=lambda kv: -len(kv[0]))
	for src, dst in letter_map:
		text = text.replace(src, dst)
	for src, dst in sorted(rev["diacritic_map"].items(), key=lambda kv: -len(kv[0])):
		text = text.replace(src, dst)
	return text


def main():
	parser = argparse.ArgumentParser(description="Translittération aljamiado par règles (source : page Wikipédia Aljamiado)")
	group = parser.add_mutually_exclusive_group(required=True)
	group.add_argument("--to-aljamia", metavar="ENTREE", help="convertit en aljamiado : chemin d'un fichier corpus, ou directement une phrase entre guillemets")
	group.add_argument("--to-latin", metavar="ENTREE", help="convertit en latin (approché) : chemin d'un fichier corpus, ou directement une phrase en aljamiado entre guillemets")
	parser.add_argument("--rules", default=RULES_PATH, help="chemin du fichier de règles JSON")
	parser.add_argument("-o", "--output", help="fichier de sortie (stdout par défaut)")
	args = parser.parse_args()

	rules = load_rules(args.rules)
	entree = args.to_aljamia or args.to_latin
	if os.path.isfile(entree):
		with open(entree, encoding="utf-8") as f:
			corpus = f.read()
	else:
		corpus = entree
	result = to_aljamiado(corpus, rules) if args.to_aljamia else to_latin(corpus, rules)
	if args.output:
		with open(args.output, "w", encoding="utf-8") as f:
			f.write(result)
	else:
		sys.stdout.write(result)


if __name__ == "__main__":
	main()
