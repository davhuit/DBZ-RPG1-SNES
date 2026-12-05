#!/usr/bin/env python3
"""cherche_texte.py ROM TABLE "texte" [--ctx 40] [--min 4]

Cherche dans la ROM (japonaise d'origine !) un texte vu en jeu, pour retrouver son adresse et le bloc
qui l'entoure. Le texte est encode avec la table (ma_table.tbl pour le japonais) puis cherche tel quel.
Si la phrase entiere n'est pas trouvee, cherche le plus long debut (au moins --min octets).
Pour chaque resultat: offset fichier, adresse SNES (LoROM), octets et relecture decodee autour.
Exemple: py cherche_texte.py DBZ-RPG1-JAP.sfc ma_table.tbl "しゅぎょうする"
"""
import argparse
import sys

from tbl import Table


def cpu(o):
    return '$%02X:%04X' % (o // 0x8000, 0x8000 + o % 0x8000)


def trouver(rom, pat):
    res, i = [], rom.find(pat)
    while i != -1:
        res.append(i)
        i = rom.find(pat, i + 1)
    return res


def main():
    ap = argparse.ArgumentParser(description="Cherche un texte dans la ROM.")
    ap.add_argument('rom')
    ap.add_argument('tbl')
    ap.add_argument('texte')
    ap.add_argument('--ctx', type=int, default=40, help="octets montres de part et d'autre")
    ap.add_argument('--min', type=int, default=4, help="longueur minimale (octets) d'un debut accepte")
    a = ap.parse_args()

    rom = open(a.rom, 'rb').read()
    tbl = Table(a.tbl)
    try:
        pat = tbl.encode(a.texte)
    except ValueError as e:
        print('Texte non encodable avec cette table :', e)
        return 1
    print('Texte encode (%d octets) : %s' % (len(pat), pat.hex(' ').upper()))

    n = len(pat)
    while n >= a.min:
        res = trouver(rom, pat[:n])
        if res:
            break
        n -= 1
    else:
        print('Rien trouve (meme avec %d octets). Texte compresse, autre table, ou autre ecriture ?' % a.min)
        return 1
    if n < len(pat):
        print('Phrase entiere absente; plus long debut trouve : %d octets sur %d.' % (n, len(pat)))
    print('%d resultat(s) :' % len(res))
    for o in res[:20]:
        d, f = max(0, o - a.ctx), min(len(rom), o + n + a.ctx)
        print('\n--- offset 0x%X  (%s) ---' % (o, cpu(o)))
        print('octets  :', rom[d:f].hex(' ').upper())
        print('decode  :', tbl.decode(rom[d:f]).replace('\n', '\\n'))
        print('(le texte cherche commence au %de octet de cette ligne)' % (o - d + 1))
    if len(res) > 20:
        print('... %d autres.' % (len(res) - 20))
    return 0


if __name__ == '__main__':
    sys.exit(main())
