#!/usr/bin/env python3
"""test_largeur.py - Fabrique une ROM pour mesurer la largeur reelle d'une ligne de dialogue.

Usage : py test_largeur.py [ROM.sfc] [TABLE.tbl] [script/dialogues_jap.txt]
Par defaut : DBZ-RPG1-JAP.sfc, ma_table.tbl, script/dialogues_jap.txt.
Necessite build.py, tbl.py, extract_dialogues.py et check.py dans le meme dossier.

Le premier message du jeu (pointeur 000) est remplace par une page de 5 lignes de 20, 21, 22, 23 et 24
glyphes, ecrites avec la meme suite de kana. Sortie : out/DBZ-test-largeur.sfc (cadre elargi).
Lancer la ROM, lire le dernier caractere visible de chaque ligne.
"""
import os
import subprocess
import sys

from extract_dialogues import parse_script
from tbl import Table

RULER = "あいうえおかきくけこさしすせそたちつてとなにぬね"      # 24 glyphes
WIDTHS = [20, 21, 22, 23, 24]


def main():
    rom = sys.argv[1] if len(sys.argv) > 1 else "DBZ-RPG1-JAP.sfc"
    tbl_path = sys.argv[2] if len(sys.argv) > 2 else "ma_table.tbl"
    jap = sys.argv[3] if len(sys.argv) > 3 else os.path.join("script", "dialogues_jap.txt")
    tbl = Table(tbl_path)
    msgs = parse_script(jap)

    # etiquette de locuteur du message qui porte le pointeur 000 (F4 xx : portrait)
    tags = sorted((d for b, d in tbl.dec.items() if len(b) == 2 and b[0] == 0xF4), key=len, reverse=True)
    target = next(i for i, m in enumerate(msgs) if 0 in m[1])
    old_text = msgs[target][2]
    tag = next((t for t in tags if old_text.startswith(t)), "")

    body = "\n".join(RULER[:w] for w in WIDTHS)
    new_text = tag + body
    try:
        tbl.encode(new_text)
    except ValueError as e:
        print(f"Les kana de test ne sont pas tous dans la table : {e}")
        sys.exit(1)

    os.makedirs("script", exist_ok=True)
    path = os.path.join("script", "test_largeur.txt")
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write("# Script de test de largeur (genere par test_largeur.py)\n\n")
        for k, (idx, ptrs, text, term) in enumerate(msgs):
            flag = "" if term else " suite"
            f.write(f"@M{idx:03d} 0x00000 ptr={','.join(f'{p:03d}' for p in ptrs)}{flag}\n")
            f.write((new_text if k == target else text) + "\n@@\n\n")
    print(f"Ecrit : {path} (message M{msgs[target][0]:03d} remplace, locuteur : {tag!r})")

    out = os.path.join("out", "DBZ-test-largeur.sfc")
    cmd = [sys.executable, "build.py", rom, tbl_path, path, "--skip-check", "-o", out]
    if subprocess.run(cmd).returncode != 0:
        print(f"Echec de la construction de {out}.")
        sys.exit(1)

    print("\nDernier caractere attendu par ligne si tout tient :")
    for w in WIDTHS:
        print(f"  ligne de {w} glyphes : se termine par {RULER[w - 1]}")


if __name__ == "__main__":
    main()
