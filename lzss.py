#!/usr/bin/env python3
"""lzss.py - LZSS du jeu DBZ RPG 1 (port des scripts Lua font_decompression / font_compression).

Format d'un bloc dans la ROM :
    U16 little-endian : taille decompressee
    puis des groupes : 1 octet d'en-tete (8 drapeaux, bit de poids faible d'abord)
        drapeau 1 -> 1 octet litteral
        drapeau 0 -> U16 little-endian : longueur = (v & 0xF) + 3 (3..18), recul = v >> 4 (12 bits)

Module :
    from lzss import decompress, compress
    data, fin = decompress(rom_bytes, 0x40000)   # fin = offset juste apres le bloc
    bloc = compress(data)                         # taille minimale, en-tete de taille inclus
    bloc = compress_original(data)                # meme flux que le compresseur Lua / l'outil d'origine

Ligne de commande :
    py lzss.py extract ROM [OFFSET] sortie.bin    # decompresse (OFFSET par defaut 0x40000)
    py lzss.py pack entree.bin sortie.cmp         # compresse, taille minimale (bloc complet)
    py lzss.py pack entree.bin sortie.cmp --original   # compresse exactement comme le Lua
    py lzss.py test ROM [OFFSET]                  # compare avec le bloc de la ROM, octet pour octet
    py lzss.py insert ROM police.bin sortie.sfc [OFFSET]  # compresse et insere dans une COPIE de la ROM
"""
import sys

FONT_OFFSET = 0x40000  # offset fichier du bloc de la police (SNES 0x088000 en LoROM)
MIN_MATCH = 3
MAX_MATCH = 18
MAX_BACK = 4094        # meme limite que le compresseur Lua (4095 exclu)


def decompress(data, offset):
    """Decompresse le bloc situe a `offset` dans `data`.

    Renvoie (octets_decompresses, offset_de_fin). Reproduit le decodeur Lua, y compris
    la zone virtuelle de zeros avant le debut de la sortie (reculs au-dela du debut).
    """
    try:
        pos = offset
        size = data[pos] | (data[pos + 1] << 8)
        pos += 2
        out = bytearray()
        remaining = size
        while remaining > 0:
            header = data[pos]
            pos += 1
            for _ in range(8):
                if header & 1 == 0:
                    word = data[pos] | (data[pos + 1] << 8)
                    pos += 2
                    nb = (word & 0x0F) + MIN_MATCH
                    back = word >> 4
                    src = len(out) - back
                    if src < 0:
                        zeros = min(nb, ((~src) & 0xFF) + 1)
                        out.extend(b"\x00" * zeros)
                        remaining -= zeros
                        nb -= zeros
                        for j in range(nb):
                            out.append(out[j])
                            remaining -= 1
                    else:
                        for j in range(nb):
                            out.append(out[src + j])
                            remaining -= 1
                else:
                    out.append(data[pos])
                    pos += 1
                    remaining -= 1
                header >>= 1
                if remaining <= 0:
                    break
    except IndexError:
        raise ValueError(f"Bloc LZSS tronque ou offset invalide (0x{offset:06X}).")
    return bytes(out[:size]), pos


def _best_matches(data):
    """Pour chaque position : (plus longue correspondance possible, recul correspondant).

    Une correspondance de longueur M avec un recul donne aussi toutes les longueurs de 3 a M
    avec ce meme recul, et toutes coutent 2 octets : seule la longueur maximale compte.
    """
    n = len(data)
    best = [(0, 0)] * n
    index = {}  # 3 octets -> positions precedentes (croissantes)
    for pos in range(n - MIN_MATCH + 1):
        key = data[pos:pos + 3]
        limit = min(MAX_MATCH, n - pos)
        best_len, best_back = 0, 0
        for cand in reversed(index.get(key, ())):
            back = pos - cand
            if back > MAX_BACK:
                break
            length = MIN_MATCH
            while length < limit and data[cand + length] == data[pos + length]:
                length += 1
            if length > best_len:
                best_len, best_back = length, back
                if length == limit:
                    break
        best[pos] = (best_len, best_back)
        index.setdefault(key, []).append(pos)
    return best


