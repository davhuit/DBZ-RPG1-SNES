#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""menus.py - Textes des menus (carte, combat, sauvegarde, options...) : largeur fixe, sans VWF.

Module utilisé par build.py (étape 15 : script/menus_fr.txt inséré automatiquement).

Usage seul (depuis le dossier du projet) :
  py menus.py extraire DBZ-RPG1-JAP.sfc script\\menus_jap.txt [--table ma_table.tbl]
  py menus.py verifier script\\menus_fr.txt [--ref script\\menus_jap.txt] [--table table_fr.tbl]

Format dans la ROM JAP (vérifié le 6/12/2026) :
  - table de 80 pointeurs u16 en 0x15A16 ($02:DA16), données de 0x15AB6 à 0x160F1 ;
  - chaque bloc = [largeur-1] [hauteur-1] [position u16 dans la tilemap BG3 $7E:3000] puis largeur x hauteur
    octets ; affichage par $00:9C91 : 1 ligne de texte toutes les 2 lignes de la tilemap (la ligne du dessus reçoit
    les dakuten) ; les codes A0-E7 sont découpés en lettre + dakuten ($01:BC88) : INTERDITS en français (dont
    CC = « ! » : écrire [!!] ou se passer du point d'exclamation) ;
  - table et blocs lus par $00:9C6F : LDA #$DA16 (opérande 0x1C76) / LDA #$02 (banque, 0x1C80), pour la table ET
    les blocs (même banque) ;
  - 33 blocs sont du texte (liste TEXTES) ; les autres sont des graphismes (bordures, chiffres, icônes, affichés
    par $00:9CD8/$00:9CDE) : recopiés tels quels.

ROM FR : table + blocs recopiés en $22:9000 (0x111000), l'adresse et la banque sont patchées ; l'ancienne zone est
laissée en place (au cas où un bloc serait lu directement ailleurs). Un bloc identique au japonais est recopié
octet pour octet (menus pas encore traduits = japonais intact).

Fichier texte : un bloc par menu
    @M00 ligne=19 col=4
    はなす
    しらべる
    ...
    @@
  - une ligne du fichier = une ligne du menu ; pas plus de lignes que le japonais (moins : complété par des lignes
    vides ; pour un menu à choix, garder le même nombre d'options) ;
  - largeur du bloc = ligne la plus longue (les autres sont complétées par des espaces) ; les espaces de début
    comptent (alignement) ; [L][V], [H][P]... = glyphes d'interface ; [$XX] = octet brut ;
  - ligne= / col= : position du coin haut-gauche du texte (modifiable) ; lignes commençant par # ignorées.
  Attention : les cadres sont à part (table des cadres 0x160F2, voir build.py CADRES_MENUS) et les curseurs sont
  placés par le code : un texte plus large que son cadre déborde.
"""
import argparse
import os
import sys

from tbl import Table

NB = 80
TABLE = 0x15A16
DONNEES = (0x15AB6, 0x160F1)       # inclus
TEXTES = list(range(0, 11)) + [12, 14, 43] + list(range(50, 56)) + [65, 66, 68, 69] + list(range(73, 80))
NOUVELLE_BANQUE = 0x22
ADR = 0x9000                       # $22:9000 (les noms des cartes sont en $22:8000)
DEST = NOUVELLE_BANQUE * 0x8000 + (ADR - 0x8000)
INTERDITS = range(0xA0, 0xE8)      # découpés en lettre + dakuten par $01:BC88
ESPACE = 0x01
# Menus autorisés à avoir plus de lignes que le japonais (pas de choix ni de curseur) :
# M14 = « Techniques / de » de l'écran Statistiques (le nom du perso est écrit en dessous par le code).
PLUS_DE_LIGNES = {14}
PATCHS = [
    (0x1C75, bytes.fromhex("A9 16 DA 18 65 00"), bytes([0xA9, ADR & 0xFF, ADR >> 8])),   # $00:9C75 LDA #$DA16
    (0x1C7F, bytes.fromhex("A9 02 85 02 85 05"), bytes([0xA9, NOUVELLE_BANQUE])),        # $00:9C7F LDA #$02
]


def lire_rom(rom):
    """Liste de 80 blocs : (largeur, hauteur, position, octets).
    Taille réelle d'un bloc = écart jusqu'au bloc suivant dans la ROM : les blocs graphiques affichés par
    $00:9CD8 sont en mots de 2 octets (largeur x hauteur x 2) ; les menus de texte font largeur x hauteur."""
    adr = [0x10000 + ((rom[TABLE + 2 * i] | rom[TABLE + 2 * i + 1] << 8) & 0x7FFF) for i in range(NB)]
    debuts = sorted(set(adr)) + [DONNEES[1] + 1]
    blocs = []
    for i, o in enumerate(adr):
        fin = debuts[debuts.index(o) + 1]
        w, h = rom[o] + 1, rom[o + 1] + 1
        pos = rom[o + 2] | rom[o + 3] << 8
        taille = w * h if i in TEXTES else fin - o - 4
        if i in TEXTES and fin - o - 4 != w * h:
            raise ValueError(f"M{i:02d} : {fin - o - 4} octets, {w * h} attendus")
        blocs.append((w, h, pos, bytes(rom[o + 4:o + 4 + taille])))
    return blocs


def ecrire_fichier(blocs, tbl, sortie, entete):
    with open(sortie, "w", encoding="utf-8") as f:
        f.write(entete)
        for i in TEXTES:
            w, h, pos, d = blocs[i]
            f.write(f"@M{i:02d} ligne={pos // 64} col={(pos % 64) // 2}\n")
            for k in range(h):
                f.write(tbl.decode(d[k * w:(k + 1) * w]).rstrip(" ") + "\n")
            f.write("@@\n\n")


ENTETE_JAP = ("# Textes des menus (ROM japonaise). Voir menus.py pour le format.\n"
              "# Une ligne = une ligne du menu ; ne pas changer le nombre de lignes ni les lignes @M / @@.\n\n")
ENTETE_FR = ("# Textes des menus en français (largeur fixe, pas de VWF). Voir menus.py pour le format.\n"
             "# Une ligne = une ligne du menu ; ne pas changer le nombre de lignes ni les lignes @M / @@.\n"
             "# Interdit : les caractères à dakuten et « ! » (code CC) : écrire [!!] à la place.\n"
             "# Un menu laissé identique au japonais reste en japonais dans la ROM.\n\n")


def lire(path):
    """Fichier -> {n: (ligne, col, [lignes])}."""
    menus, cur = {}, None
    with open(path, encoding="utf-8-sig") as f:
        for n, line in enumerate(f, 1):
            line = line.rstrip("\r\n")
            if cur is None:
                if not line.strip() or line.startswith("#"):
                    continue
                if not line.startswith("@M"):
                    raise ValueError(f"{path} ligne {n} : '@Mnn ligne=.. col=..' attendu : {line!r}")
                try:
                    parts = line.split()
                    num = int(parts[0][2:])
                    kv = dict(p.split("=", 1) for p in parts[1:])
                    cur = (num, int(kv["ligne"]), int(kv["col"]), [])
                except (ValueError, KeyError, IndexError):
                    raise ValueError(f"{path} ligne {n} : en-tête illisible : {line!r}")
                if num in menus:
                    raise ValueError(f"{path} ligne {n} : M{num:02d} en double")
            elif line == "@@":
                menus[cur[0]] = (cur[1], cur[2], cur[3])
                cur = None
            else:
                cur[3].append(line)
    if cur is not None:
        raise ValueError(f"{path} : M{cur[0]:02d} sans @@ final")
    return menus


def encoder(menus, tbl, blocs_jap, ref=None, jtbl=None, japonais=False):
    """-> ({n: (largeur, hauteur, position, octets)}, erreurs, avertissements)."""
    out, err, avert = {}, [], []
    for i in TEXTES:
        if i not in menus:
            err.append(f"M{i:02d} manquant")
            continue
        lig, col, lignes = menus[i]
        w0, h0, pos0, d0 = blocs_jap[i]
        if ref is not None and i in ref and ref[i] == menus[i]:
            out[i] = blocs_jap[i]            # identique au japonais : octets d'origine
            continue
        if len(lignes) > h0 and i in PLUS_DE_LIGNES:
            avert.append(f"M{i:02d} : {len(lignes)} ligne(s) au lieu de {h0} (autorisé, vérifier en jeu)")
        elif len(lignes) > h0:
            err.append(f"M{i:02d} : {len(lignes)} ligne(s), {h0} au maximum (hauteur du menu)")
            continue
        if len(lignes) < h0:
            avert.append(f"M{i:02d} : {len(lignes)} ligne(s) sur {h0}, complété par des lignes vides")
            lignes = lignes + [""] * (h0 - len(lignes))
        enc = []
        for k, t in enumerate(lignes):
            try:
                b = tbl.encode(t)
            except ValueError as e:
                err.append(f"M{i:02d} ligne {k + 1} : {e}")
                b = b""
            mauvais = sorted({x for x in b if (x in INTERDITS and not japonais) or x == 0xFF})
            if mauvais:
                err.append(f"M{i:02d} ligne {k + 1} : code(s) interdit(s) en menu "
                           + " ".join(f"{x:02X}" for x in mauvais)
                           + (" (« ! » = CC : écrire [!!])" if 0xCC in mauvais else "") + f" : {t!r}")
            enc.append(b)
        w = max(len(b) for b in enc) if enc else 0
        if w == 0:
            err.append(f"M{i:02d} : menu vide")
            continue
        if not 0 <= col <= 31 or not 0 <= lig <= 31:
            err.append(f"M{i:02d} : position ligne={lig} col={col} hors de l'écran")
            continue
        if col + w > 31:
            err.append(f"M{i:02d} : col {col} + largeur {w} dépasse la colonne 30 (bord de l'écran)")
        elif w > w0:
            avert.append(f"M{i:02d} : {w} cases au lieu de {w0} (vérifier le cadre en jeu)")
        data = b"".join(b + bytes([ESPACE]) * (w - len(b)) for b in enc)
        out[i] = (w, len(enc), lig * 64 + col * 2, data)   # hauteur = nombre de lignes (>= japonais)
    return out, err, avert


def construire(blocs, adr=ADR):
    """80 blocs -> table + données (blocs identiques partagés)."""
    table, data, vus = bytearray(), bytearray(), {}
    base = adr + 2 * NB
    for w, h, pos, d in blocs:
        b = bytes([w - 1, h - 1, pos & 0xFF, pos >> 8]) + d
        if b not in vus:
            vus[b] = base + len(data)
            data += b
        table += vus[b].to_bytes(2, "little")
    return bytes(table + data)


def appliquer(rom, path, tbl, ref_path=None, jtbl=None):
    """Écrit les menus en $22:9000 et patche $00:9C6F. Renvoie (message, avertissements, relecture)."""
    # les blocs d'origine sont relus dans l'ancienne zone (jamais effacée)
    blocs = lire_rom(rom)
    ref = lire(ref_path) if ref_path and os.path.exists(ref_path) else None
    enc, err, avert = encoder(lire(path), tbl, blocs, ref, jtbl)
    if err:
        raise ValueError("\n".join(err))
    for o, ancien, _ in PATCHS:
        if bytes(rom[o:o + len(ancien)]) != ancien:
            raise ValueError(f"code en 0x{o:X} = {bytes(rom[o:o + len(ancien)]).hex(' ').upper()}, "
                             f"{ancien.hex(' ').upper()} attendu")
    nouveaux = [enc.get(i, blocs[i]) for i in range(NB)]
    data = construire(nouveaux)
    if DEST + len(data) > (NOUVELLE_BANQUE + 1) * 0x8000:
        raise ValueError(f"menus : {len(data)} octets, ne tiennent pas dans la banque ${NOUVELLE_BANQUE:02X}")
    if len(rom) < DEST + len(data) or any(b != 0xFF for b in rom[DEST:DEST + len(data)]):
        raise ValueError(f"zone ${NOUVELLE_BANQUE:02X}:{ADR:04X} (0x{DEST:X}) absente ou déjà utilisée")
    rom[DEST:DEST + len(data)] = data
    for o, _, nouveau in PATCHS:
        rom[o:o + len(nouveau)] = nouveau
    traduits = sum(1 for i in TEXTES if enc[i] != blocs[i])

    def verif(back):
        return (back[DEST:DEST + len(data)] == data
                and all(back[o:o + len(n)] == n for o, _, n in PATCHS))
    msg = (f"Menus : {traduits}/{len(TEXTES)} menus modifiés ({os.path.basename(path)}), table + blocs = "
           f"{len(data)} octets en ${NOUVELLE_BANQUE:02X}:{ADR:04X} (0x{DEST:X}), lecture patchée en $00:9C75.")
    return msg, avert, verif


def main():
    ap = argparse.ArgumentParser(description="Textes des menus.")
    sub = ap.add_subparsers(dest="cmd", required=True)
    e = sub.add_parser("extraire")
    e.add_argument("rom")
    e.add_argument("sortie")
    e.add_argument("--table", default="ma_table.tbl")
    v = sub.add_parser("verifier")
    v.add_argument("fichier")
    v.add_argument("--ref", default=os.path.join("script", "menus_jap.txt"))
    v.add_argument("--table", default="table_fr.tbl")
    v.add_argument("--rom", default="DBZ-RPG1-JAP.sfc")
    a = ap.parse_args()

    if a.cmd == "extraire":
        rom = open(a.rom, "rb").read()
        tbl = Table(a.table)
        blocs = lire_rom(rom)
        ecrire_fichier(blocs, tbl, a.sortie, ENTETE_JAP)
        enc, err, _ = encoder(lire(a.sortie), tbl, blocs, japonais=True)
        ok = not err and all(enc[i] == blocs[i] for i in TEXTES)
        print(f"Écrit : {a.sortie} ({len(TEXTES)} menus)." + (" Relecture OK." if ok else " ATTENTION : relecture différente."))
        for x in err:
            print("ERREUR", x)
    else:
        rom = open(a.rom, "rb").read()
        try:
            ref = lire(a.ref) if os.path.exists(a.ref) else None
            enc, err, avert = encoder(lire(a.fichier), Table(a.table), lire_rom(rom), ref)
        except ValueError as ex:
            print(ex)
            sys.exit(1)
        for x in avert:
            print("Attention :", x)
        for x in err:
            print("ERREUR", x)
        if err:
            sys.exit(1)
        n = sum(1 for i in TEXTES if enc[i] != lire_rom(rom)[i])
        print(f"OK : {len(TEXTES)} menus, {n} modifiés.")


if __name__ == "__main__":
    main()
