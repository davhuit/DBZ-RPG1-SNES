#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""persos.py - Noms des personnages et petits textes d'interface (44 entrées + 13 noms complets).

Module utilisé par build.py (étape 17 : script/persos_fr.txt inséré automatiquement).

Usage seul (depuis le dossier du projet) :
  py persos.py extraire DBZ-RPG1-JAP.sfc script\\persos_jap.txt [--table ma_table.tbl]
  py persos.py verifier script\\persos_fr.txt [--table table_fr.tbl]

Format dans la ROM JAP (vérifié le 7/12/2026) :
  - table de 44 pointeurs u16 en 0x12B66 ($02:AB66), textes de 0x12BBE à 0x12CE7 ; 1 octet de longueur puis les
    glyphes, sans FF ; 000-012 = personnages (Goku... Kargo), 013-043 = petits textes d'interface (Crédits, Vitesse,
    « Sauvegarder ? », « Quelle sauvegarde ? »...) ; 021 = 10 octets 00 (vide), 016/017 = espaces ;
  - une seule lecture : $01:BC0B (texte n° $03 écrit en X, largeur fixe, JSL depuis 34 endroits) : banque 0xBC0E,
    adresse 0xBC18-0xBC19 ; codes A0-E7 découpés en lettre + dakuten ($01:BC88) : INTERDITS en français
    (dont CC = « ! » : écrire [!!]) ;
  - les listes des ennemis et des cartes pointent aussi dans ces noms (Goku, Gohan...) : elles ont leur propre
    copie dans la ROM FR (ennemis.py, cartes.py), à traduire pareil.

ROM FR : table + textes recopiés en $22:A000 (0x112000), banque et adresse patchées ; l'ancienne zone est laissée
en place (les tables d'origine des ennemis et des cartes pointent dedans).

Fichier texte : une ligne "NNN=texte" (000 à 043) ; lignes vides et lignes commençant par # ignorées ; [$XX] = octet
brut. Un texte identique à script/persos_jap.txt (espaces de fin ignorés) reste en japonais (octets d'origine). Chaque texte est écrit à une
position fixe : plus long que le japonais = avertissement (à vérifier en jeu), 28 glyphes maximum.

Entrées 044-056 (ajoutées dans la ROM FR, absentes du japonais) : noms complets des personnages 000-012, utilisés
SEULEMENT par l'écran Statistiques (cadre « Techniques de » / nom : routine $01:A976 réécrite dans build.py, qui lit
l'entrée 44 + n° du perso). 13 glyphes maximum. Absentes du fichier = reprises de 000-012.
"""
import argparse
import os
import sys

from tbl import Table

NB_JAP = 44                         # entrées de la ROM japonaise
NB_PERSOS = 13                      # 000-012 = personnages
NB = NB_JAP + NB_PERSOS             # 044-056 = noms complets (écran Statistiques)
MAX_COMPLET = 13
TABLE = 0x12B66
MAX_GLYPHES = 28
INTERDITS = range(0xA0, 0xE8)
NOUVELLE_BANQUE = 0x22
ADR = 0xA000                        # $22:A000 (cartes $22:8000, ennemis $22:8400, menus $22:9000)
DEST = NOUVELLE_BANQUE * 0x8000 + (ADR - 0x8000)
FIN_ZONE = NOUVELLE_BANQUE * 0x8000 + 0x8000
PATCHS = [
    (0xBC0D, bytes.fromhex("A9 02 85 02"), bytes([0xA9, NOUVELLE_BANQUE])),
    (0xBC17, bytes.fromhex("A9 66 AB 85 00 B7 00"), bytes([0xA9, ADR & 0xFF, ADR >> 8])),
]


def lire_rom(rom):
    noms = []
    for i in range(NB_JAP):
        p = rom[TABLE + 2 * i] | rom[TABLE + 2 * i + 1] << 8
        o = 0x10000 + (p & 0x7FFF)
        noms.append(bytes(rom[o + 1:o + 1 + rom[o]]))
    return noms + noms[:NB_PERSOS]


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
                raise ValueError(f"{path} ligne {n} : texte {i:03d} en double")
            noms[i] = v
    for i in range(NB_PERSOS):
        noms.setdefault(NB_JAP + i, noms.get(i))
    manque = [f"{i:03d}" for i in range(NB) if noms.get(i) is None]
    if manque:
        raise ValueError(f"{path} : texte(s) manquant(s) : {' '.join(manque)}")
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
            err.append(f"texte {i:03d} : {e}")
            out.append(b"")
            continue
        if not b:
            err.append(f"texte {i:03d} : nom vide (un espace au minimum)")
        if i >= NB_JAP and len(b) > MAX_COMPLET:
            err.append(f"texte {i:03d} : {t!r} = {len(b)} glyphes, {MAX_COMPLET} maximum (nom complet, écran Statistiques)")
        if len(b) > MAX_GLYPHES:
            err.append(f"texte {i:03d} : {t!r} = {len(b)} glyphes, {MAX_GLYPHES} maximum")
        mauvais = sorted({x for x in b if x in INTERDITS})
        if mauvais:
            err.append(f"texte {i:03d} : code(s) interdit(s) " + " ".join(f"{x:02X}" for x in mauvais)
                       + (" (« ! » = CC : écrire [!!])" if 0xCC in mauvais else "") + f" : {t!r}")
        if jap is not None and i < NB_JAP and len(b) > len(jap[i]):
            avert.append(f"texte {i:03d} : {len(b)} glyphes au lieu de {len(jap[i])} (vérifier en jeu) : {t!r}")
        if 0xFF in b:
            err.append(f"texte {i:03d} : octet FF interdit (fin du nom recopié en dialogue)")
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
        f.write("# Noms des personnages (000-012) et petits textes d'interface (013-043), ROM japonaise.\n")
        for i, b in enumerate(noms[:NB_JAP]):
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
        raise ValueError(f"textes courts : {len(data)} octets, ne tiennent pas dans la banque $22")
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
    msg = (f"Personnages / textes courts : {NB} textes ({os.path.basename(path)}), {len(data)} octets en ${NOUVELLE_BANQUE:02X}:{ADR:04X} "
           f"(0x{DEST:X}), le plus long {max(len(b) for b in noms)} glyphes ; code patché en $01:BC0D.")
    return msg, verif


def main():
    ap = argparse.ArgumentParser(description="Noms des personnages et petits textes.")
    sub = ap.add_subparsers(dest="cmd", required=True)
    e = sub.add_parser("extraire")
    e.add_argument("rom")
    e.add_argument("sortie")
    e.add_argument("--table", default="ma_table.tbl")
    v = sub.add_parser("verifier")
    v.add_argument("fichier")
    v.add_argument("--table", default="table_fr.tbl")
    v.add_argument("--ref", default=os.path.join("script", "persos_jap.txt"))
    v.add_argument("--rom", default="DBZ-RPG1-JAP.sfc")
    a = ap.parse_args()
    if a.cmd == "extraire":
        ok = extraire(open(a.rom, "rb").read(), Table(a.table), a.sortie)
        print(f"Écrit : {a.sortie} ({NB} textes)." + (" Relecture OK." if ok else " ATTENTION : relecture différente."))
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
        print(f"OK : {NB} textes, {len(construire(noms))} octets, le plus long = {max(len(b) for b in noms)} glyphes.")


if __name__ == "__main__":
    main()
