#!/usr/bin/env python3
"""test_message_fr.py - comme test_message.py mais pour la ROM FR etendue (table en $20:8000 = 0x100000).

Usage : py test_message_fr.py ROM_FR TABLE.tbl Mxxx [ROM_SORTIE]
Exemple : py test_message_fr.py out\\DBZ-FR.sfc table_fr.tbl M025 test\\M025.sfc
Le pointeur 000 (premier dialogue du jeu) est redirige vers le message choisi.
Mxxx = rang du message dans la ROM (messages distincts classes par adresse), comme dans le script.
La ROM d'entree n'est pas modifiee. Sortie par defaut : DBZ-FR-test-Mxxx.sfc
"""
import struct, sys, os

TABLE = 0x100000
NPTR = 366

def main():
    if len(sys.argv) < 4:
        print(__doc__); sys.exit(1)
    rom_path, tbl_path, name = sys.argv[1:4]
    out = sys.argv[4] if len(sys.argv) > 4 else f"DBZ-FR-test-{name.upper()}.sfc"
    if not name.upper().startswith("M") or not name[1:].isdigit():
        print("Le message se donne sous la forme M037."); sys.exit(1)
    idx = int(name[1:])
    rom = bytearray(open(rom_path, "rb").read())
    if len(rom) <= TABLE + NPTR * 2:
        print("ROM trop petite: ce n'est pas la ROM FR etendue (2 Mo)."); sys.exit(1)
    ptrs = list(struct.unpack_from("<%dH" % NPTR, rom, TABLE))
    if any(p < 0x8000 for p in ptrs):
        print("Table invalide en 0x100000: ce n'est pas la ROM FR etendue."); sys.exit(1)
    starts = sorted(set(ptrs))
    if not 0 <= idx < len(starts):
        print(f"Message {name} inexistant (M000 a M{len(starts)-1:03d})."); sys.exit(1)
    new_ptr = starts[idx]
    off = TABLE + (new_ptr - 0x8000)
    end = TABLE + (starts[idx + 1] - 0x8000) if idx + 1 < len(starts) else off + rom[off:].find(b"\xff\xff") + 2
    body = bytes(rom[off:end])
    old = ptrs[0]
    struct.pack_into("<H", rom, TABLE, new_ptr)
    d = os.path.dirname(out)
    if d: os.makedirs(d, exist_ok=True)
    open(out, "wb").write(rom)
    print(f"Ecrit : {out}")
    print(f"Pointeur 000 : {old:04X} -> {new_ptr:04X} (message M{idx:03d}, offset 0x{off:05X}, {len(body)} octets)")
    if not body.endswith(b"\xff\xff"):
        print("Attention : message 'suite', le texte enchaine sur le message suivant.")
    try:
        from tbl import Table
        print("--- texte du message ---")
        print(Table(tbl_path).decode(body))
    except Exception as e:
        print("(decodage non affiche:", e, ")")

if __name__ == "__main__":
    main()
