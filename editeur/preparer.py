#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""preparer.py - Prepare les donnees de l'editeur visuel (editeur.html).

Usage (depuis le dossier du projet ou depuis editeur\\) :  py editeur\\preparer.py

Lit dans le dossier du projet : font_decompresse_fr_v2.bin (police FR), blocs\\largeurs_vwf.txt (via vwf.py),
table_fr.tbl, bloc2.py (CADRES2, MANUELS) et check.py (codes de longueur variable).
Ecrit editeur\\donnees.js, charge par editeur.html. A relancer si la police, les largeurs, la table ou
les reglages de cadres du bloc 2 changent.

Les fonds de boites (editeur\\fonds\\*.png) et les portraits (editeur\\portraits.png / .json) sont des
captures de l'emulateur (8/12/2026) : ils ne sont pas regeneres ici.
"""
import base64
import json
import os
import sys
import time

ICI = os.path.dirname(os.path.abspath(__file__))
PROJET = os.path.dirname(ICI)
sys.path.insert(0, PROJET)
os.chdir(PROJET)

import vwf                     # noqa: E402
import bloc2                   # noqa: E402
import check                   # noqa: E402
from tbl import Table          # noqa: E402

POLICE = "font_decompresse_fr_v2.bin"
# Palette BG3 n° 1 (CGRAM, couleurs du texte des cadres) : 0 = transparent, 1 = fond beige, 2 = vert, 3 = bleu nuit
PALETTE_BGR555 = [0x4786, 0x67BF, 0x12E2, 0x1800]
# Codes dont le dessin n'est pas la tuile du meme numero (routine des icones $01:D097, symbole [Z] du code FC)
TUILES_SPECIALES = {0xC8: 0x10C, 0xC9: 0x10D, 0xCA: 0x10E, 0xCB: 0x150, 0xCC: 0x151, 0xFC: 0x132}


def couleur(c):
    """BGR555 -> RVB 8 bits (comme l'emulateur : v << 3 | v >> 2)."""
    r, g, b = c & 31, (c >> 5) & 31, (c >> 10) & 31
    return [(v << 3) | (v >> 2) for v in (r, g, b)]


def main():
    police = open(POLICE, "rb").read()
    larg = vwf.calculer_largeurs(police, vwf.lire_reglages(os.path.join("blocs", "largeurs_vwf.txt")))
    tbl = Table("table_fr.tbl")
    donnees = {
        "genere": time.strftime("%d/%m/%Y %H:%M"),
        "police": base64.b64encode(police).decode("ascii"),
        "largeurs": larg,
        "table": [[b.hex().upper(), t] for b, t in tbl.dec.items()],
        "variables": {"%02X" % k: v for k, v in check.VARIABLES.items()},
        "tuiles_speciales": {"%02X" % k: v for k, v in TUILES_SPECIALES.items()},
        "palette": [couleur(c) for c in PALETTE_BGR555],
        "cadres2": [list(c) for c in bloc2.CADRES2],
        "manuels": sorted(bloc2.MANUELS),
        "limite_octets_bloc1": 32036,
        "limite_octets_bloc2": 0x8000 - 2 * bloc2.N2,
    }
    sortie = os.path.join(ICI, "donnees.js")
    with open(sortie, "w", encoding="utf-8") as f:
        f.write("// Genere par preparer.py le " + donnees["genere"] + " : ne pas modifier a la main.\n")
        f.write("window.DONNEES = " + json.dumps(donnees, ensure_ascii=False) + ";\n")
    print("Écrit :", sortie, f"({len(tbl.dec)} codes, police {len(police)} octets)")


if __name__ == "__main__":
    main()
