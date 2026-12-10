#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
normalise_ramiste.py — Normalisation « ramiste » de l'espagnol ancien (XVe–XVIIe s.)
===================================================================================

Distingue i/j et u/v selon leur valeur phonétique, SANS dictionnaire :

  • u = voyelle /u/, v = consonne /b/ (b et v sont confondus en espagnol,
    la distinction est donc de nature contextuelle, pas étymologique) ;
  • i = voyelle /i/ ou yod /j/, j = la fricative /ʒ/ puis /x/
    (convention ramiste et moderne : la yod s'écrit i — siempre, tiene,
    gracia — seule la fricative s'écrit j : muger, Juan, Jesús).

Principes (heuristiques contextuelles, par position dans le mot) :

  u / v
    - après g, q, h, j : toujours vocalique (güeso, quando, huelo, Juana) ;
    - en fin de mot ou devant consonne : vocalique (causa, aula, liuro) ;
    - en tête du mot : consonne devant voyelle (uerso → verso, venir),
      voyelle devant consonne (vna → una, vsar → usar) ;
    - entre deux voyelles : consonne (cauallo → cavallo, leuar → levar,
      auentura → aventura, auia → avia) ;
    - après consonne :
        • l/r après voyelle → consonne (sirue → sirve, silua → silva,
          seruir → servir, soluer → solver) ;
        • l/r en tête ou après consonne → voyelle
          (ruido, prueua, trueno, cruel, llueue, recluir) ;
        • devant e/i → voyelle (fue, puedo, nueuo, cuidar, juizio, suiça) ;
        • sinon → consonne (serua → serva, seruo → servo) ;
    - liste de protection : latinismes où u est voyelle après consonne
      devant voyelle (continuo, espiritual, visual, mutuo…), intacts.
  i / j
    - j garde toujours sa valeur consonantique ;
    - i en tête de mot devant voyelle → j (Iuan → Juan, Iesus → Jesus,
      Iunto → Junto), sauf petits mots en yod- : io, ia, ierba, ielmo…
      (= yo, ya, yerba, yelmo…), qui restent en i (ajoutez « yerba » à la
      main si votre convention introduit le y) ;
    - i ailleurs (voyelle ou yod) reste i : pieça, gracia, tenia, peior,
      traia… ;
    - graphies anciennes corrigées par préfixe : muier → mujer.
  Divers
    - chiffres romains (XV, xiij, v, III…) : jamais touchés ;
    - la casse est préservée ; textes supposés sans accents ;
    - le script est idempotent : normaliser un texte déjà normalisé
      ne le modifie plus.

Limites assumées (ambiguïté irréductible sans lexique, ordre de ~1-2 % des
mots) : latinismes rares non listés dans UV_PROTEGER ; graphies du type
« liura » (= libra) ; « ierba/ielmo » laissés en i. Les trois listes en
tête de fichier (Y_MOTS, UV_PROTEGER, PREFIXES_FIXES) sont prévues pour
être complétées au fil de vos textes : c'est un correctif de quelques
mots, pas un dictionnaire.

Usage :
    python normalise_ramiste.py entree.txt -o sortie.txt
    cat entree.txt | python normalise_ramiste.py > sortie.txt
    python normalise_ramiste.py --selftest        # tests internes
    python normalise_ramiste.py -v entree.txt -o sortie.txt   # + statistiques
"""

from __future__ import annotations

import argparse
import re
import sys

# ---------------------------------------------------------------------------
# Listes éditables (à compléter selon vos textes)
# ---------------------------------------------------------------------------

VOYELLES = set("aeiouü")      # textes sans accents ; ü conservé au cas où

# i- initial en yod (yo, ya, yerba, yelmo, yugo…) : l'initiale reste i.
Y_MOTS = {
    "io", "ios", "ia", "ias",
    "ierba", "ierbas", "ierva", "iervas", "ierro", "ierros",
    "ielmo", "ielmos", "iermo", "ierma", "ierno", "iernos",
    "iegua", "ieguas", "iugo", "iugos", "iunque", "iunques",
    "iema", "iemas", "ieso", "iel",
    "iacer", "iaces", "iace", "iacen", "iacia",
}

# Mots où u est voyelle juste après une consonne, devant une voyelle
# (continuar, situar, graduar, espiritual, mutuo, viuda-viuida…).
UV_PROTEGER = re.compile(
    r"^(continu|insinu|persua|situa|gradua|estatua|fluctua|"
    r"individu|vacu|exigu|promiscu|usua|actua|efectua|visua|casua|"
    r"sexua|ritua|mutu|manua|anua|habitua|eventua|perpetua|puntu|"
    r"espiritua|spiritua|viui)"
)

# Graphies anciennes à corriger (remplacement de préfixe, même longueur).
PREFIXES_FIXES = {
    "muier": "mujer",   # seul i→j : conforme à la règle i/j
}

ROMAIN = re.compile(r"[IVXLCDMivxlcdm]+")
MOT = re.compile(r"[^\W\d_]+")

# ---------------------------------------------------------------------------
# Cœur algorithmique
# ---------------------------------------------------------------------------


def _valeur_uv(bas: str, i: int) -> str:
    """Valeur phonétique (u ou v) de la lettre u/v en position i, mot en minuscules."""
    precedent = bas[i - 1] if i else ""
    suivant = bas[i + 1] if i + 1 < len(bas) else ""
    avant = bas[i - 2] if i >= 2 else ""

    if precedent in ("g", "q", "h", "j"):          # quando, güeso, huelo, Juana
        return "u"
    if suivant == "" or suivant not in VOYELLES:    # fin de mot / devant consonne
        return "u"                                  # causa, aula, quando, liuro
    if precedent == "":                            # tête du mot devant voyelle
        return "v"                                 # uerso → verso (vna déjà géré)
    if precedent in VOYELLES:                      # entre deux voyelles
        return "v"                                 # cauallo → cavallo, leuar → levar
    # Ici : précédé d'une consonne (ni g/q/h/j), suivi d'une voyelle.
    if precedent in ("l", "r"):
        if avant == "" or avant not in VOYELLES:    # ruido, prueua, trueno, llueue
            return "u"
        return "v"                                 # sirue → sirve, silua → silva
    if suivant in ("e", "i"):             # fue, puedo, nueuo, cuidar
        return "u"
    return "v"                                     # serua → serva, seruo → servo


def normaliser_mot(mot: str) -> str:
    """Normalise un seul mot (lettres uniquement), en préservant la casse."""
    mot = mot.replace("&", "y").replace("⅋", "e")
    if ROMAIN.fullmatch(mot):                      # chiffres romains : intact
        return mot
    bas = mot.lower()
    for ancien, neuf in PREFIXES_FIXES.items():     # muier → mujer
        if bas.startswith(ancien):
            bas = neuf + bas[len(ancien):]
            break
    yod_initial = bas in Y_MOTS
    # D'abord l'initiale i → j (Iuan → Juan) : la décision pour u/v doit
    # se faire sur le contexte déjà corrigé (le u de « Juan » suit un j,
    # donc il reste voyelle).
    if (not yod_initial and len(bas) > 1
            and bas[0] == "i" and bas[1] in VOYELLES):
        bas = "j" + bas[1:]
    proteger_uv = bool(UV_PROTEGER.match(bas))
    sortie = list(bas)
    for i, car in enumerate(bas):
        if car == "i" or car == "j":
            continue                                # j = toujours consonne ;
                                                   # i voyelle/yod : inchangé
        if car in ("u", "v") and not proteger_uv:
            sortie[i] = _valeur_uv(bas, i)
    return "".join(
        s.upper() if o.isupper() else s
        for s, o in zip("".join(sortie), mot)
    )


def normaliser_texte(texte: str) -> str:
    """Normalise tout un texte, sans toucher à la ponctuation ni aux espaces."""
    return MOT.sub(lambda m: normaliser_mot(m.group(0)), texte)


# ---------------------------------------------------------------------------
# Tests internes
# ---------------------------------------------------------------------------

TESTS = {
    # --- i / j ---------------------------------------------------------
    "Iuan": "Juan", "Iesus": "Jesus", "Iuntos": "Juntos", "Iudio": "Judio",
    "Ioseph": "Joseph", "Ierusalen": "Jerusalen", "Iesu": "Jesu",
    "iuizio": "juizio", "uiolencia": "violencia",
    "Io": "Io", "ia": "ia", "ierba": "ierba", "ielmo": "ielmo", "iugo": "iugo",
    "Iñigo": "Iñigo", "Iglesia": "Iglesia",
    "muier": "mujer", "muieres": "mujeres",
    "muger": "muger", "dixo": "dixo",
    "traia": "traia", "peior": "peior", "pieça": "pieça", "gracia": "gracia",
    "tenia": "tenia", "Maria": "Maria", "veia": "veia", "caida": "caida",
    # --- u / v : vocalique ----------------------------------------------
    "vna": "una", "vn": "un", "vsar": "usar", "usar": "usar",
    "causa": "causa", "aula": "aula", "aura": "aura",
    "quando": "quando", "guarda": "guarda", "agua": "agua", "güeso": "güeso",
    "fue": "fue", "puedo": "puedo", "suelo": "suelo", "nueuo": "nuevo",
    "abuelo": "abuelo", "juego": "juego", "bueno": "bueno", "vuestra": "vuestra",
    "ruido": "ruido", "instruir": "instruir", "recluir": "recluir",
    "prueua": "prueva", "trueno": "trueno", "cruel": "cruel",
    "llueue": "llueve", "cuidar": "cuidar", "juizio": "juizio",
    "suiça": "suiça", "fui": "fui", "huir": "huir", "mui": "mui",
    "continuo": "continuo", "espiritual": "espiritual", "visual": "visual",
    "viuida": "viuida", "uiuda": "viuda", "cuydado": "cuydado",
    "nieue": "nieve", "Iueues": "Jueves", "nieve": "nieve",
    # --- u / v : consonantique --------------------------------------------
    "uerso": "verso", "cauallo": "cavallo", "auentura": "aventura",
    "leuar": "levar", "leuo": "levo", "leuaua": "levava",
    "auia": "avia", "auer": "aver", "auisos": "avisos", "nauios": "navios",
    "seruir": "servir", "serue": "serve", "sirue": "sirve",
    "silua": "silva", "siluo": "silvo", "soluer": "solver", "voluer": "volver",
    "escreue": "escreve", "biuir": "bivir", "deuir": "devir",
    "serua": "serva", "seruo": "servo", "actiuo": "activo",
    "priuilegio": "privilegio", "uiuo": "vivo", "dauid": "david",
    "cavallo": "cavallo", "servir": "servir",  # idempotence
    # --- divers ---------------------------------------------------------
    "XV": "XV", "xiij": "xiij", "VNA": "UNA", "VN": "UN", "III": "III",
}


def _auto_test() -> int:
    echecs = 0
    for entree, attendu in TESTS.items():
        obtenu = normaliser_mot(entree)
        if obtenu != attendu:
            echecs += 1
            print(f"ÉCHEC : {entree!r} → {obtenu!r} (attendu : {attendu!r})")
        # idempotence
        deux = normaliser_mot(obtenu)
        if deux != obtenu:
            echecs += 1
            print(f"NON-IDEMPOTENT : {entree!r} → {obtenu!r} → {deux!r}")
    phrase = ("El vno y el otro se leuanto y dixo: Io no he visto "
              "vna muger tan hermosa en toda mi uida, y Iuan mando "
              "que le traxesen su cauallo.")
    attendu = ("El uno y el otro se levanto y dixo: Io no he visto "
               "una muger tan hermosa en toda mi vida, y Juan mando "
               "que le traxesen su cavallo.")
    if normaliser_texte(phrase) != attendu:
        echecs += 1
        print("ÉCHEC : phrase de démonstration.")
        print("  obtenu   :", normaliser_texte(phrase))
    if echecs == 0:
        print(f"OK — {len(TESTS)} tests unitaires + phrase + idempotence.")
    return echecs


# ---------------------------------------------------------------------------
# Interface en ligne de commande
# ---------------------------------------------------------------------------


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(
        description="Normalisation ramiste i/j et u/v (espagnol ancien).")
    ap.add_argument("fichier", nargs="?",
                    help="fichier d'entrée (défaut : entrée standard)")
    ap.add_argument("-o", "--sortie",
                    help="fichier de sortie (défaut : sortie standard)")
    ap.add_argument("--selftest", action="store_true",
                    help="exécuter les tests internes et sortir")
    ap.add_argument("-v", "--verbeux", action="store_true",
                    help="afficher des statistiques sur l'erreur standard")
    args = ap.parse_args(argv)

    if args.selftest:
        return 1 if _auto_test() else 0

    if args.fichier:
        with open(args.fichier, encoding="utf-8") as f:
            texte = f.read()
    else:
        texte = sys.stdin.read()

    resultat = normaliser_texte(texte)

    if args.verbeux:
        avant = MOT.findall(texte)
        apres = MOT.findall(resultat)
        modifies = sum(1 for a, b in zip(avant, apres) if a != b)
        print(
            f"{len(avant)} mots ; {modifies} normalisés "
            f"({100 * modifies / max(len(avant), 1):.1f} %).",
            file=sys.stderr)

    if args.sortie:
        with open(args.sortie, "w", encoding="utf-8") as f:
            f.write(resultat)
    else:
        sys.stdout.write(resultat)
    return 0


if __name__ == "__main__":
    sys.exit(main())