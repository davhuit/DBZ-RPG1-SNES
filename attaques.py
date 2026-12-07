#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""attaques.py - Noms des attaques spéciales et des entraînements (69 entrées).

Module utilisé par build.py (étape 18 : script/attaques_fr.txt inséré automatiquement).

Usage seul (depuis le dossier du projet) :
  py attaques.py extraire DBZ-RPG1-JAP.sfc script\\attaques_jap.txt [--table ma_table.tbl]
  py attaques.py verifier script\\attaques_fr.txt [--table table_fr.tbl]

Format dans la ROM JAP (vérifié le 7/12/2026) :
  - table de 69 pointeurs u16 en 0x12EA6 ($02:AEA6), textes de 0x12F30 à 0x130D8 (aucun pointeur ailleurs) ;
    1 octet de longueur puis les glyphes, sans FF ; noms partagés (エネルギーは x6, まこうほう x4...) ;
    000-062 = attaques, 063-067 = entraînements, 068 = たたかえません (« impossible de combattre ») ;
  - table lue à 2 endroits (banque + adresse en dur) :
      $03:86FB  affichage en largeur fixe (JSL $01:BC22) : banque 0x186FE, adresse 0x18708-0x18709
      $01:D138  code FB des dialogues ([Carte], nom recopié en $7E:1600) : banque 0xD139, adresse 0xD13F-0xD140
    codes A0-E7 découpés en lettre + dakuten ($01:BC88) : INTERDITS en français (dont CC = « ! » : écrire [!!]).

ROM FR : table + noms recopiés en $22:B000 (0x113000), banques et adresses patchées ; noms identiques partagés ;
l'ancienne zone est laissée en place.

