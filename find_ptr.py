#!/usr/bin/env python3
"""find_ptr.py ROM ADRESSE [ADRESSE...] [--ctx N]

Cherche dans la ROM (LoROM, sans header) les pointeurs qui visent un texte.
ADRESSE = offset fichier en hexa (ex: 0x3BD55) ou SNES (ex: $07:BD55).
Cherche: pointeur 16 bits LE (adr&0x7FFF|0x8000) et pointeur 24 bits LE.
Pour chaque trouvaille, affiche les entrees voisines (u16 -> offset fichier,
meme banque) + les premiers octets de chaque cible: une vraie table de
pointeurs montre des cibles qui tombent toutes sur des debuts de message.
"""
import sys


def parse_addr(s):
    s = s.strip()
    if s.startswith('$') or ':' in s:
        b, a = s.lstrip('$').split(':')
        return int(b, 16) * 0x8000 + (int(a, 16) & 0x7FFF)
    return int(s, 16)


def find_all(data, pat):
    i = data.find(pat)
    while i != -1:
        yield i
        i = data.find(pat, i + 1)


def main():
    args = sys.argv[1:]
    ctx = 8
    if '--ctx' in args:
        i = args.index('--ctx')
        ctx = int(args[i + 1])
        del args[i:i + 2]
    if len(args) < 2:
        print(__doc__)
        return
    data = open(args[0], 'rb').read()
    for a in args[1:]:
        off = parse_addr(a)
        bank = off // 0x8000
        snes = (off & 0x7FFF) | 0x8000
        p16 = bytes([snes & 255, snes >> 8])
        p24 = p16 + bytes([bank + 0x00])  # banque LoROM $bb (ex $07)
        print(f"=== cible 0x{off:X} = ${bank:02X}:{snes:04X} ===")
        print(f"pointeur 16 bits: {p16.hex(' ')}   24 bits: {p24.hex(' ')}")
        hits = list(find_all(data, p16))
        print(f"{len(hits)} occurrence(s) du 16 bits")
        for h in hits:
            print(f"--- 16 bits a 0x{h:X} (${h // 0x8000:02X}:{(h & 0x7FFF) | 0x8000:04X})"
                  f"{'  [suivi de banque ' + format(data[h + 2], '02X') + ']' if h + 2 < len(data) else ''}")
            for k in range(-ctx, ctx + 1):
                p = h + 2 * k
                if p < 0 or p + 2 > len(data):
                    continue
                v = data[p] | (data[p + 1] << 8)
                if v < 0x8000:
                    print(f"  {'>>' if k == 0 else '  '} [{k:+d}] 0x{p:X}: {v:04X} (hors 8000+)")
                    continue
                t = bank * 0x8000 + (v & 0x7FFF)
                dump = data[t:t + 10].hex(' ') if t < len(data) else '?'
                print(f"  {'>>' if k == 0 else '  '} [{k:+d}] 0x{p:X}: {v:04X} -> 0x{t:X}: {dump}")
        hits24 = list(find_all(data, p24))
        print(f"{len(hits24)} occurrence(s) du 24 bits")
        for h in hits24:
            print(f"--- 24 bits a 0x{h:X}: contexte {data[max(0, h - 6):h + 9].hex(' ')}")


if __name__ == '__main__':
    main()
