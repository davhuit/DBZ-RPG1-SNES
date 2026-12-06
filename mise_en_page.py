#!/usr/bin/env python3
"""mise_en_page.py - Redecoupe les lignes d'un script de dialogues pour remplir les cadres en pixels (VWF).

Usage : py mise_en_page.py script/dialogues_fr.txt table_fr.tbl [--essai] [--sortie FICHIER]
  --essai  : n'ecrit rien, affiche seulement ce qui changerait.
  --sortie : ecrit le resultat ailleurs (par defaut : le script lui-meme est remplace).

Pour chaque page (texte entre deux [Pause]) : les mots sont remis bout a bout et recoupes au plus large, avec
les memes regles que check.py (largeurs VWF, une lettre commence avant le pixel 160, la derniere ligne de la
page finit avant le pixel 160 pour la fleche ; [Carte]/[Ennemi] = 8 lettres, [Valeur] = 4 chiffres).
Les [Pause], le nom du locuteur et l'ordre des mots ne changent jamais ; une ponctuation precedee d'une espace
(! ? : ; ») reste collee au mot d'avant.
Pages laissees telles quelles : menus a choix ([FD]), lignes qui commencent par un espace (alignement),
ligne qui finit par un tiret (mot coupe), page qui aurait plus de lignes qu'avant.
"""
import argparse
import sys

import check
from tbl import Table

LIMITE = 160


def tient(tbl, larg, ligne, derniere):
    debut, fin = check.largeur_px(tbl, ligne, larg)
    return debut < LIMITE and (not derniere or fin < LIMITE)


def recouper(tbl, larg, mots):
    lignes = [[]]                                  # chaque ligne = liste de mots
    for m in mots:
        if not lignes[-1] or tient(tbl, larg, " ".join(lignes[-1] + [m]), False):
            lignes[-1].append(m)
        else:
            lignes.append([m])
    while not tient(tbl, larg, " ".join(lignes[-1]), True) and len(lignes[-1]) > 1:   # place pour la fleche
        lignes.append([lignes[-1].pop()])
        if len(lignes) >= 2 and lignes[-2] == []:
            break
    # la fleche : si la derniere ligne deborde, on renvoie ses derniers mots sur une nouvelle ligne
    return [" ".join(l) for l in lignes if l]


def main():
    ap = argparse.ArgumentParser(description="Redécoupe les lignes en pixels (VWF).")
    ap.add_argument("script")
    ap.add_argument("tbl")
    ap.add_argument("--essai", action="store_true", help="affiche les changements sans rien écrire")
    ap.add_argument("--sortie", help="fichier de sortie (défaut : le script lui-même)")
    a = ap.parse_args()

    tbl = Table(a.tbl)
    larg = check.largeurs_vwf()
    if larg is None:
        sys.exit("Police introuvable (font_decompresse_fr_v2.bin) : impossible de mesurer en pixels.")
    pause = tbl.dec.get(b"\xfe\xff", "[Pause]")
    tags = sorted((d for b, d in tbl.dec.items() if len(b) == 2 and b[0] == 0xF4), key=len, reverse=True)

    brut = open(a.script, "rb").read().decode("utf-8")
    crlf = "\r\n" in brut
    lignes_fichier = brut.replace("\r\n", "\n").split("\n")
    out, bloc, entete = [], None, None
    pages_vues = pages_changees = lignes_avant = lignes_apres = 0
    suite_precedente = False
    for ligne in lignes_fichier:
        if bloc is None:
            out.append(ligne)
            if ligne.startswith("@M"):
                bloc, entete = [], ligne
            continue
        if ligne != "@@":
            bloc.append(ligne)
            continue
        texte = "\n".join(bloc)
        morceaux = texte.split(pause)
        for k, page in enumerate(morceaux):
            tag = next((t for t in tags if page.startswith(t)), "")
            corps = page[len(tag):]
            if corps.strip("\n") == "":
                continue
            pages_vues += 1
            vieilles = corps.split("\n")
            if ("[FD]" in corps or any(l.startswith(" ") for l in vieilles)
                    or any(l.endswith("-") for l in vieilles[:-1]) or "" in vieilles):
                continue
            mots = []
            for m in corps.replace("\n", " ").split(" "):
                if mots and m and m[0] in "!?:;»":       # ponctuation precedee d'une espace : jamais seule
                    mots[-1] += " " + m
                else:
                    mots.append(m)
            nouvelles = recouper(tbl, larg, mots)
            maxi = 4 if (k == 0 and suite_precedente) else 5
            if len(nouvelles) > len(vieilles) or len(nouvelles) > maxi or nouvelles == vieilles:
                continue
            pages_changees += 1
            lignes_avant += len(vieilles)
            lignes_apres += len(nouvelles)
            morceaux[k] = tag + "\n".join(nouvelles)
            if a.essai:
                print(f"{entete.split()[0]} page {k + 1} :")
                print("   avant : " + " / ".join(vieilles))
                print("   après : " + " / ".join(nouvelles))
        out.extend(pause.join(morceaux).split("\n"))
        out.append("@@")
        suite_precedente = "suite" in entete.split()
        bloc = None

    print(f"{pages_changees} pages recoupées sur {pages_vues} ; {lignes_avant} lignes -> {lignes_apres} "
          f"({lignes_avant - lignes_apres} lignes de moins).")
    if a.essai:
        return
    texte = "\n".join(out)
    open(a.sortie or a.script, "wb").write((texte.replace("\n", "\r\n") if crlf else texte).encode("utf-8"))
    print("Écrit :", a.sortie or a.script)


if __name__ == "__main__":
    main()
