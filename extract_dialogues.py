#!/usr/bin/env python3
"""extract_dialogues.py - Extrait les dialogues (0x302DC-0x35108) et verifie l'aller-retour.

Usage : py extract_dialogues.py DBZ-RPG1-JAP.sfc ma_table.tbl script/dialogues_jap.txt
Necessite tbl.py dans le meme dossier. Ne modifie pas la ROM.

Format du fichier ecrit (un bloc par message distinct) :
    @M000 0x302DC ptr=000
    [Kame Sennin]「いやいや ...         <- texte ; chaque FF devient un retour a la ligne
    @@
  Les lignes @M... et @@ sont structurelles. 'ptr=' liste les pointeurs de la table qui
  designent ce message (plusieurs si le texte est partage).

Un message sans terminateur (fin FE FF FF : pause + saut de ligne, le jeu enchaine sur le message
suivant) est marque 'suite' dans son en-tete ; le build ne doit PAS lui ajouter FF FF.

Test : le fichier est relu, reencode, et la table de pointeurs + tous les textes sont
reconstruits ; le resultat doit etre identique, octet pour octet, a la ROM (0x30000-0x35108).
"""
import os
import struct
import sys

from tbl import TERM, Table

PTR = 0x30000      # table de pointeurs (offset fichier), adresses LoROM de la banque $06
N = 366            # nombre de pointeurs
START = 0x302DC    # premier texte
END = 0x35108      # dernier octet du bloc (inclus)


def ends_with_terminator(data):
    """Lecture gauche->droite comme le jeu : F4 xx = 2 octets, FE FF = pause, FF FF = fin.

    Vrai si le premier FF FF lu est exactement en fin de donnees. 'FE FF FF' en fin de message se lit
    donc 'pause + saut de ligne' (pas de fin) : le dialogue continue dans le message suivant.
    """
    i = 0
    while i < len(data):
        b = data[i]
        nxt = data[i + 1] if i + 1 < len(data) else None
        if b == 0xF4:
            i += 2
        elif b == 0xFE and nxt == 0xFF:
            i += 2
        elif b == 0xFF and nxt == 0xFF:
            if i != len(data) - 2:
                print(f"Attention : FF FF lu avant la fin d'un message (octet {i} sur {len(data)}).")
            return True
        else:
            i += 1
    return False


def read_messages(rom):
    raw = struct.unpack_from(f"<{N}H", rom, PTR)
    offs = [PTR + (p & 0x7FFF) for p in raw]
    uniques = sorted(set(offs))
    bounds = uniques + [END + 1]
    msgs = []
    for i, o in enumerate(uniques):
        data = rom[o:bounds[i + 1]]
        users = [k for k, x in enumerate(offs) if x == o]
        if ends_with_terminator(data):
            msgs.append((o, users, data[:-2], True))
        elif data.endswith(TERM):
            msgs.append((o, users, data, False))     # ex. FE FF FF : suite dans le message suivant
        else:
            raise ValueError(f"Le message en 0x{o:05X} ne se termine ni par FF FF ni par FE FF FF.")
    return msgs


