#!/usr/bin/env python3
"""bloc2.py - Bloc de messages n°2 (combat, objets, PNJ de la carte, menus, narration).

Usage : py bloc2.py DBZ-RPG1-JAP.sfc table_jp.tbl script/dialogues2_jap.txt
        (extrait les 490 messages et verifie l'aller-retour ; ne modifie pas la ROM)

Necessite tbl.py, extract_dialogues.py et check.py dans le meme dossier. Utilise aussi par build.py.

Structure dans la ROM japonaise (voir resume v8.47) :
  - table d'entrees : 8 entrees de 3 octets (adresse 16 bits + banque) en 0x38F16 ($07:8F16),
    lues par UNE seule routine ($01:CF48..). L'entree 2 ($06:8000) est le bloc 1 des dialogues.
    Les entrees 0,1,3,4,5,6,7 visent des sous-tables IMBRIQUEES de la table du bloc 2.
  - table du bloc 2 : 576 pointeurs 16 bits (little endian) en 0x38F2E ($07:8F2E) ;
  - textes : 0x393AE a 0x3D79D (17392 octets), contigus, chacun termine par FF FF.
Format du script : identique au bloc 1 (@Mnnn 0xOFFSET ptr=a,b,c [suite] ... @@).
"""
import os
import struct
import sys

from check import scan
from extract_dialogues import ends_with_terminator, parse_script, untranslated
from tbl import TERM, Table

PTR2 = 0x38F2E            # table de pointeurs du bloc 2 (offset fichier)
N2 = 576                  # nombre de pointeurs
START2 = 0x393AE          # premier texte
END2 = 0x3D79D            # dernier octet du bloc (inclus)
BANK2_OLD = 0x07          # banque d'origine
BASE2_OLD = 0x8F2E        # adresse 16 bits d'origine du debut de la table
ENTRIES = 0x38F16         # table d'entrees (3 octets : adr16 + banque)
N_ENTRIES = 8
ENTRIES_OLD = bytes.fromhex("2E8F07 828F07 008006 269207 749307 869307 8A9307 8E9307".replace(" ", ""))
BLOC1_ENTRY = 2           # entree du bloc 1 : geree par build.py (octet de banque 0x38F1E)
ORIG_BYTES2 = END2 - PTR2 + 1


def read_messages(rom):
    raw = struct.unpack_from(f"<{N2}H", rom, PTR2)
    offs = [BANK2_OLD * 0x8000 + (p & 0x7FFF) for p in raw]
    bad = [i for i, o in enumerate(offs) if not START2 <= o <= END2]
    if bad:
        raise ValueError(f"Pointeurs hors du bloc 0x{START2:X}-0x{END2:X} : {bad[:10]}")
    uniques = sorted(set(offs))
    bounds = uniques + [END2 + 1]
    msgs = []
    for i, o in enumerate(uniques):
        data = rom[o:bounds[i + 1]]
        users = [k for k, x in enumerate(offs) if x == o]
        if ends_with_terminator(data):
            msgs.append((o, users, data[:-2], True))
        elif data.endswith(TERM):
            msgs.append((o, users, data, False))
        else:
            raise ValueError(f"Le message en 0x{o:05X} ne se termine ni par FF FF ni par FE FF FF.")
    return msgs


