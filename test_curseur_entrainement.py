#!/usr/bin/env python3
"""test_curseur_entrainement.py ROM_ENTREE ROM_SORTIE [decalage_colonnes=+3]

ROM DE TEST JETABLE: decale le curseur du menu d'entrainement (Yamcha) pour verifier que c'est bien
le bon reglage. Entree $01:D54C = 'LDX #$0668' (octets A2 68 06, operande a l'offset ROM 0xD54D).
Un decalage de +1 colonne = +2 sur l'operande. N'est PAS dans build.py : le vrai build reste intact.
Exemple: py test_curseur_entrainement.py out\\DBZ-FR.sfc test\\DBZ-FR-entrainement.sfc 3
"""
import sys

OFF = 0xD54C
ATTENDU = bytes.fromhex('A2 68 06 8E 28 07')   # LDX #$0668 + STX $0728

def main():
    if len(sys.argv) < 3:
        print(__doc__)
        return 1
    src, dst = sys.argv[1], sys.argv[2]
    dcol = int(sys.argv[3]) if len(sys.argv) > 3 else 3
    rom = bytearray(open(src, 'rb').read())
    if bytes(rom[OFF:OFF + len(ATTENDU)]) != ATTENDU:
        print('ERREUR: octets inattendus en 0xD54C:', bytes(rom[OFF:OFF + 6]).hex(' ').upper())
        print('attendu                           :', ATTENDU.hex(' ').upper())
        return 1
    ancien = rom[OFF + 1] | (rom[OFF + 2] << 8)
    nouveau = ancien + 2 * dcol
    if not 0 <= nouveau < 0x800:
        print('ERREUR: nouvel offset hors tampon:', hex(nouveau))
        return 1
    rom[OFF + 1] = nouveau & 0xFF
    rom[OFF + 2] = nouveau >> 8
    open(dst, 'wb').write(rom)
    print('Entrainement: offset curseur $%04X -> $%04X (%+d colonne). Ecrit: %s' % (ancien, nouveau, dcol, dst))
    print("ROM de TEST seulement. Pour revenir a la normale, utilise out\\DBZ-FR.sfc (le build n'est pas modifie).")
    return 0

if __name__ == '__main__':
    sys.exit(main())
