#!/usr/bin/env python3
"""analyse_bloc2.py ROM TBL --anchor 0x3922E [--out script/dialogues2_jap.txt]
                   [--start OFF --count N] [--window 0x4000]

Part d'une entree connue de la table de pointeurs (ancre), remonte/descend
tant que les entrees (u16 LE, banque de l'ancre) visent un DEBUT de message
(precede de FF FF). Puis verifie que les messages sont contigus (fin d'un
message = debut du suivant), repere trous/chevauchements, et ecrit un script
au meme format que le bloc 1: blocs "@Mnnn 0xOFFSET ptr=a,b,c" ... "@@".
Numerotation Mnnn = par adresse croissante; ptr = index dans la table.
--start/--count: forcer les bornes de la table si la detection auto coupe
trop tot (ex: 1er message non precede de FF FF).
Lecture seule: ne modifie jamais la ROM.
"""
import sys


def load_tbl(path):
    t = {}
    for line in open(path, encoding='utf-8', errors='replace'):
        line = line.rstrip('\r\n')
        if '=' not in line or line.startswith(';'):
            continue
        k, v = line.split('=', 1)
        if len(k) != 2:
            continue
        try:
            b = int(k, 16)
        except ValueError:
            continue
        if v in ('', '€'):
            continue
        t[b] = v
    return t


def decode(data, tbl):
    out = []
    for b in data:
        if b == 0xFF:
            out.append('\\n')
        elif b in tbl:
            out.append(tbl[b])
        else:
            out.append('[$%02X]' % b)
    return ''.join(out)


def main():
    a = sys.argv[1:]

    def opt(name, default=None):
        if name in a:
            i = a.index(name)
            v = a[i + 1]
            del a[i:i + 2]
            return v
        return default

    anchor = opt('--anchor')
    out = opt('--out')
    start = opt('--start')
    count = opt('--count')
    window = int(opt('--window', '0x4000'), 16)
    if len(a) < 2 or (anchor is None and start is None):
        print(__doc__)
        return
    data = open(a[0], 'rb').read()
    tbl = load_tbl(a[1])

    def u16(p):
        return data[p] | (data[p + 1] << 8)

    if start is not None:
        t0 = int(start, 16)
        n = int(count)
        bank = (int(anchor, 16) if anchor else t0) // 0x8000
    else:
        anc = int(anchor, 16)
        bank = anc // 0x8000
        anc_t = bank * 0x8000 + (u16(anc) & 0x7FFF)

        def valid(p):
            v = u16(p)
            if v < 0x8000:
                return False
            t = bank * 0x8000 + (v & 0x7FFF)
            if abs(t - anc_t) > window or t < 2 or t >= len(data):
                return False
            return data[t - 2:t] == b'\xff\xff'

        lo = anc
        while lo - 2 >= 0 and valid(lo - 2):
            lo -= 2
        hi = anc
        while hi + 4 <= len(data) and valid(hi + 2):
            hi += 2
        t0 = lo
        n = (hi - lo) // 2 + 1
        print(f"Table detectee: 0x{t0:X} .. 0x{hi + 1:X} (${bank:02X}:{(t0 & 0x7FFF) | 0x8000:04X}), {n} entrees")
        print("Entrees juste AVANT / APRES la table (pour juger si elle est coupee trop tot):")
        for k in (-3, -2, -1):
            p = t0 + 2 * k
            if p >= 0:
                v = u16(p)
                t = bank * 0x8000 + (v & 0x7FFF)
                print(f"  avant[{k}] 0x{p:X}: {v:04X} -> 0x{t:X} precede de {data[t - 2:t].hex(' ') if 2 <= t < len(data) else '?'}  debut {data[t:t + 6].hex(' ') if t < len(data) else '?'}")
        for k in (1, 2, 3):
            p = t0 + 2 * (n - 1 + k)
            v = u16(p)
            t = bank * 0x8000 + (v & 0x7FFF)
            print(f"  apres[+{k}] 0x{p:X}: {v:04X} -> 0x{t:X} precede de {data[t - 2:t].hex(' ') if 2 <= t < len(data) else '?'}  debut {data[t:t + 6].hex(' ') if t < len(data) else '?'}")

    ptrs = []
    for i in range(n):
        v = u16(t0 + 2 * i)
        ptrs.append(bank * 0x8000 + (v & 0x7FFF))
    targets = sorted(set(ptrs))
    print(f"{n} pointeurs, {len(targets)} messages distincts, {n - len(targets)} pointeurs partages")
    sorted_ok = ptrs == sorted(ptrs)
    print("Table croissante:", "oui" if sorted_ok else "non (ordre libre)")

    # fin de chaque message = 1er FF FF apres le debut
    msgs = []
    for t in targets:
        e = data.find(b'\xff\xff', t)
        if e == -1:
            e = len(data) - 2
        msgs.append((t, e + 2))
    print(f"Texte: 0x{msgs[0][0]:X} .. 0x{msgs[-1][1] - 1:X} = {msgs[-1][1] - msgs[0][0]} octets")
    gaps = 0
    for (t1, e1), (t2, e2) in zip(msgs, msgs[1:]):
        if e1 != t2:
            gaps += 1
            kind = 'TROU' if t2 > e1 else 'CHEVAUCHEMENT'
            if gaps <= 15:
                print(f"  {kind} entre 0x{e1:X} et 0x{t2:X} ({t2 - e1} o): {data[e1:t2][:16].hex(' ')}")
    print("Contigu:", "oui, aucun trou" if gaps == 0 else f"NON, {gaps} trou(s)/chevauchement(s)")
    # ce qu'il y a juste apres le dernier message
    print(f"Apres le dernier message (0x{msgs[-1][1]:X}): {data[msgs[-1][1]:msgs[-1][1] + 16].hex(' ')}")

    by_t = {}
    for i, t in enumerate(ptrs):
        by_t.setdefault(t, []).append(i)
    lines = []
    for m, (t, e) in enumerate(msgs):
        pl = ','.join('%03d' % i for i in by_t[t])
        txt = decode(data[t:e - 2], tbl)
        lines.append(f"@M{m:03d} 0x{t:X} ptr={pl}")
        lines.append(txt.replace('\\n', '\n'))
        lines.append("@@")
    if out:
        open(out, 'w', encoding='utf-8', newline='\n').write('\n'.join(lines) + '\n')
        print(f"Ecrit: {out} ({len(msgs)} messages)")
    print("--- 4 premiers messages ---")
    for m in range(min(4, len(msgs))):
        print(lines[3 * m], '|', lines[3 * m + 1].replace('\n', ' / '))
    print("--- 3 derniers messages ---")
    for m in range(max(0, len(msgs) - 3), len(msgs)):
        print(lines[3 * m], '|', lines[3 * m + 1].replace('\n', ' / '))


if __name__ == '__main__':
    main()
