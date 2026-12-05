#!/usr/bin/env python3
"""test_message.py - ROM de test : le pointeur 000 (premier dialogue du jeu) designe le message choisi.

Usage : py test_message.py ROM TABLE.tbl Mxxx [ROM_SORTIE]
Exemple : py test_message.py DBZ-RPG1-JAP.sfc ma_table.tbl M037
Necessite tbl.py et extract_dialogues.py dans le meme dossier. La ROM d'origine n'est pas modifiee.
La sortie est DBZ-test-Mxxx.sfc par defaut. Lancer cette ROM : le message apparait au debut du jeu.
"""
import struct
import sys

from extract_dialogues import PTR, read_messages
from tbl import Table


def main():
    if len(sys.argv) < 4:
        print(__doc__)
        sys.exit(1)
    rom_path, tbl_path, name = sys.argv[1:4]
    out = sys.argv[4] if len(sys.argv) > 4 else f"DBZ-test-{name.upper()}.sfc"
    if not name.upper().startswith("M") or not name[1:].isdigit():
        print("Le message se donne sous la forme M037.")
        sys.exit(1)
    idx = int(name[1:])

    rom = bytearray(open(rom_path, "rb").read())
    tbl = Table(tbl_path)
    msgs = read_messages(bytes(rom))
    if not 0 <= idx < len(msgs):
        print(f"Message {name} inexistant (M000 a M{len(msgs) - 1:03d}).")
        sys.exit(1)

    o, users, body, term = msgs[idx]
    new_ptr = 0x8000 | (o - PTR)
    old_ptr = struct.unpack_from("<H", rom, PTR)[0]
    struct.pack_into("<H", rom, PTR, new_ptr)
    open(out, "wb").write(rom)

    print(f"Ecrit : {out}")
    print(f"Pointeur 000 : {old_ptr:04X} -> {new_ptr:04X} (message M{idx:03d}, offset 0x{o:05X})")
    if not term:
        print("Attention : message 'suite', le texte enchaine sur le message suivant.")
    print("--- texte du message ---")
    print(tbl.decode(body))


if __name__ == "__main__":
    main()
