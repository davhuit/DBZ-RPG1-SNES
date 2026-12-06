#!/usr/bin/env python3
"""check.py - Verifie un script de dialogues AVANT de construire la ROM (lecture seule).

Usage : py check.py script/dialogues_fr.txt table_fr.tbl [--ref script/dialogues_jap.txt]
                    [--width 21] [--lines 5] [--max-bytes 32036] [--show 40]
                    [--jap-table ma_table.tbl] [--font font_decompresse_fr_v2.bin] [--sans-vwf]

Necessite tbl.py et extract_dialogues.py dans le meme dossier. Code de retour 1 s'il y a des erreurs.
Avec --ref et --jap-table, les messages encore identiques au japonais sont encodes avec la table japonaise
(et leur mise en page n'est pas verifiee) : un script partiellement traduit passe le controle.

ERREURS (bloquantes) :
  structure : chaque pointeur 000-365 exactement une fois, blocs @M dans l'ordre, un message 'suite'
              toujours suivi du message d'indice +1 et finissant par [Pause] + retour a la ligne ;
              avec --ref : memes indices, memes pointeurs, memes marques 'suite' que le japonais.
  octets    : caractere absent de la table ; lecture du texte encode comme le jeu (gauche->droite) :
              FF FF lu avant la fin (ligne vide, ou retour a la ligne juste avant la fin), FE isole.
  mise en page : largeur des lignes EN PIXELS (VWF, voir largeur_px), page de plus de --lines lignes,
              retour a la ligne juste apres le nom du locuteur (il est deja implicite dans le code F4 xx).
              Avec --sans-vwf : ancien controle, ligne de plus de --width glyphes (un code = 1 glyphe).
  place     : avec --max-bytes, taille totale des textes (terminateurs compris) au-dessus de la limite.
Limites par defaut : 21 cases x 5 lignes (cadre elargi par build.py, confirme en jeu par test_largeur.py).

LARGEUR EN PIXELS (VWF, vwf.py) : la ligne commence a 1 pixel du bord ; chaque caractere avance de sa largeur
(blocs/largeurs_vwf.txt, espace = 4) ; un caractere sans largeur VWF (icone...) prend une case entiere alignee.
Deux regles du code VWF, sur 21 cases (168 pixels) :
  - chaque lettre ecrit sa case ET la suivante : une lettre doit donc COMMENCER avant le pixel 160 (case 20),
    sinon elle deborde sur le bord du cadre ;
  - la fleche de fin de page se met dans la case qui suit le texte : la derniere ligne d'une page (avant
    [Pause] ou la fin) doit FINIR avant le pixel 160.
Codes de longueur variable comptes au plus large : [Valeur] = 4 chiffres, [Carte] et [Ennemi] = 8 lettres.
"""
import argparse
import sys
from collections import Counter

from extract_dialogues import END, N, START, parse_script, untranslated
from tbl import ESC, TERM, Table

FONT_DEFAUT = "font_decompresse_fr_v2.bin"
VARIABLES = {0xF8: [0x88] * 4,        # [Valeur] : 4 chiffres (8 = chiffre le plus large)
             0xFA: [0x5C] * 8,        # [Ennemi] : 8 lettres (M = lettre la plus large)
             0xFB: [0x5C] * 8}        # [Carte]  : 8 lettres

ORIG_TEXT_BYTES = END - START + 1      # 20013 octets de textes (terminateurs compris) dans la ROM japonaise


def scan(data):
    """Lecture gauche->droite comme le jeu : F4 xx = 2 octets, FE FF = pause, FF FF = fin.

    Renvoie (position du premier FF FF ou None, [(position, probleme)]).
    """
    probs, i = [], 0
    while i < len(data):
        b = data[i]
        nxt = data[i + 1] if i + 1 < len(data) else None
        if b == 0xF4:
            if nxt is None:
                probs.append((i, "F4 en fin de message, sans octet de locuteur"))
            i += 2
        elif b == 0xFE:
            if nxt != 0xFF:
                probs.append((i, "FE isolé (pas suivi de FF) : la pause s'écrit [Pause]"))
            i += 2 if nxt == 0xFF else 1
        elif b == 0xFF and nxt == 0xFF:
            return i, probs
        else:
            i += 1
    return None, probs


def count_glyphs(tbl, line):
    """Nombre de glyphes d'une ligne : chaque entree de la table (ou [$XX]) compte pour 1."""
    n = i = 0
    while i < len(line):
        m = ESC.match(line, i)
        if m:
            i = m.end()
        else:
            for k in range(min(tbl.maxdisp, len(line) - i), 0, -1):
                if line[i:i + k] in tbl.enc:
                    i += k
                    break
            else:
                i += 1
        n += 1
    return n