def write_script(path, msgs, tbl):
    folder = os.path.dirname(path)
    if folder:
        os.makedirs(folder, exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write("# Bloc 2 : combat, objets, PNJ de la carte, menus, narration. "
                "Les lignes @M... et @@ sont structurelles : ne pas les modifier.\n")
        f.write("# Chaque retour a la ligne du texte = un octet FF. [$XX] = octet brut.\n\n")
        for idx, (o, users, body, term) in enumerate(msgs):
            flag = "" if term else " suite"
            f.write(f"@M{idx:03d} 0x{o:05X} ptr={','.join(f'{u:03d}' for u in users)}{flag}\n")
            f.write(tbl.decode(body) + "\n@@\n\n")


def rebuild(msgs, tbl, jtbl=None, ref=None, base=0x8000):
    """Table de 576 pointeurs + textes. 'base' = adresse 16 bits (dans la banque) du debut de la table.

    base=0x8F2E reproduit exactement le bloc d'origine ; base=0x8000 : bloc place en debut de banque.
    """
    table = [None] * N2
    blocks, places = bytearray(), []
    addr = base + N2 * 2
    jap = untranslated(msgs, ref) if jtbl is not None else set()
    for idx, ptrs, text, term in msgs:
        data = (jtbl if idx in jap else tbl).encode(text) + (TERM if term else b"")
        if addr + len(data) > 0x10000:
            raise ValueError("Le bloc 2 dépasse la banque (adresse 16 bits).")
        for p in ptrs:
            if not 0 <= p < N2:
                raise ValueError(f"M{idx:03d} : pointeur {p} hors de 0-{N2 - 1}.")
            table[p] = addr
        places.append((idx, addr, len(data)))
        blocks += data
        addr += len(data)
    missing = [i for i, v in enumerate(table) if v is None]
    if missing:
        raise ValueError(f"Pointeurs sans message : {missing[:10]}")
    return struct.pack(f"<{N2}H", *table) + bytes(blocks), places


def new_entries(rom, bank, base=0x8000):
    """Nouvelle table d'entrees (24 octets) : sous-tables du bloc 2 deplacees en ${bank}:base+2*index.

    L'entree du bloc 1 (entree 2) est laissee telle quelle (build.py change son octet de banque).
    Verifie d'abord que la table d'entrees de la ROM est bien celle attendue.
    """
    cur = bytes(rom[ENTRIES:ENTRIES + 3 * N_ENTRIES])
    if cur != ENTRIES_OLD:
        raise ValueError(f"Table d'entrées en 0x{ENTRIES:X} = {cur.hex(' ').upper()}, "
                         f"{ENTRIES_OLD.hex(' ').upper()} attendu.")
    out = bytearray(cur)
    for e in range(N_ENTRIES):
        if e == BLOC1_ENTRY:
            continue
        adr = cur[3 * e] | (cur[3 * e + 1] << 8)
        idx, rest = divmod(adr - BASE2_OLD, 2)
        if cur[3 * e + 2] != BANK2_OLD or rest or not 0 <= idx < N2:
            raise ValueError(f"Entrée {e} ({cur[3 * e:3 * e + 3].hex(' ').upper()}) : pas une sous-table du bloc 2.")
        out[3 * e:3 * e + 2] = (base + 2 * idx).to_bytes(2, "little")
        out[3 * e + 2] = bank
    return bytes(out)


# Cadres du bloc 2 par sous-table (index de pointeurs) : (debut, fin, cases par ligne, lignes par page).
# Mesures sur le japonais (ligne la plus longue, page la plus haute) et en jeu (cartes : 16 cases, tilemap ;
# combat : 18 cases, colonnes 7-24 ; cartes : 17 cases, colonnes 12-28, le JAP n'en utilise que 16). Un locuteur (F4 xx) decale le texte d'une case.
# e4 = Shenron/Porunga (texte en retrait, jusqu'a 12 lignes) ; e7 = menus de fin (4 lignes).
# Messages découpés A LA MAIN (mise_en_page.py n'y touche pas) : sous-table 7 (pointeurs 560-567), affichés dans
# des boîtes de combat plus petites que CADRES2 (ex. M487 « Fuite ratée ! » ~18 cases, M488/M489 13 cases).
MANUELS = set(range(560, 568)) | set(range(33, 40)) | {1, 2, 4, 7, 8, 9, 11, 12, 14, 15, 16, 17, 18, 20, 22, 24, 25, 26, 27, 28, 47, 50, 92, 139, 138, 140, 143, 191, 274, 276}    # + descriptions de cartes recoupées par Hiei- le 8/12 (ptr 1-31, 33-39) ; + M027 (cartes Lunch/Goku, 1 seule page : en combat la 2e page s'écrivait par-dessus) ; + M134 « [Nom] atteint / le NV[Valeur] ! » ; + M133 « Vous obtenez / la carte / [Nom] ! » ; + M131 « [Nom] a vaincu / le dernier / ennemi ! » ; + M085 « Triple attaque / de [Nom] ! » ; + M182 « Le Ki de [Nom] / augmente ! / Attaque [Ennemi] » ; + M253 « Vegeta n'a pas / envie de / se battre ! » ; M255 « Vegeta attaque / le premier ! » ; M040 « [Nom] attaque / de nouveau / [Ennemi] ! » (ne pas couper « de nouveau ») ; + M043 « Vague d'énergie / de [Nom] ! » (boîte de duel, 8/12) ; + M132 « Vous gagnez / [Valeur] EXP ! » (8/12) ; + M015 « Polunga exaucera / trois de tes voeux ! » (11/12)

CADRES2 = [(0, 42, 17, 3), (42, 380, 18, 3), (380, 547, 25, 3), (547, 556, 11, 12),
           (556, 560, 16, 3), (560, 568, 23, 4), (568, 576, 17, 3)]


def cadre(ptrs):
    """(cases, lignes) du cadre d'un message du bloc 2, d'apres son plus petit pointeur."""
    p = min(ptrs)
    return next((c, l) for a, b, c, l in CADRES2 if a <= p < b)


def check_layout(msgs, tbl, larg, jap=()):
    """Mise en page en pixels (VWF) : memes regles que check.py, cadre selon la sous-table."""
    from check import largeur_px, split_pages
    err = []
    for idx, ptrs, text, term in msgs:
        if idx in jap:
            continue
        cases, maxi = cadre(ptrs)
        for n, (page, tagged) in enumerate(split_pages(tbl, text), 1):
            if page.strip("\n") == "":
                continue
            if tagged and page.startswith("0"):
                page = page[1:]                  # parametre du locuteur (octet 80), pas affiche
            lines = page.split("\n")
            if len(lines) > maxi:
                err.append(f"M{idx:03d} page {n} : {len(lines)} lignes (maximum {maxi} dans ce cadre).")
            limite = (cases - 1 - (1 if tagged else 0)) * 8
            for j, line in enumerate(lines, 1):
                try:
                    debut, fin = largeur_px(tbl, line, larg)
                except ValueError:
                    continue
                if debut >= limite or (j == len(lines) and fin >= limite):
                    err.append(f"M{idx:03d} page {n} ligne {j} : {fin} pixels, maximum {limite - 1} "
                               f"(cadre de {cases} cases) : {line[:40]!r}")
    return err


def check(msgs, tbl, ref=None, jtbl=None, max_bytes=0x8000 - 2 * N2):
    """Controles structure / octets / place. Renvoie (erreurs, infos). Mise en page : voir check_layout."""
    err, info = [], []
    ids = [m[0] for m in msgs]
    if ids != sorted(set(ids)):
        err.append("Structure : blocs @M en double ou dans le désordre.")
    from collections import Counter
    seen = Counter(p for m in msgs for p in m[1])
    bad = sorted(p for p in seen if not 0 <= p < N2)
    missing = [p for p in range(N2) if seen[p] == 0]
    multi = [p for p in range(N2) if seen[p] > 1]
    if bad:
        err.append(f"Structure : pointeurs hors de 0-{N2 - 1} : {bad[:10]}")
    if missing:
        err.append(f"Structure : {len(missing)} pointeur(s) sans message : {missing[:12]}")
    if multi:
        err.append(f"Structure : {len(multi)} pointeur(s) utilise(s) plusieurs fois : {multi[:12]}")
    for k, m in enumerate(msgs):
        if not m[3] and (k + 1 >= len(msgs) or msgs[k + 1][0] != m[0] + 1):
            err.append(f"M{m[0]:03d} : message 'suite' qui doit être directement suivi de M{m[0] + 1:03d}.")
    if ref is not None:
        refd = {m[0]: m for m in ref}
        if ids != [m[0] for m in ref]:
            err.append(f"Structure : indices différents du japonais ({len(msgs)} contre {len(ref)}).")
        for idx, ptrs, text, term in msgs:
            r = refd.get(idx)
            if r is None:
                continue
            if sorted(ptrs) != sorted(r[1]):
                err.append(f"M{idx:03d} : pointeurs {ptrs} différents du japonais {r[1]}.")
            if term != r[3]:
                err.append(f"M{idx:03d} : marque 'suite' différente du japonais.")
        done = sum(1 for m in msgs if m[0] in refd and m[2] != refd[m[0]][2])
        info.append(f"Bloc 2 : messages modifiés par rapport au japonais : {done} / {len(msgs)}")
    jap = untranslated(msgs, ref) if jtbl is not None else set()
    total = 0
    for idx, ptrs, text, term in msgs:
        tag = f"M{idx:03d}"
        if text.strip("\n") == "":
            err.append(f"{tag} : message vide.")
            continue
        try:
            body = (jtbl if idx in jap else tbl).encode(text)
        except ValueError as e:
            err.append(f"{tag} : {e}")
            continue
        total += len(body) + (2 if term else 0)
        first, probs = scan(body + TERM if term else body)
        if term and first is not None and first != len(body):
            err.append(f"{tag} : FF FF lu à l'octet {first} sur {len(body)} (ligne vide ou retour à la ligne final ?).")
        if not term and not body.endswith(b"\xfe\xff\xff"):
            err.append(f"{tag} : un message 'suite' doit finir par [Pause] puis un retour à la ligne.")
        for pos, msg in probs:
            err.append(f"{tag} : octet {pos} : {msg}")
    info.append(f"Bloc 2 : taille des textes {total} octets (japonais : {END2 - START2 + 1}, "
                f"{total - (END2 - START2 + 1):+d}) ; limite {max_bytes}.")
    if total > max_bytes:
        err.append(f"Place : textes du bloc 2 de {total} octets, limite {max_bytes} (+{total - max_bytes}).")
    return err, info


def main():
    if len(sys.argv) != 4:
        print(__doc__)
        sys.exit(1)
    rom = open(sys.argv[1], "rb").read()
    tbl = Table(sys.argv[2])
    out = sys.argv[3]
    for w in tbl.warnings:
        print("Table :", w)
    cur = bytes(rom[ENTRIES:ENTRIES + 3 * N_ENTRIES])
    print(f"Table d'entrées en 0x{ENTRIES:X} : " + ("conforme." if cur == ENTRIES_OLD else
                                                    f"DIFFÉRENTE : {cur.hex(' ').upper()}"))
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
    shared = sum(1 for m in msgs if len(m[1]) > 1)
    print(f"{len(msgs)} messages, {N2} pointeurs ({shared} messages à pointeur partagé). "
          f"Messages sans terminateur : {suites if suites else 'aucun'}")
    print(f"Messages qui ne font pas l'aller-retour : {bad if bad else 'aucun'}")
    write_script(out, msgs, tbl)
    print(f"Écrit : {out}")
    rebuilt, places = rebuild(parse_script(out), tbl, base=BASE2_OLD)
    original = rom[PTR2:END2 + 1]
    if rebuilt == original:
        print(f"ALLER-RETOUR OK : table + textes reconstruits identiques à la ROM ({len(original)} octets).")
        return
    d = next((i for i in range(min(len(rebuilt), len(original))) if rebuilt[i] != original[i]),
             min(len(rebuilt), len(original)))
    print(f"ALLER-RETOUR ÉCHEC : {len(rebuilt)} octets reconstruits pour {len(original)} attendus, "
          f"premier écart à l'offset 0x{PTR2 + d:05X}.")
    print("  attendu :", original[max(0, d - 6):d + 10].hex(" "))
    print("  obtenu  :", rebuilt[max(0, d - 6):d + 10].hex(" "))
    sys.exit(1)


if __name__ == "__main__":
    main()
