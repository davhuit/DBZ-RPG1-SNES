#!/usr/bin/env python3
"""diff_roms.py - Liste les zones qui different entre deux ROM (lecture seule).

Usage : py diff_roms.py ROM_ORIGINE ROM_PATCHEE [--max 0x100000] [--gap 16] [--skip-texte]
  --max         ne compare que les N premiers octets (defaut : 0x100000, la ROM d'origine)
  --gap         deux differences separees de moins de N octets forment une seule zone (defaut 16)
  --skip-texte  masque les zones comprises dans le bloc dialogues (0x30000-0x35108)
Affiche pour chaque zone : offset fichier, adresse SNES LoROM, taille, octets avant / apres (16 max).
"""
import sys

TEXTE = (0x30000, 0x35108)


def lorom(off):
    return ((off // 0x8000) << 16) | 0x8000 | (off % 0x8000)


def main():
    args, opts = [], {}
    it = iter(sys.argv[1:])
    for a in it:
        if a in ("--max", "--gap"):
            opts[a] = int(next(it), 0)
        elif a == "--skip-texte":
            opts[a] = True
        else:
            args.append(a)
    if len(args) != 2:
        print(__doc__)
        sys.exit(1)
    a = open(args[0], "rb").read()
    b = open(args[1], "rb").read()
    n = min(opts.get("--max", 0x100000), len(a), len(b))
    gap = opts.get("--gap", 16)

    zones, start, last = [], None, None
    for i in range(n):
        if a[i] != b[i]:
            if start is None:
                start = last = i
            elif i - last <= gap:
                last = i
            else:
                zones.append((start, last))
                start = last = i
    if start is not None:
        zones.append((start, last))

    shown = 0
    for s, e in zones:
        if opts.get("--skip-texte") and TEXTE[0] <= s and e <= TEXTE[1]:
            continue
        ln = e - s + 1
        av = " ".join(f"{x:02X}" for x in a[s:s + 16])
        ap = " ".join(f"{x:02X}" for x in b[s:s + 16])
        print(f"0x{s:06X}  ${lorom(s):06X}  {ln:6d} o")
        print(f"   avant : {av}{' ...' if ln > 16 else ''}")
        print(f"   apres : {ap}{' ...' if ln > 16 else ''}")
        shown += 1
    print(f"\n{len(zones)} zones differentes sur les {n} premiers octets ({shown} affichees).")


if __name__ == "__main__":
    main()
