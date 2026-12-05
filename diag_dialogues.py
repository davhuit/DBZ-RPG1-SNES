#!/usr/bin/env python3
"""diag_dialogues.py - Diagnostic de la table de pointeurs des dialogues (lecture seule).

Usage : py diag_dialogues.py DBZ-RPG1-JAP.sfc table.tbl
Ecrit dialogues_dump.txt (tous les textes, en hexa et decodes) et affiche un resume a coller dans le chat.
"""
import struct
import sys

PTR = 0x30000      # table de pointeurs (offset fichier)
N = 366            # nombre de pointeurs
START = 0x302DC    # premier texte
END = 0x35108      # fin du bloc (a verifier : inclus ou exclu ?)


def load_tbl(path):
    d = {}
    with open(path, encoding="utf-8-sig") as f:
        for line in f:
            line = line.rstrip("\r\n")
            if "=" not in line:
                continue
            k, v = line.split("=", 1)
            try:
                b = bytes.fromhex(k)
            except ValueError:
                continue
            if b:
                d[b] = v.replace("\\n", "\u23ce")
    return d


def decode(data, tbl):
    out, i = [], 0
    while i < len(data):
        for n in (2, 1):
            chunk = bytes(data[i:i + n])
            if len(chunk) == n and chunk in tbl:
                out.append(tbl[chunk])
                i += n
                break
        else:
            out.append(f"[${data[i]:02X}]")
            i += 1
    return "".join(out)


def main():
    if len(sys.argv) != 3:
        print(__doc__)
        sys.exit(1)
    rom = open(sys.argv[1], "rb").read()
    tbl = load_tbl(sys.argv[2])
    raw = struct.unpack_from(f"<{N}H", rom, PTR)

    modes = {
        "LoROM banque $06 (0x8000 + decalage)": lambda p: 0x30000 + (p & 0x7FFF) if p >= 0x8000 else None,
        "relatif a 0x30000": lambda p: 0x30000 + p,
        "relatif a 0x302DC": lambda p: START + p,
    }
    print(f"Premiers pointeurs bruts : {' '.join(f'{p:04X}' for p in raw[:8])}")
    print(f"Derniers pointeurs bruts : {' '.join(f'{p:04X}' for p in raw[-4:])}")

    chosen = None
    for name, fn in modes.items():
        offs = [fn(p) for p in raw]
        ok0 = offs[0] == START
        in_range = all(o is not None and START <= o <= END for o in offs)
        print(f"- {name} : 1er pointeur -> {offs[0] if offs[0] is None else hex(offs[0])}"
              f" ({'= 0x302DC OK' if ok0 else 'different de 0x302DC'}), tous dans [0x302DC, 0x35108] : {in_range}")
        if ok0 and in_range and chosen is None:
            chosen = (name, offs)
    if not chosen:
        print("\nAucune interpretation ne colle : colle-moi cette sortie et 32 octets hexa a 0x30000.")
        return
    name, offs = chosen
    print(f"\n>>> Interpretation retenue : {name}")

    croissant = all(offs[i] <= offs[i + 1] for i in range(N - 1))
    uniques = sorted(set(offs))
    print(f"Pointeurs croissants : {croissant} ; {len(uniques)} adresses distinctes sur {N} "
          f"({N - len(uniques)} doublons)")

    bounds = uniques + [END + 1]
    nxt = {a: bounds[i + 1] for i, a in enumerate(uniques)}
    ends_ff = sum(1 for a in uniques if rom[nxt[a] - 2:nxt[a]] == b"\xFF\xFF")
    print(f"Entrees finissant par FF FF : {ends_ff} / {len(uniques)}")
    zone = rom[START:END + 1]
    print(f"Occurrences de FF FF dans la zone : {zone.count(b'\xFF\xFF')}")
    print(f"Octets en 0x{END + 1:05X} (juste apres la zone) : {rom[END + 1:END + 9].hex(' ')}")

    lens = [nxt[a] - a for a in uniques]
    print(f"Longueur des entrees : min {min(lens)}, max {max(lens)}, moyenne {sum(lens) / len(lens):.1f} octets")

    with open("dialogues_dump.txt", "w", encoding="utf-8") as f:
        for i, o in enumerate(offs):
            data = rom[o:nxt[o]]
            f.write(f"#{i:03d} {o:05X} [{len(data)}] {data.hex(' ')}\n      {decode(data, tbl)}\n")
    print("\nDump complet ecrit dans dialogues_dump.txt\n")
    for i in list(range(0, 6)) + list(range(N - 2, N)):
        o = offs[i]
        data = rom[o:min(nxt[o], o + 40)]
        print(f"#{i:03d} {o:05X} {data.hex(' ')}\n      {decode(data, tbl)}")


if __name__ == "__main__":
    main()
