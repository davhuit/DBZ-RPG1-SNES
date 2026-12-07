#!/usr/bin/env python3
"""stats_dialogues.py - Statistiques sur les codes de controle des dialogues (lecture seule).

Usage : py stats_dialogues.py DBZ-RPG1-JAP.sfc table_jp.tbl
Necessite diag_dialogues.py dans le meme dossier. Colle la sortie dans le chat.
"""
import struct
import sys
from collections import Counter, defaultdict

from diag_dialogues import END, N, PTR, START, decode, load_tbl

CTRL = {0xF5, 0xF7, 0xF8, 0xF9, 0xFA, 0xFB, 0xFC, 0xFD}


def tokenize(data, tbl):
    """Liste de (position, octets, connu_dans_la_table), plus longue correspondance d'abord."""
    i, res = 0, []
    while i < len(data):
        for n in (2, 1):
            c = bytes(data[i:i + n])
            if len(c) == n and c in tbl:
                res.append((i, c, True))
                i += n
                break
        else:
            res.append((i, bytes(data[i:i + 1]), False))
            i += 1
    return res


def main():
    if len(sys.argv) != 3:
        print(__doc__)
        sys.exit(1)
    rom = open(sys.argv[1], "rb").read()
    tbl = load_tbl(sys.argv[2])
    raw = struct.unpack_from(f"<{N}H", rom, PTR)
    offs = [PTR + (p & 0x7FFF) for p in raw]
    uniques = sorted(set(offs))
    bounds = uniques + [END + 1]

    unknown = defaultdict(list)
    follow = defaultdict(Counter)
    ctrl_example = {}
    f4 = Counter()
    gfx = Counter()
    widths = Counter()
    longest = (0, None, "")
    total = 0

    for eid, o in enumerate(uniques):
        body = rom[o:bounds[eid + 1] - 2]          # sans le terminateur FF FF
        toks = tokenize(body, tbl)
        line = []

        def end_line():
            nonlocal longest
            if line:
                widths[len(line)] += 1
                if len(line) > longest[0]:
                    longest = (len(line), eid, decode(b"".join(t for t in line), tbl))
            line.clear()

        for pos, c, known in toks:
            total += 1
            name = tbl.get(c, "")
            if not known:
                unknown[c[0]].append((eid, pos))
            if len(c) == 1 and c[0] in CTRL:
                nb = body[pos + 1] if pos + 1 < len(body) else None
                follow[c[0]][nb] += 1
                ctrl_example.setdefault(c[0], (eid, body[max(0, pos - 4):pos + 6].hex(" ")))
            if c[0] == 0xF4 and len(c) == 2:
                f4[c[1]] += 1
            if name.startswith(("[GFX", "[Hiragana", "[Katakana")):
                gfx[(c.hex().upper(), name)] += 1
            # largeur des lignes (en glyphes) : FF, F4xx et FE FF coupent la ligne
            if c == b"\xff" or c[0] == 0xF4 or c == b"\xfe\xff":
                end_line()
            elif not (len(c) == 1 and c[0] in CTRL):
                line.append(c)
        end_line()

    print(f"{len(uniques)} messages distincts, {total} elements decodes.\n")

    print("=== Octets absents de la table (ou F4 avec 2e octet inconnu) ===")
    if not unknown:
        print("aucun")
    for b in sorted(unknown):
        ex = unknown[b][:3]
        ctx = []
        for eid, pos in ex:
            o = uniques[eid]
            ctx.append(f"msg {eid} +{pos}: " + rom[o + max(0, pos - 4):o + pos + 6].hex(" "))
        print(f"{b:02X} : {len(unknown[b])} fois ; " + " | ".join(ctx))

    print("\n=== Codes de controle F5, F7-FD : octet qui les suit ===")
    for b in sorted(CTRL):
        if b in follow:
            hist = ", ".join(f"{('--' if k is None else f'{k:02X}')}x{v}" for k, v in follow[b].most_common(8))
            eid, ctx = ctrl_example[b]
            print(f"{b:02X} {tbl.get(bytes([b]), '?'):12s} total {sum(follow[b].values()):4d} | suivants : {hist} | ex. msg {eid}: {ctx}")
        else:
            print(f"{b:02X} {tbl.get(bytes([b]), '?'):12s} jamais utilise dans les dialogues")

    print("\n=== Locuteurs F4 xx ===")
    if f4:
        print(f"{len(f4)} valeurs distinctes, de {min(f4):02X} a {max(f4):02X} ; "
              f"les plus frequentes : " + ", ".join(f"{k:02X}x{v}" for k, v in f4.most_common(6)))

    print("\n=== Glyphes [GFX], [Hiragana], [Katakana] utilises dans les dialogues ===")
    if not gfx:
        print("aucun")
    for (hx, name), v in sorted(gfx.items()):
        print(f"{hx} {name} : {v} fois")

    print("\n=== Largeur des lignes (en glyphes, codes de controle exclus) ===")
    print(f"Plus longue : {longest[0]} glyphes (msg {longest[1]}) : {longest[2]}")
    print("Repartition : " + ", ".join(f"{k}:{v}" for k, v in sorted(widths.items())))


if __name__ == "__main__":
    main()