def compress(data, verify=True):
    """Compresse `data` et renvoie le bloc complet (U16 taille + flux), de taille MINIMALE.

    Programmation dynamique sur (position, nombre d'elements du groupe courant mod 8) :
    le cout exact en octets compte les octets d'en-tete (1 par groupe de 8 elements),
    1 octet par litteral et 2 octets par reference. Le resultat est donc le plus petit
    bloc possible pour ce format, avec un recul maximal de MAX_BACK.

    N'emet jamais de reference vers la zone virtuelle avant le debut (recul <= position),
    donc le flux se decode pareil quelle que soit la gestion de cette zone par le jeu.
    """
    data = bytes(data)
    n = len(data)
    if n > 0xFFFF:
        raise ValueError(f"Donnees trop grandes ({n} octets, maximum 65535).")

    best = _best_matches(data)
    INF = 1 << 60
    cost = [[INF] * 8 for _ in range(n + 1)]
    prev = [[None] * 8 for _ in range(n + 1)]
    cost[0][0] = 0

    for pos in range(n):
        best_len, best_back = best[pos]
        for ph in range(8):
            c = cost[pos][ph]
            if c >= INF:
                continue
            header = 1 if ph == 0 else 0   # un nouveau groupe commence : 1 octet d'en-tete
            nph = (ph + 1) % 8
            nc = c + header + 1            # litteral
            if nc < cost[pos + 1][nph]:
                cost[pos + 1][nph] = nc
                prev[pos + 1][nph] = (pos, ph, 1, 0)
            nc = c + header + 2            # reference (toutes longueurs 3..best_len)
            for length in range(MIN_MATCH, best_len + 1):
                if nc < cost[pos + length][nph]:
                    cost[pos + length][nph] = nc
                    prev[pos + length][nph] = (pos, ph, length, best_back)

    # reconstruction du meilleur chemin
    ph = min(range(8), key=lambda p: cost[n][p])
    pos = n
    items = []
    while pos > 0:
        p, pph, length, back = prev[pos][ph]
        items.append((length, back))
        pos, ph = p, pph
    items.reverse()

    out = bytearray([n & 0xFF, n >> 8])
    pos = 0
    for g in range(0, len(items), 8):
        header = 0
        chunk = bytearray()
        for bit, (length, back) in enumerate(items[g:g + 8]):
            if length == 1:
                header |= 1 << bit
                chunk.append(data[pos])
            else:
                word = (length - MIN_MATCH) | (back << 4)
                chunk.append(word & 0xFF)
                chunk.append(word >> 8)
            pos += length
        out.append(header)
        out.extend(chunk)

    block = bytes(out)
    if verify:
        check, _ = decompress(block, 0)
        if check != data:
            raise RuntimeError("Verification echouee : le bloc recompresse ne se decode pas a l'identique.")
    return block


def compress_original(data, verify=True):
    """Compresse comme le compresseur Lua (donc comme l'outil d'origine) : meme algorithme, meme flux.

    Gloutonne : a chaque position, RLE de zeros (positions < 0x1000, reference vers -1) ou
    plus longue correspondance (recul 1..4094, candidat le plus proche a longueur egale),
    la RLE gagnant a egalite. Les recherches sont acceleres par un index sur 3 octets mais
    donnent exactement les memes choix que les boucles du Lua.

    Attention : ce mode reproduit aussi les defauts du Lua (la RLE suppose que les donnees
    commencent par assez de zeros, et deborde du champ de recul a la position 0xFFF).
    Avec verify=True, une erreur est levee si le flux ne se relit pas a l'identique.
    """
    data = bytes(data)
    n = len(data)
    if n > 0xFFFF:
        raise ValueError(f"Donnees trop grandes ({n} octets, maximum 65535).")

    index = {}
    indexed = 0

    def search_lz(pos):
        nonlocal indexed
        while indexed < pos:
            if indexed + MIN_MATCH <= n:
                index.setdefault(data[indexed:indexed + 3], []).append(indexed)
            indexed += 1
        if pos + MIN_MATCH > n:
            return 0, 0
        limit = min(MAX_MATCH, n - pos)
        nb_save, pos_save = 0, 0
        for cand in reversed(index.get(data[pos:pos + 3], ())):
            if pos - cand > MAX_BACK:
                break
            nb = MIN_MATCH
            while nb < limit and data[cand + nb] == data[pos + nb]:
                nb += 1
            if nb > nb_save:
                nb_save, pos_save = nb, cand
                if nb == MAX_MATCH:
                    break
        return nb_save, pos_save

    def search_rle(pos):
        nb = 0
        if pos < 0x1000 and data[pos] == 0:
            while nb < MAX_MATCH and pos + nb < n and data[pos + nb] == 0:
                nb += 1
        return nb if nb >= MIN_MATCH else 0

    out = bytearray([n & 0xFF, n >> 8])
    pos = 0
    while pos < n:
        header = 0
        chunk = bytearray()
        for i in range(8):
            nb_rle = search_rle(pos)
            nb_lz, pos_lz = search_lz(pos)
            if nb_rle > 0 and nb_rle >= nb_lz:
                word = ((nb_rle - MIN_MATCH) + ((pos + 1) << 4)) & 0xFFFF
                chunk.append(word & 0xFF)
                chunk.append(word >> 8)
                pos += nb_rle
            elif nb_lz > 0:
                word = ((nb_lz - MIN_MATCH) + ((pos - pos_lz) << 4)) & 0xFFFF
                chunk.append(word & 0xFF)
                chunk.append(word >> 8)
                pos += nb_lz
            else:
                header |= 1 << i
                chunk.append(data[pos])
                pos += 1
            if pos >= n:
                break
        out.append(header)
        out.extend(chunk)

    block = bytes(out)
    if verify:
        check, _ = decompress(block, 0)
        if check != data:
            raise RuntimeError("Le flux 'original' ne se relit pas a l'identique (defaut connu du compresseur Lua) : "
                               "utilise compress() (mode optimal).")
    return block