Fichier texte : une ligne "NNN=nom" (000 à 068) ; lignes vides et lignes commençant par # ignorées ; [$XX] = octet
brut. Un nom identique à script/attaques_jap.txt reste en japonais. Plus long que le japonais = avertissement (à
vérifier en jeu) ; dans les dialogues, check.py compte [Carte] comme 8 lettres : un nom plus long peut faire déborder
une ligne. Plus de 16 glyphes = avertissement, 20 maximum.
"""
import argparse
import os
import sys

from tbl import Table

NB = 69
TABLE = 0x12EA6
MAX_GLYPHES = 16                    # au-delà : avertissement (à vérifier en jeu)
MAX_ESSAI = 20                      # au-delà : refusé
INTERDITS = range(0xA0, 0xE8)
NOUVELLE_BANQUE = 0x22
ADR = 0xB000                        # $22:B000 (cartes 8000, ennemis 8400, menus 9000, persos A000)
DEST = NOUVELLE_BANQUE * 0x8000 + (ADR - 0x8000)
FIN_ZONE = NOUVELLE_BANQUE * 0x8000 + 0x8000
PATCHS = [
    (0x186FD, bytes.fromhex("A9 02 85 02"), bytes([0xA9, NOUVELLE_BANQUE])),
    (0x18707, bytes.fromhex("A9 A6 AE 85 00 B7 00"), bytes([0xA9, ADR & 0xFF, ADR >> 8])),
    (0xD138, bytes.fromhex("A9 02 85 02"), bytes([0xA9, NOUVELLE_BANQUE])),
    (0xD13E, bytes.fromhex("A9 A6 AE 80 18"), bytes([0xA9, ADR & 0xFF, ADR >> 8])),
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
                raise ValueError(f"{path} ligne {n} : attaque {i:03d} en double")
            noms[i] = v
    manque = [f"{i:03d}" for i in range(NB) if i not in noms]
    if manque:
        raise ValueError(f"{path} : attaque(s) manquante(s) : {' '.join(manque)}")
    return [noms[i] for i in range(NB)]


avert = []


def encoder(textes, tbl, ref=None, jap=None):
    """Textes -> (octets, erreurs). Un nom identique à ref (fichier japonais) garde les octets japonais (jap)."""
    out, err = [], []
    avert.clear()
    for i, t in enumerate(textes):
        if ref is not None and jap is not None and t.rstrip(" ") == ref[i].rstrip(" "):
            out.append(jap[i])
            continue
        try:
            b = tbl.encode(t)
        except ValueError as e:
            err.append(f"attaque {i:03d} : {e}")
            out.append(b"")
            continue
        if not b:
            err.append(f"attaque {i:03d} : nom vide (un espace au minimum)")
        if len(b) > MAX_ESSAI:
            err.append(f"attaque {i:03d} : {t!r} = {len(b)} glyphes, {MAX_ESSAI} maximum")
        elif len(b) > MAX_GLYPHES:
            avert.append(f"attaque {i:03d} : {len(b)} glyphes, plus de {MAX_GLYPHES} (vérifier en jeu) : {t!r}")
        mauvais = sorted({x for x in b if x in INTERDITS})
        if mauvais:
            err.append(f"attaque {i:03d} : code(s) interdit(s) " + " ".join(f"{x:02X}" for x in mauvais)
                       + (" (« ! » = CC : écrire [!!])" if 0xCC in mauvais else "") + f" : {t!r}")
        if jap is not None and len(b) > len(jap[i]):
            avert.append(f"attaque {i:03d} : {len(b)} glyphes au lieu de {len(jap[i])} (vérifier en jeu) : {t!r}")
        if 0xFF in b:
            err.append(f"attaque {i:03d} : octet FF interdit (fin du nom recopié en dialogue)")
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
        f.write("# Noms des attaques (000-062), entraînements (063-067) et 068, ROM japonaise.\n")
        for i, b in enumerate(noms):
            f.write(f"{i:03d}={tbl.decode(b)}\n")
    relu, err = encoder(lire(sortie), tbl, lire(sortie), noms)
    return relu == noms and not err


def appliquer(rom, path, tbl, ref_path=None):
    ref = lire(ref_path) if ref_path and os.path.exists(ref_path) else None
    noms, err = encoder(lire(path), tbl, ref, lire_rom(rom))
    if err:
        raise ValueError("\n".join(err))
    for o, ancien, _ in PATCHS:
        if bytes(rom[o:o + len(ancien)]) != ancien:
            raise ValueError(f"code en 0x{o:X} = {bytes(rom[o:o + len(ancien)]).hex(' ').upper()}, "
                             f"{ancien.hex(' ').upper()} attendu")
    data = construire(noms)
    if DEST + len(data) > FIN_ZONE:
        raise ValueError(f"attaques : {len(data)} octets, ne tiennent pas dans la banque $22")
    if len(rom) < DEST + len(data) or any(b != 0xFF for b in rom[DEST:DEST + len(data)]):
        raise ValueError(f"zone ${NOUVELLE_BANQUE:02X}:{ADR:04X} (0x{DEST:X}) absente ou déjà utilisée")
    rom[DEST:DEST + len(data)] = data
    for o, _, nouveau in PATCHS:
        rom[o:o + len(nouveau)] = nouveau

    def verif(back):
        return (back[DEST:DEST + len(data)] == data
                and all(back[o:o + len(n)] == n for o, _, n in PATCHS))
    for x in avert:
        print("Attention :", x)
    msg = (f"Attaques : {NB} noms ({os.path.basename(path)}), {len(data)} octets en ${NOUVELLE_BANQUE:02X}:{ADR:04X} "
           f"(0x{DEST:X}), le plus long {max(len(b) for b in noms)} glyphes ; code patché en $03:86FB et $01:D138.")
    return msg, verif


def main():
    ap = argparse.ArgumentParser(description="Noms des attaques.")
    sub = ap.add_subparsers(dest="cmd", required=True)
    e = sub.add_parser("extraire")
    e.add_argument("rom")
    e.add_argument("sortie")
    e.add_argument("--table", default="ma_table.tbl")
    v = sub.add_parser("verifier")
    v.add_argument("fichier")
    v.add_argument("--table", default="table_fr.tbl")
    v.add_argument("--ref", default=os.path.join("script", "attaques_jap.txt"))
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
        for x in avert:
            print("Attention :", x)
        for x in err:
            print("ERREUR", x)
        if err:
            sys.exit(1)
        print(f"OK : {NB} noms, {len(construire(noms))} octets, le plus long = {max(len(b) for b in noms)} glyphes.")


if __name__ == "__main__":
    main()
