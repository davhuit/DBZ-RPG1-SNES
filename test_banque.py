#!/usr/bin/env python3
"""test_banque.py - Test du plan A : dialogues copies en banque etendue, ROM d'origine intacte.

Usage : py test_banque.py DBZ-RPG1-JAP.sfc [DBZ-test-banque.sfc]

Ce que fait le script :
  1. etend la ROM a 2 Mo (octets FF) ;
  2. copie 0x30000-0x35108 (table de pointeurs + textes) a 0x100000 = $20:8000 ;
  3. change l'octet de banque de l'entree 2 (offset 0x38F1E) de $06 a $20 ;
  4. met a jour la taille dans l'en-tete (0x7FD7) et recalcule le checksum.
Le jeu doit afficher les dialogues exactement comme avant. Les anciens textes restent en place
a 0x30000 (on ne les efface pas) : si le jeu marche, il lit bien la copie.
Pour le prouver, mettre --effacer : l'ancien bloc est rempli de 00 (le jeu ne doit rien changer).
"""
import sys

SRC = 0x30000
END = 0x35108            # dernier octet inclus
BANK_BYTE = 0x38F1E      # octet de banque de l'entree 2 (dialogues)
NEW_BANK = 0x20          # $20:8000 = offset fichier 0x100000
DEST = NEW_BANK * 0x8000
SIZE_2MB = 0x200000


def main():
    args = [a for a in sys.argv[1:] if a != "--effacer"]
    effacer = "--effacer" in sys.argv[1:]
    if not args:
        print(__doc__)
        sys.exit(1)
    src = args[0]
    out = args[1] if len(args) > 1 else "DBZ-test-banque.sfc"
    rom = bytearray(open(src, "rb").read())
    if len(rom) != 0x100000:
        print(f"ROM de {len(rom)} octets, 1 048 576 attendus.")
        sys.exit(1)
    if rom[BANK_BYTE] != 0x06:
        print(f"Octet en 0x{BANK_BYTE:X} = ${rom[BANK_BYTE]:02X}, $06 attendu. Arret.")
        sys.exit(1)

    rom += b"\xff" * (SIZE_2MB - len(rom))
    block = bytes(rom[SRC:END + 1])
    rom[DEST:DEST + len(block)] = block
    rom[BANK_BYTE] = NEW_BANK
    if effacer:
        rom[SRC:END + 1] = b"\x00" * len(block)

    rom[0x7FD7] = 0x0B                                   # 2 Mo
    rom[0x7FDC:0x7FE0] = b"\x00\x00\x00\x00"
    chk = sum(rom) & 0xFFFF
    rom[0x7FDE] = chk & 0xFF
    rom[0x7FDF] = chk >> 8
    rom[0x7FDC] = (chk ^ 0xFFFF) & 0xFF
    rom[0x7FDD] = (chk ^ 0xFFFF) >> 8

    open(out, "wb").write(rom)
    print(f"Ecrit : {out} ({len(rom)} octets). Bloc copie de 0x{SRC:X} a 0x{DEST:X} ({len(block)} octets),")
    print(f"banque de l'entree 2 : $06 -> ${NEW_BANK:02X}" + (" ; ancien bloc efface." if effacer else "."))


if __name__ == "__main__":
    main()
