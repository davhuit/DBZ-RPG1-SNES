#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""ennemis.py - Noms des ennemis (Raditz, Nappa, Freeza... 105 entrées).

Module utilisé par build.py (étape 16 : script/ennemis_fr.txt inséré automatiquement).

Usage seul (depuis le dossier du projet) :
  py ennemis.py extraire DBZ-RPG1-JAP.sfc script\\ennemis_jap.txt [--table ma_table.tbl]
  py ennemis.py verifier script\\ennemis_fr.txt [--table table_fr.tbl]

Format dans la ROM JAP (vérifié le 7/12/2026) :
  - table de 105 pointeurs u16 en 0x12CE8 ($02:ACE8) (et non 0x12CEC : les 2 premières entrées sont Goku et
    Piccolo) ; noms propres à la liste de 0x12DBA à 0x12EA3, puis un nom d'un espace en 0x12EA4 (entrée 82),
    puis la table des attaques (0x12EA6) ; 1 octet de longueur puis les glyphes, sans FF ;
  - 42 entrées pointent dans les noms de personnages (0x12BBE-0x12BF8 : Goku, Gohan, Piccolo, Krilin...),
    ばいじゅうりょく revient 11 fois ;
  - table lue à 2 endroits (banque + adresse en dur, LDA #$02 / STA $02 / LDA #$ACE8 / STA $00 / LDA [$00],Y) :
      $01:BC4D  affichage en largeur fixe (JSL $01:BC22) : banque 0xBC4E, adresse 0xBC58-0xBC59
      $01:D145  code FB des dialogues ([Carte], nom recopié en $7E:1600) : banque 0xD146, adresse 0xD14C-0xD14D

ROM FR : table + noms recopiés en $22:8400 (0x110400), banques et adresses patchées ; les noms identiques sont
partagés ; l'ancienne zone est laissée en place (une entrée de la table des noms de personnages pointe dedans).

Fichier texte : une ligne "NNN=nom" par ennemi (000 à 104) ; lignes vides et lignes commençant par # ignorées ;
[$XX] = octet brut. 8 glyphes maximum (comme le japonais et le code [Carte] dans check.py).
Un nom identique à script/ennemis_jap.txt reste en japonais (octets d'origine).
"""
import argparse
import os
import sys

from tbl import Table

NB = 105
TABLE = 0x12CE8
MAX_GLYPHES = 8                     # au-delà : avertissement (liste des ennemis en combat = 8 cases)
MAX_ESSAI = 12                      # au-delà : refusé
AVERTISSEMENTS = []
NOUVELLE_BANQUE = 0x22
ADR = 0x8400                        # $22:8400 (cartes en $22:8000, menus en $22:9000)
DEST = NOUVELLE_BANQUE * 0x8000 + (ADR - 0x8000)
FIN_ZONE = NOUVELLE_BANQUE * 0x8000 + (0x9000 - 0x8000)
PATCHS = [
    (0xBC4D, bytes.fromhex("A9 02 85 02"), bytes([0xA9, NOUVELLE_BANQUE])),
    (0xBC57, bytes.fromhex("A9 E8 AC 85 00 B7 00"), bytes([0xA9, ADR & 0xFF, ADR >> 8])),
    (0xD145, bytes.fromhex("A9 02 85 02"), bytes([0xA9, NOUVELLE_BANQUE])),
    (0xD14B, bytes.fromhex("A9 E8 AC 80 0B"), bytes([0xA9, ADR & 0xFF, ADR >> 8])),
]


def lire_rom(rom):
    noms = []
    for i in range(NB):
        p = rom[TABLE + 2 * i] | rom[TABLE + 2 * i + 1] << 8
        o = 0x10000 + (p & 0x7FFF)
        noms.append(bytes(rom[o + 1:o + 1 + rom[o]]))
    return noms


def lire(path):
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
                raise ValueError(f"{path} ligne {n} : numéro {i} hors de 000-{NB - 1}")
            if i in noms:
                raise ValueError(f"{path} ligne {n} : ennemi {i:03d} en double")
            noms[i] = v
    manque = [f"{i:03d}" for i in range(NB) if i not in noms]
    if manque:
        raise ValueError(f"{path} : ennemi(s) manquant(s) : {' '.join(manque)}")
    return [noms[i] for i in range(NB)]


def encoder(textes, tbl, ref=None, jap=None):
    """Textes -> (octets, erreurs). Un nom identique à ref (fichier japonais) garde les octets japonais (jap)."""
    out, err = [], []
    for i, t in enumerate(textes):
        if ref is not None and jap is not None and t == ref[i]:
            out.append(jap[i])
            continue
        try:
            b = tbl.encode(t)
        except ValueError as e:
            err.append(f"ennemi {i:03d} : {e}")
            out.append(b"")
            continue
        if not b:
            err.append(f"ennemi {i:03d} : nom vide (un espace au minimum)")
        if len(b) > MAX_ESSAI:
            err.append(f"ennemi {i:03d} : {t!r} = {len(b)} glyphes, {MAX_ESSAI} maximum")
        elif len(b) > MAX_GLYPHES:
            AVERTISSEMENTS.append(f"Attention : ennemi {i:03d} : {t!r} = {len(b)} glyphes (plus de {MAX_GLYPHES} : "
                                  "à vérifier en jeu, liste des ennemis et barre de PV)")
        if 0xFF in b:
            err.append(f"ennemi {i:03d} : octet FF interdit (fin du nom recopié en dialogue)")
        out.append(b)
    return out, err


def construire(noms, adr=ADR):
    table, textes, vus = bytearray(), bytearray(), {}
    base = adr + 2 * NB
    for b in noms:
        if b not in vus:
            vus[b] = base + len(textes)
            textes += bytes([len(b)]) + b
        table += vus[b].to_bytes(2, "little")
    return bytes(table + textes)


def extraire(rom, tbl, sortie):
    noms = lire_rom(rom)
    with open(sortie, "w", encoding="utf-8") as f:
        f.write("# Noms des ennemis (ROM japonaise). Une ligne NNN=nom, 8 glyphes maximum.\n")
        f.write("# Plusieurs entrées reprennent des noms de personnages (Goku, Gohan, Piccolo...) : à traduire pareil.\n")
        for i, b in enumerate(noms):
            f.write(f"{i:03d}={tbl.decode(b)}\n")
    relu, err = encoder(lire(sortie), tbl)
    return relu == noms and not err


def appliquer(rom, path, tbl, ref_path=None):
    ref = lire(ref_path) if ref_path and os.path.exists(ref_path) else None
    AVERTISSEMENTS.clear()
    noms, err = encoder(lire(path), tbl, ref, lire_rom(rom))
    for w in dict.fromkeys(AVERTISSEMENTS):
        print(w)
    if err:
        raise ValueError("\n".join(err))
    for o, ancien, _ in PATCHS:
        if bytes(rom[o:o + len(ancien)]) != ancien:
            raise ValueError(f"code en 0x{o:X} = {bytes(rom[o:o + len(ancien)]).hex(' ').upper()}, "
                             f"{ancien.hex(' ').upper()} attendu")
    data = construire(noms)
    if DEST + len(data) > FIN_ZONE:
        raise ValueError(f"noms des ennemis : {len(data)} octets, dépassent $22:9000 (menus)")
    if len(rom) < DEST + len(data) or any(b != 0xFF for b in rom[DEST:DEST + len(data)]):
        raise ValueError(f"zone ${NOUVELLE_BANQUE:02X}:{ADR:04X} (0x{DEST:X}) absente ou déjà utilisée")
    rom[DEST:DEST + len(data)] = data
    for o, _, nouveau in PATCHS:
        rom[o:o + len(nouveau)] = nouveau

    def verif(back):
        return (back[DEST:DEST + len(data)] == data
                and all(back[o:o + len(n)] == n for o, _, n in PATCHS))
    msg = (f"Ennemis : {NB} noms ({os.path.basename(path)}), {len(data)} octets en ${NOUVELLE_BANQUE:02X}:{ADR:04X} "
           f"(0x{DEST:X}), nom le plus long {max(len(b) for b in noms)} glyphes ; code patché en $01:BC4D et $01:D145.")
    return msg, verif


def main():
    ap = argparse.ArgumentParser(description="Noms des ennemis.")
    sub = ap.add_subparsers(dest="cmd", required=True)
    e = sub.add_parser("extraire")
    e.add_argument("rom")
    e.add_argument("sortie")
    e.add_argument("--table", default="ma_table.tbl")
    v = sub.add_parser("verifier")
    v.add_argument("fichier")
    v.add_argument("--table", default="table_fr.tbl")
    v.add_argument("--ref", default=os.path.join("script", "ennemis_jap.txt"))
    v.add_argument("--rom", default="DBZ-RPG1-JAP.sfc")
    a = ap.parse_args()
    if a.cmd == "extraire":
        ok = extraire(open(a.rom, "rb").read(), Table(a.table), a.sortie)
        print(f"Écrit : {a.sortie} ({NB} noms)." + (" Relecture OK." if ok else " ATTENTION : relecture différente."))
    else:
        try:
            ref = lire(a.ref) if os.path.exists(a.ref) else None
            noms, err = encoder(lire(a.fichier), Table(a.table), ref, lire_rom(open(a.rom, "rb").read()))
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