# ---------------------------------------------------------------- ligne de commande

def _parse_offset(args):
    return int(args[0], 0) if args else FONT_OFFSET


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    flags = {a for a in sys.argv[1:] if a.startswith("--")}
    if len(args) < 2:
        print(__doc__)
        sys.exit(1)
    cmd = args[0]

    if cmd == "extract":
        rom = open(args[1], "rb").read()
        if len(args) == 3:
            offset, dest = FONT_OFFSET, args[2]
        else:
            offset, dest = int(args[2], 0), args[3]
        data, end = decompress(rom, offset)
        open(dest, "wb").write(data)
        print(f"Bloc 0x{offset:06X} -> 0x{end:06X} : {end - offset} octets compresses, "
              f"{len(data)} (0x{len(data):X}) octets decompresses -> {dest}")

    elif cmd == "pack":
        data = open(args[1], "rb").read()
        if "--original" in flags:
            block = compress_original(data)
            mode = "mode original (comme le Lua)"
        else:
            block = compress(data)
            mode = "mode optimal"
        open(args[2], "wb").write(block)
        print(f"{len(data)} octets -> bloc de {len(block)} octets, {mode} -> {args[2]}")

    elif cmd == "test":
        rom = open(args[1], "rb").read()
        offset = _parse_offset(args[2:3])
        data, end = decompress(rom, offset)
        original = rom[offset:end]
        print(f"Original            : {len(original)} octets compresses -> {len(data)} octets decompresses")

        lua_like = compress_original(data, verify=False)
        relu = decompress(lua_like, 0)[0] == data
        print(f"Mode original (Lua) : {len(lua_like)} octets, relecture {'OK' if relu else 'ECHEC'}")
        if lua_like == original:
            print("                      IDENTIQUE a l'original, octet pour octet.")
        else:
            diff = next((i for i in range(min(len(lua_like), len(original)))
                         if lua_like[i] != original[i]), min(len(lua_like), len(original)))
            print(f"                      DIFFERENT de l'original, premier ecart a l'octet {diff} du bloc "
                  f"(offset ROM 0x{offset + diff:06X}).")
            lo = max(0, diff - 8)
            print("                      original :", original[lo:diff + 8].hex(" "))
            print("                      mode orig:", lua_like[lo:diff + 8].hex(" "))

        optimal = compress(data)
        print(f"Mode optimal        : {len(optimal)} octets ({len(optimal) - len(original):+d} par rapport a l'original), relecture OK")
    elif cmd == "insert":
        # py lzss.py insert ROM police_editee.bin ROM_sortie.sfc [OFFSET] [--original]
        if len(args) < 4:
            print(__doc__)
            sys.exit(1)
        rom = bytearray(open(args[1], "rb").read())
        edited = open(args[2], "rb").read()
        dest = args[3]
        offset = _parse_offset(args[4:5])
        old_data, end = decompress(rom, offset)
        space = end - offset
        block = compress_original(edited) if "--original" in flags else compress(edited)
        print(f"Police editee   : {len(edited)} octets (originale : {len(old_data)})")
        if len(edited) != len(old_data):
            print("ATTENTION : la taille decompressee change. Si le jeu decompresse vers une zone de taille fixe,"
                  " cela peut ecraser autre chose (bug classique).")
        print(f"Bloc compresse  : {len(block)} octets (place disponible : {space})")
        if len(block) > space:
            print(f"REFUSE : {len(block) - space} octets de trop, le bloc ecraserait ce qui suit. "
                  "Il faut le deplacer (ROM etendue) ou reduire la police.")
            sys.exit(1)
        rom[offset:offset + len(block)] = block
        open(dest, "wb").write(rom)
        check, _ = decompress(rom, offset)
        print(f"Insere a 0x{offset:06X} dans {dest} ; relecture depuis la ROM : "
              f"{'OK' if check == edited else 'ECHEC'}")

    else:
        print(__doc__)
        sys.exit(1)


if __name__ == "__main__":
    main()