def write_script(path, msgs, tbl):
    folder = os.path.dirname(path)
    if folder:
        os.makedirs(folder, exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write("# Dialogues. Les lignes @M... et @@ sont structurelles : ne pas les modifier.\n")
        f.write("# Chaque retour a la ligne du texte = un octet FF. [$XX] = octet brut.\n\n")
        for idx, (o, users, body, term) in enumerate(msgs):
            flag = "" if term else " suite"
            f.write(f"@M{idx:03d} 0x{o:05X} ptr={','.join(f'{u:03d}' for u in users)}{flag}\n")
            f.write(tbl.decode(body) + "\n@@\n\n")


def parse_script(path):
    with open(path, encoding="utf-8-sig") as f:
        lines = f.read().split("\n")
    msgs, cur, buf = [], None, []
    for line in lines:
        if cur is None:
            if line.startswith("@M"):
                parts = line.split()
                ptrs = [int(x) for x in next(p for p in parts if p.startswith("ptr=")).split("=")[1].split(",")]
                cur = (int(parts[0][2:]), ptrs, "suite" not in parts)
                buf = []
        elif line == "@@":
            msgs.append((cur[0], cur[1], "\n".join(buf), cur[2]))
            cur = None
        else:
            buf.append(line)
    if cur is not None:
        raise ValueError(f"Bloc @M{cur[0]:03d} sans @@ de fin.")
    return msgs


def untranslated(msgs, ref):
    """Indices des messages dont le texte est identique au japonais (pas encore traduits)."""
    if ref is None:
        return set()
    refd = {m[0]: m[2] for m in ref}
    return {m[0] for m in msgs if refd.get(m[0]) == m[2]}


def rebuild(msgs, tbl, jtbl=None, ref=None):
    """Reconstruit table de pointeurs + textes, places a la suite depuis START.

    Avec jtbl (table japonaise) et ref (script japonais), les messages encore identiques au japonais
    sont encodes avec la table japonaise : un script FR partiellement traduit se construit quand meme.
    """
    table = [None] * N
    blocks, places, addr = bytearray(), [], START
    jap = untranslated(msgs, ref) if jtbl is not None else set()
    for idx, ptrs, text, term in msgs:
        data = (jtbl if idx in jap else tbl).encode(text) + (TERM if term else b"")
        for p in ptrs:
            table[p] = 0x8000 | (addr & 0x7FFF)
        places.append((idx, addr, len(data)))
        blocks += data
        addr += len(data)
    missing = [i for i, v in enumerate(table) if v is None]
    if missing:
        raise ValueError(f"Pointeurs sans message : {missing[:10]}")
    return struct.pack(f"<{N}H", *table) + bytes(blocks), places


def main():
    if len(sys.argv) != 4:
        print(__doc__)
        sys.exit(1)
    rom = open(sys.argv[1], "rb").read()
    tbl = Table(sys.argv[2])
    out = sys.argv[3]
    for w in tbl.warnings:
        print("Table :", w)

    msgs = read_messages(rom)
    bad = []
    for idx, (o, users, body, term) in enumerate(msgs):
        try:
            if tbl.encode(tbl.decode(body)) != body:
                bad.append(idx)
        except ValueError as e:
            bad.append(idx)
            print(f"Message {idx} : {e}")
    suites = [i for i, m in enumerate(msgs) if not m[3]]
    print(f"Messages sans terminateur (suite dans le suivant) : {suites if suites else 'aucun'}")
    print(f"{len(msgs)} messages, {N} pointeurs. Messages qui ne font pas l'aller-retour : "
          f"{bad if bad else 'aucun'}")

    write_script(out, msgs, tbl)
    print(f"Ecrit : {out}")

    rebuilt, places = rebuild(parse_script(out), tbl)
    original = rom[PTR:END + 1]
    if rebuilt == original:
        print(f"ALLER-RETOUR OK : table + textes reconstruits identiques a la ROM ({len(original)} octets).")
        return
    d = next((i for i in range(min(len(rebuilt), len(original))) if rebuilt[i] != original[i]),
             min(len(rebuilt), len(original)))
    print(f"ALLER-RETOUR ECHEC : {len(rebuilt)} octets reconstruits pour {len(original)} attendus, "
          f"premier ecart a l'offset 0x{PTR + d:05X}.")
    if d < N * 2:
        print(f"  -> dans la table de pointeurs, entree {d // 2}.")
    else:
        for idx, addr, ln in places:
            if addr <= PTR + d < addr + ln:
                print(f"  -> dans le message {idx} (debut 0x{addr:05X}).")
                break
    print("  attendu :", original[max(0, d - 6):d + 10].hex(" "))
    print("  obtenu  :", rebuilt[max(0, d - 6):d + 10].hex(" "))


if __name__ == "__main__":
    main()
