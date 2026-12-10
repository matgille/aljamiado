"""Tests du translittérateur à règles : les exemples donnés dans la page
Wikipédia https://en.wikipedia.org/wiki/Aljamiado (table des séquences de
voyelles). Ordre exact des codepoints relevé sur la page.

Lancer depuis la racine du dépôt :  python tests/test_wikipedia_rules.py
"""

import os
import sys
import unicodedata

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

import transliterate

RULES = transliterate.load_rules(os.path.join(os.path.dirname(__file__), "..", "dicts", "wikipedia_rules.json"))

FATHA, KASRA, DAMMA, SUKUN, SHADDA = "َ", "ِ", "ُ", "ْ", "ّ"
ALIF = "ا"

EXAMPLES = {
	"criatura": "كرِيَتُرَ",
	"xavier": "ش" + FATHA + SHADDA + "بِيَارْ",
	"dios": "دِيُشْ",
	"cuales": "كُوَلَاشْ",
	"pueder": "ب" + DAMMA + SHADDA + "وَاذَارْ",
	"ruido": "رُ" + ALIF + KASRA + "ذُ",
	"aunque": ALIF + FATHA + ALIF + DAMMA + "نْكَا",
	"realidad": "ر" + FATHA + ALIF + ALIF + FATHA + "لِذَذْ",
}


def normalize(s):
	return unicodedata.normalize("NFC", s)


def test_latin_to_aljamiado():
	for latin, expected in EXAMPLES.items():
		got = normalize(transliterate.to_aljamiado(latin, RULES))
		assert got == normalize(expected), f"{latin!r}: attendu {expected!r} ({[hex(ord(c)) for c in expected]}), obtenu {got!r} ({[hex(ord(c)) for c in got]})"


def test_roundtrip_structure():
	back = transliterate.to_latin(transliterate.to_aljamiado("dios", RULES), RULES)
	assert "d" in back and "s" in back


if __name__ == "__main__":
	test_latin_to_aljamiado()
	test_roundtrip_structure()
	print("Tous les tests passent.")
