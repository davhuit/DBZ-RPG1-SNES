#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""cartes.py - Noms des cartes a collectionner (Dieu, Kame Sennin, Bulma... 1 à 7 étoiles).

Module utilisé par build.py (étape 14 : script/cartes_fr.txt inséré automatiquement).

Usage seul (depuis le dossier du projet) :
  py cartes.py extraire DBZ-RPG1-JAP.sfc script\\cartes_jap.txt [--table table_jp.tbl]
  py cartes.py verifier script\\cartes_fr.txt [--table table_fr.tbl]

Format dans la ROM JAP (vérifié le 6/12/2026) :
  - table de 40 pointeurs u16 en 0x130D9 ($02:B0D9), textes de 0x13129 à 0x13203 (219 octets) ;
    chaque nom = 1 octet de longueur puis les glyphes, sans FF final ;
  - entrées 26 et 31 (Gohan) et 28 (Goku) : pointent dans la table des noms de personnages (0x12BBE/0x12BC2) ;
    entrée 32 = même texte que 24 (Grenouille) ; juste après (0x13204) : une autre liste (クレジット, ワタシたち...).
  - table lue à 2 endroits (banque + adresse en dur, LDA #$02 / STA $02 / LDA #$B0D9 / STA $00 / LDA [$00],Y) :
      $01:C51B  écran des cartes (affichage en largeur fixe, JSL $01:BC22) : banque 0xC51C, adresse 0xC526-0xC527
      $01:D152  code [Nom] (FB) des dialogues, nom recopié en $7E:1600 + FF : banque 0xD153, adresse 0xD159-0xD15A
    (les autres listes de cette routine - ennemis, attaques, $02:B204 - règlent leur propre banque : non touchées).
  - écran des cartes (PATCHS_CADRES, vérifié en jeu le 6/12) : cadre de la liste élargi de 10 à 12 cases
    ($01:B782 + table des cadres 0x1611E) ; description effacée sur 17 colonnes au lieu de 16 ($01:8EF9) ;
    cadre en haut à droite (n° $0D) élargi de 10 à 12 cases (0x16126), portrait de la carte (sprites, $01:8B6D et $01:A769),
    case « xxPt » ($01:8B48) et trou sous le portrait ($01:A72F) décalés de 2 colonnes à droite.

ROM FR : table + noms recopiés en $22:8000 (0x110000), les 2 banques et les 2 adresses sont patchées, les noms
identiques sont partagés (Goku/Gohan copiés : les noms de personnages ne changent pas), l'ancienne zone
0x130D9-0x13203 est effacée (00).

Fichier texte : une ligne "NN=nom" par carte (00 à 39) ; lignes vides et lignes commençant par # ignorées ;
[A] [B] = glyphes d'interface des Scaouters ; [$XX] = octet brut. 10 glyphes maximum (provisoire, peut déborder ;
[Nom] compté 8 lettres dans check.py).
"""
import argparse
import os
import sys

from tbl import Table

NB = 40
TABLE = 0x130D9
TEXTES = (0x13129, 0x13203)          # inclus
BASE_JAP = 0xB0D9
MAX_GLYPHES = 10                     # 8 a l origine ; 10 acceptes pour l instant (peut deborder du cadre)
NOUVELLE_BANQUE = 0x22
DEST = NOUVELLE_BANQUE * 0x8000      # 0x110000
ADR = 0x8000
# (offset, octets d'origine, octets nouveaux)
PATCHS = [
    (0xC51B, bytes.fromhex("A9 02 85 02"), bytes([0xA9, NOUVELLE_BANQUE])),
    (0xC525, bytes.fromhex("A9 D9 B0 85 00 B7 00"), bytes([0xA9, ADR & 0xFF, ADR >> 8])),
    (0xD152, bytes.fromhex("A9 02 85 02"), bytes([0xA9, NOUVELLE_BANQUE])),
    (0xD158, bytes.fromhex("A9 D9 B0 85 00 B7 00"), bytes([0xA9, ADR & 0xFF, ADR >> 8])),
]
# Écran des cartes (menu de la carte du monde > cartes d'aide) : cadres (tables $02:E0F2 = 0x160F2, 4 octets par
# cadre : largeur, hauteur, position dans la tilemap ; le cadre de la liste, n° $0B, a sa largeur EN DUR dans le code).
PATCHS_CADRES = [
    # cadre de la liste des cartes : largeur 10 -> 12 cases (colonnes 2-13, touche le cadre voisin en colonne 14)
    (0xB782, bytes.fromhex("A9 0A 85 00 AD 63 0D"), bytes([0xA9, 0x0C])),      # $01:B782 LDA #$0A (largeur en dur)
    (0x1611E, bytes.fromhex("0A 92 84 00"), bytes([0x0C])),                   # table, cadre $0B (même valeur)
    # cadre de description (en bas à droite) : le jeu efface 16 colonnes (12-27) avant d'écrire la description ;
    # en VWF les lignes vont jusqu'à la colonne 28 -> restes de l'ancienne description (caractères fantômes).
    (0x8EF9, bytes.fromhex("A9 10 22 67 BC 01"), bytes([0xA9, 0x11])),          # $01:8EF9 LDA #$10 -> 17 colonnes
    # cadre en haut à droite (n° $0D, options de la carte) : largeur 10 -> 12 cases (colonnes 14-25, aligné sur le
    # cadre des crédits en dessous) ; le portrait de la carte et la case « xxPt » suivent (+2 colonnes = +16 pixels)
    (0x16126, bytes.fromhex("0A 08 1C 01"), bytes([0x0C])),                   # table, cadre $0D
    (0xA72F, bytes.fromhex("A0 28 01 84 10"), bytes([0xA0, 0x2C])),             # $01:A72F trou sous le portrait (ligne 4, col 20 -> 22)
    (0x8B48, bytes.fromhex("A0 28 02 84 10"), bytes([0xA0, 0x2C])),             # $01:8B48 case « xxPt » (ligne 8, col 20 -> 22)
    (0x8B6D, bytes.fromhex("A0 30 B0 8C 02 0D"), bytes([0xA0, 0x30, 0xC0])),     # $01:8B6D portrait (sprites) X $B0 -> $C0
    (0xA769, bytes.fromhex("A0 30 B0 8C 02 0D"), bytes([0xA0, 0x30, 0xC0])),     # $01:A769 portrait replacé à l'ouverture de « Utiliser / Jeter » (même X)
    # combat, carte d'aide utilisée : boîte « [nom]を / つかいます » ($01:AB8C) ; le を ajouté par le code devient une espace,
    # et le texte persos 026 (« entre en jeu ») part de la colonne 16 sous le nom au lieu de 23 (débordait à droite)
    (0xAB8E, bytes.fromhex("A9 30 24 9F 00 30 7E"), bytes([0xA9, 0x01])),      # LDA #$2430 (を) -> #$2401 (espace)
    (0xAB97, bytes.fromhex("A2 2E 02 A9 1A"), bytes([0xA2, 0x20])),            # LDX #$022E -> #$0220 (ligne 8, col 23 -> 16)
]


def pc(adr16, banque=0x02):
    return (banque & 0x7F) * 0x8000 + (adr16 & 0x7FFF)


def lire_rom(rom):
    """Liste des 40 noms (octets) de la ROM japonaise."""
    noms = []
    for i in range(NB):
        p = rom[TABLE + 2 * i] | rom[TABLE + 2 * i + 1] << 8
        o = pc(p)
        noms.append(bytes(rom[o + 1:o + 1 + rom[o]]))
    return noms


def lire(path):
    """Lit un fichier NN=nom -> liste de 40 textes ; ValueError si incomplet."""
    noms = {}
    with open(path, encoding="utf-8-sig") as f:
        for n, line in enumerate(f, 1):
            line = line.rstrip("\r\n")
            if not line.strip() or line.lstrip().startswith("#"):
                continue
            if "=" not in line:
                raise ValueError(f"{path} ligne {n} : '=' manquant : {line!r}")
            k, v = line.split("=", 1)
            try:
                i = int(k.strip())
            except ValueError:
                raise ValueError(f"{path} ligne {n} : numéro illisible : {k!r}")
            if not 0 <= i < NB:
                raise ValueError(f"{path} ligne {n} : numéro {i} hors de 00-{NB - 1}")
            if i in noms:
                raise ValueError(f"{path} ligne {n} : carte {i:02d} en double")
            noms[i] = v
    manque = [f"{i:02d}" for i in range(NB) if i not in noms]
    if manque:
        raise ValueError(f"{path} : carte(s) manquante(s) : {' '.join(manque)}")
    return [noms[i] for i in range(NB)]


def encoder(textes, tbl):
    """Textes -> (liste d'octets, erreurs)."""
    out, err = [], []
    for i, t in enumerate(textes):
        try:
            b = tbl.encode(t)
        except ValueError as e:
            err.append(f"carte {i:02d} : {e}")
            out.append(b"")
            continue
        if not b:
            err.append(f"carte {i:02d} : nom vide")
        if len(b) > MAX_GLYPHES:
            err.append(f"carte {i:02d} : {t!r} = {len(b)} glyphes, {MAX_GLYPHES} maximum")
        if 0xFF in b:
            err.append(f"carte {i:02d} : octet FF interdit (fin du nom recopié en dialogue)")
        out.append(b)
    return out, err


def construire(noms, adr=ADR):
    """Table de 40 pointeurs + noms (doublons partagés) -> octets à placer à $22:adr."""
    table, textes, vus = bytearray(), bytearray(), {}
    base = adr + 2 * NB
    for b in noms:
        if b not in vus:
            vus[b] = base + len(textes)
            textes += bytes([len(b)]) + b
        table += vus[b].to_bytes(2, "little")
    return bytes(table + textes)


def appliquer(rom, path, tbl, effacer=True):
    """Écrit les noms en $22:8000 et patche le code. Renvoie (message, fonction de relecture)."""
    noms, err = encoder(lire(path), tbl)
    if err:
        raise ValueError("\n".join(err))
    for o, ancien, _ in PATCHS + PATCHS_CADRES:
        if bytes(rom[o:o + len(ancien)]) != ancien:
            raise ValueError(f"code en 0x{o:X} = {bytes(rom[o:o + len(ancien)]).hex(' ').upper()}, "
                             f"{ancien.hex(' ').upper()} attendu")
    data = construire(noms)
    if len(rom) < DEST + len(data) or any(b != 0xFF for b in rom[DEST:DEST + len(data)]):
        raise ValueError(f"zone ${NOUVELLE_BANQUE:02X}:8000 (0x{DEST:X}) absente ou déjà utilisée")
    rom[DEST:DEST + len(data)] = data
    for o, _, nouveau in PATCHS + PATCHS_CADRES:
        rom[o:o + len(nouveau)] = nouveau
    if effacer:
        rom[TABLE:TEXTES[1] + 1] = b"\x00" * (TEXTES[1] + 1 - TABLE)
    longs = max(len(b) for b in noms)

    def verif(back):
        return (back[DEST:DEST + len(data)] == data
                and all(back[o:o + len(n)] == n for o, _, n in PATCHS + PATCHS_CADRES))
    msg = (f"Cartes : {NB} noms ({os.path.basename(path)}), {len(data)} octets en ${NOUVELLE_BANQUE:02X}:8000 "
           f"(0x{DEST:X}), nom le plus long {longs} glyphes ; code patché en $01:C51B et $01:D152"
           + (" ; ancienne zone effacée." if effacer else ".")
           + "\nÉcran des cartes : cadre de la liste élargi à 12 cases ($01:B782), effacement de la description "
             "sur 17 colonnes ($01:8EF9, plus de caractères fantômes), cadre en haut à droite élargi à 12 cases "
             "avec portrait et case Pt décalés de 2 colonnes.")
    return msg, verif


def extraire(rom, tbl, sortie):
    """Écrit le fichier des noms japonais ; renvoie True si la relecture est identique."""
    noms = lire_rom(rom)
    with open(sortie, "w", encoding="utf-8") as f:
        f.write("# Noms des cartes (ROM japonaise). Une ligne NN=nom, 10 glyphes maximum.\n")
        f.write("# 26 et 31 (Gohan), 28 (Goku) : pris dans la liste des noms de personnages.\n")
        for i, b in enumerate(noms):
            f.write(f"{i:02d}={tbl.decode(b)}\n")
    relu, err = encoder(lire(sortie), tbl)
    return relu == noms and not err


def main():
    ap = argparse.ArgumentParser(description="Noms des cartes à collectionner.")
    sub = ap.add_subparsers(dest="cmd", required=True)
    e = sub.add_parser("extraire")
    e.add_argument("rom")
    e.add_argument("sortie")
    e.add_argument("--table", default="table_jp.tbl")
    v = sub.add_parser("verifier")
    v.add_argument("fichier")
    v.add_argument("--table", default="table_fr.tbl")
    a = ap.parse_args()

    if a.cmd == "extraire":
        ok = extraire(open(a.rom, "rb").read(), Table(a.table), a.sortie)
        print(f"Écrit : {a.sortie} ({NB} noms)." + (" Relecture OK." if ok else " ATTENTION : relecture différente."))
    else:
        tbl = Table(a.table)
        try:
            noms, err = encoder(lire(a.fichier), tbl)
        except ValueError as ex:
            print(ex)
            sys.exit(1)
        for x in err:
            print("ERREUR", x)
        if err:
            sys.exit(1)
        print(f"OK : {NB} noms, {len(construire(noms))} octets, le plus long = {max(len(b) for b in noms)} glyphes.")


if __name__ == "__main__":
    main()