def largeurs_vwf(font=FONT_DEFAUT):
    """Largeurs VWF de chaque code (comme vwf.py) ; None si la police est introuvable."""
    import os
    import vwf
    if not os.path.exists(font):
        return None
    return vwf.calculer_largeurs(open(font, "rb").read(), vwf.lire_reglages(os.path.join("blocs", "largeurs_vwf.txt")))


def largeur_px(tbl, line, larg):
    """Simule la VWF sur une ligne : renvoie (debut du dernier caractere, fin du texte) en pixels."""
    x, debut = 1, 1
    for b in tbl.encode(line):
        for c in VARIABLES.get(b, [b]):
            debut = x
            w = larg[c]
            if w:
                x += w
            else:                                   # case fixe : alignee sur la case suivante
                x = ((x + 7) // 8 + 1) * 8
    return debut, x - 1


def split_pages(tbl, text):
    """Decoupe sur [Pause] et retire le nom du locuteur (F4 xx) en tete de page."""
    pause = tbl.dec.get(b"\xfe\xff", "[Pause]")
    tags = sorted((d for b, d in tbl.dec.items() if len(b) == 2 and b[0] == 0xF4), key=len, reverse=True)
    pages = []
    for page in text.split(pause):
        tagged = False
        for t in tags:
            if page.startswith(t):
                page, tagged = page[len(t):], True
                break
        pages.append((page, tagged))
    return pages


def run_checks(msgs, tbl, ref=None, width=21, max_lines=5, max_bytes=None, jtbl=None, larg=None):
    """msgs / ref : listes (indice, pointeurs, texte, terminateur) telles que renvoyees par parse_script.
    larg : largeurs VWF (largeurs_vwf()) -> controle en pixels ; None -> controle en glyphes (sans VWF)."""
    err, info = [], []

    # ---------------------------------------------------------------- structure
    ids = [m[0] for m in msgs]
    if ids != sorted(set(ids)):
        err.append("Structure : blocs @M en double ou dans le désordre (le build suit l'ordre du fichier).")
    seen = Counter(p for m in msgs for p in m[1])
    bad = sorted(p for p in seen if not 0 <= p < N)
    missing = [p for p in range(N) if seen[p] == 0]
    multi = [p for p in range(N) if seen[p] > 1]
    if bad:
        err.append(f"Structure : pointeurs hors de 0-{N - 1} : {bad[:10]}")
    if missing:
        err.append(f"Structure : {len(missing)} pointeur(s) sans message : {missing[:12]}")
    if multi:
        err.append(f"Structure : {len(multi)} pointeur(s) utilise(s) plusieurs fois : {multi[:12]}")
    for k, m in enumerate(msgs):
        if not m[3] and (k + 1 >= len(msgs) or msgs[k + 1][0] != m[0] + 1):
            err.append(f"M{m[0]:03d} : message 'suite' qui doit être directement suivi de M{m[0] + 1:03d}.")

    refd = {}
    if ref is not None:
        refd = {m[0]: m for m in ref}
        if ids != [m[0] for m in ref]:
            err.append(f"Structure : les indices de messages diffèrent du japonais ({len(msgs)} contre {len(ref)}).")
        for idx, ptrs, text, term in msgs:
            r = refd.get(idx)
            if r is None:
                continue
            if sorted(ptrs) != sorted(r[1]):
                err.append(f"M{idx:03d} : pointeurs {ptrs} différents du japonais {r[1]}.")
            if term != r[3]:
                err.append(f"M{idx:03d} : marque 'suite' différente du japonais.")
        done = sum(1 for m in msgs if m[0] in refd and m[2] != refd[m[0]][2])
        info.append(f"Messages modifiés par rapport au japonais : {done} / {len(msgs)}")

    # ---------------------------------------------------------------- octets et mise en page
    total = 0
    jap = untranslated(msgs, ref) if jtbl is not None else set()
    if jap:
        info.append(f"Messages encore en japonais (table japonaise) : {len(jap)} / {len(msgs)}")
    for idx, ptrs, text, term in msgs:
        tag = f"M{idx:03d}"
        if text.strip("\n") == "":
            err.append(f"{tag} : message vide.")
            continue
        try:
            body = (jtbl if idx in jap else tbl).encode(text)
        except ValueError as e:
            err.append(f"{tag} : {e}")
            continue
        total += len(body) + (2 if term else 0)

        if term:
            first, probs = scan(body + TERM)
            if first is not None and first != len(body):
                if first == len(body) - 1:
                    err.append(f"{tag} : retour à la ligne juste avant la fin du message "
                               "(FF suivi de FF FF : le jeu lirait la fin trop tot).")
                else:
                    err.append(f"{tag} : FF FF lu à l'octet {first} sur {len(body)} : "
                               "ligne vide dans le message (deux retours à la ligne de suite).")
        else:
            first, probs = scan(body)
            if first is not None:
                err.append(f"{tag} : FF FF lu à l'octet {first} dans un message 'suite' : ligne vide ?")
            if not body.endswith(b"\xfe\xff\xff"):
                err.append(f"{tag} : un message 'suite' doit finir par [Pause] puis un retour à la ligne (FE FF FF).")
        for pos, msg in probs:
            err.append(f"{tag} : octet {pos} : {msg}")

        if idx in jap:
            continue                          # message japonais d'origine : mise en page non verifiee
        for n, (page, tagged) in enumerate(split_pages(tbl, text), 1):
            if page.strip("\n") == "":
                continue                      # fin d'un message 'suite' : [Pause] puis retour a la ligne
            if tagged and page.startswith("\n"):
                err.append(f"{tag} page {n} : retour à la ligne juste après le nom du locuteur "
                           "(déjà implicite dans le code).")
            lines = page.split("\n")
            if len(lines) > max_lines:
                err.append(f"{tag} page {n} : {len(lines)} lignes (maximum {max_lines}).")
            for j, line in enumerate(lines, 1):
                if larg is None:
                    w = count_glyphs(tbl, line)
                    if w > width:
                        err.append(f"{tag} page {n} ligne {j} : {w} glyphes (maximum {width}) : {line[:40]!r}")
                    continue
                try:
                    debut, fin = largeur_px(tbl, line, larg)
                except ValueError:
                    continue                  # caractere absent : deja signale plus haut
                limite = (width - 1) * 8      # 160 pour 21 cases
                if debut >= limite:
                    err.append(f"{tag} page {n} ligne {j} : {fin} pixels, la dernière lettre commence au pixel "
                               f"{debut} (doit commencer avant {limite}) : {line[:40]!r}")
                elif j == len(lines) and fin >= limite:
                    err.append(f"{tag} page {n} ligne {j} : {fin} pixels, dernière ligne de la page : pas de place "
                               f"pour la flèche (doit finir avant {limite}) : {line[:40]!r}")

    # ---------------------------------------------------------------- place
    info.append(f"Taille des textes : {total} octets (japonais : {ORIG_TEXT_BYTES}, {total - ORIG_TEXT_BYTES:+d}).")
    if total > ORIG_TEXT_BYTES:
        info.append("Plus long que la place d'origine : le texte va être déplacé (ROM étendue).")
    if max_bytes is not None and total > max_bytes:
        err.append(f"Place : textes de {total} octets, limite {max_bytes} (+{total - max_bytes}).")
    return err, info


def main():
    ap = argparse.ArgumentParser(description="Vérifie un script de dialogues avant construction.")
    ap.add_argument("script")
    ap.add_argument("tbl")
    ap.add_argument("--ref", help="script japonais de référence (structure et progression)")
    ap.add_argument("--width", type=int, default=21)
    ap.add_argument("--lines", type=int, default=5)
    ap.add_argument("--max-bytes", type=lambda s: int(s, 0), default=None)
    ap.add_argument("--show", type=int, default=40, help="nombre maximal d'erreurs affichées")
    ap.add_argument("--jap-table", help="table japonaise pour les messages non traduits (avec --ref)")
    ap.add_argument("--font", default=FONT_DEFAUT, help="police FR décompressée (largeurs VWF)")
    ap.add_argument("--sans-vwf", action="store_true", help="contrôle en glyphes (largeur fixe, sans VWF)")
    a = ap.parse_args()

    tbl = Table(a.tbl)
    for w in tbl.warnings:
        print("Table :", w)
    try:
        msgs = parse_script(a.script)
        ref = parse_script(a.ref) if a.ref else None
    except (ValueError, StopIteration, IndexError, OSError) as e:
        print(f"Fichier illisible ou en-tête @M mal formé : {e!r}")
        sys.exit(1)

    jtbl = Table(a.jap_table) if a.jap_table and ref is not None else None
    larg = None if a.sans_vwf else largeurs_vwf(a.font)
    if larg is None and not a.sans_vwf:
        print(f"Police {a.font} introuvable : contrôle en glyphes (sans VWF).")
    err, info = run_checks(msgs, tbl, ref, a.width, a.lines, a.max_bytes, jtbl, larg)
    if larg is None:
        print(f"{len(msgs)} messages lus, limites : {a.width} glyphes x {a.lines} lignes.")
    else:
        print(f"{len(msgs)} messages lus, limites : {(a.width - 1) * 8} pixels ({a.width} cases, VWF) x {a.lines} lignes.")
    for line in info:
        print(line)
    for e in err[:a.show]:
        print("ERREUR", e)
    if len(err) > a.show:
        print(f"... et {len(err) - a.show} autre(s) erreur(s) (--show {len(err)} pour tout voir).")
    if err:
        print(f"\nÉCHEC : {len(err)} erreur(s). Ne pas construire.")
        sys.exit(1)
    print("\nOK : aucune erreur.")


if __name__ == "__main__":
    main()
