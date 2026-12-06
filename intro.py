#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""intro.py - Texte defilant de l'intro (apres l'ecran-titre, si on ne touche a rien).

Module utilise par build.py (etape 11 : script/intro_fr.txt insere automatiquement).
Adapte de la partie "intro" de dbz_fr.py (table_fr.tbl, font_decompresse_fr_v2.bin).

Usage seul (depuis le dossier du projet) :
  py intro.py extraire DBZ-RPG1-JAP.sfc script\\intro_jap.txt [--police-jap blocs\\police_intro_jap.bin]
  py intro.py police DBZ-RPG1-JAP.sfc blocs\\police_intro_fr.bin     (police FR de l'intro, a editer)
  py intro.py construire out\\DBZ-FR.sfc script\\intro_fr.txt test\\DBZ-FR-intro.sfc   (ROM de test)
        [--table table_fr.tbl] [--police font_decompresse_fr_v2.bin] [--marge 6] [--max 20]

Format de l'intro (ROM JAP) :
  - texte : 2 tilemaps 32x32 (BG1 puis BG2), compressees ensemble (LZSS du jeu)
    en PC 0x7130 ; 16 lignes de texte par tilemap, sur les rangees impaires
    (les rangees paires portent les dakuten) => 32 lignes au maximum.
    Pointeur : LDX #$F130 / LDA #$00 en 0x23C6 (adresse 0x23C7-0x23C8, banque 0x23CA).
  - police : 256 tuiles 2bpp compressees en PC 0x5F39, partagee avec l'ecran-titre.
    Pointeurs : 0x2289/0x228C et 0x301F/0x3022 (meme forme LDX/LDA).
    Tuiles NON modifiees (ecran-titre) : 00, 3F, 40, 41, 80-89, 8B, DA-FF.
  - si une partie recompressee ne tient pas a sa place d'origine (texte 0x3D4 o,
    police 0x811 o), elle est mise en 0x1D0000 ($3A:8000, zone vide de la ROM FR)
    et les pointeurs sont modifies.
Le fichier texte : une ligne = une ligne de l'intro ; par defaut marge 6 et 20 caracteres
max ('...' = 1 caractere) => 6 colonnes vides de chaque cote, comme le JAP ; les lignes commencant par ';' sont ignorees ; [XX] = tuile brute en hexa.
"""
import argparse
import sys
import unicodedata

PTR_TEXTE = [(0x23C7, 0x23CA)]
PTR_POLICE = [(0x2289, 0x228C), (0x301F, 0x3022)]
PLACE_TEXTE = (0x7130, 0x3D4)
PLACE_POLICE = (0x5F39, 0x811)
ZONE_LIBRE = 0x1D0000
MARGE = 6          # colonnes vides a gauche (comme le JAP)
CODE_EXCL = 0x4B   # tuile de l'intro pour "!" (ancien katakana, libre ; CC est protege depuis le 6/12)
MAX_CAR = 20       # caracteres max par ligne => ~6 colonnes vides de chaque cote
# 01, 34, 90-D9 ajoutes le 6/12 : GAME START / CONTINUE de l'ecran-titre (haut des lettres 90-9E et B1-B4,
# bas des lettres A0-AE et C1-C4, fond 01, 34) ; ecrases par erreur avant, menu illisible.
PROTEGEES = ({0x00, 0x01, 0x34, 0x3F, 0x40, 0x41, 0x8B} | set(range(0x80, 0x8A)) | set(range(0x90, 0x100)))

# Table japonaise de l'intro (pour l'extraction seulement)
KANA_H = "あいうえおかきくけこさしすせそたちつてとなにぬねのはひふへほまみむめもやゆよらりるれろわをん"
KANA_K = "アイウエオカキクケコサシスセソタチツテトナニヌネノハヒフヘホマミムメモヤユヨラリルレロワヲン"


def table_intro_jap():
    t = {0x00: ' '}
    for i, c in enumerate(KANA_H):
        t[0x04 + i] = c
    t.update({0x37: 'っ', 0x38: 'ゃ', 0x39: 'ゅ', 0x3A: 'ょ', 0x3E: '?', 0x3F: '!!',
              0x42: '・', 0x43: 'ー', 0x7B: '|', 0x7C: '。', 0x7D: '‥', 0x7E: '「', 0x7F: '」',
              0x8A: '-', 0x8B: '・', 0x8C: ',', 0x8D: '、', 0xFE: '©', 0xFF: '/'})
    for i, c in enumerate(KANA_K):
        t[0x44 + i] = c
    for i, c in enumerate("ァィゥェォッャュョ"):
        t[0x72 + i] = c
    for i in range(10):
        t[0x80 + i] = str(i)
    for i, c in enumerate("ABCDEF"):
        t[0xDA + i] = c
    for i, c in enumerate("GHIJKLMNOPQRSTUVWXYZ"):
        t[0xEA + i] = c
    return t


# ---------------------------------------------------------------- compression
def decompresser(rom, pos):
    taille = rom[pos] | rom[pos + 1] << 8
    p = pos + 2
    out = bytearray()
    while len(out) < taille:
        drapeaux = rom[p]; p += 1
        for _ in range(8):
            if drapeaux & 1:
                out.append(rom[p]); p += 1
            else:
                w = rom[p] | rom[p + 1] << 8; p += 2
                debut = len(out) - (w >> 4)
                for j in range((w & 0xF) + 3):
                    out.append(out[debut + j] if debut + j >= 0 else 0)
            drapeaux >>= 1
            if len(out) >= taille:
                break
    return bytes(out[:taille]), p - pos


def compresser(data):
    """LZ glouton (recul 1..4095, longueur 3..18), verifie par decompression."""
    out = bytearray([len(data) & 0xFF, len(data) >> 8])
    pos, n = 0, len(data)
    while pos < n:
        drapeaux, bloc = 0, bytearray()
        for i in range(8):
            meilleur, dist = 0, 0
            for d in range(1, min(pos, 0xFFF) + 1):
                k = 0
                while k < 18 and pos + k < n and data[pos - d + k] == data[pos + k]:
                    k += 1
                if k > meilleur:
                    meilleur, dist = k, d
                    if k == 18:
                        break
            if meilleur >= 3:
                w = (meilleur - 3) | (dist << 4)
                bloc += bytes([w & 0xFF, w >> 8]); pos += meilleur
            else:
                drapeaux |= 1 << i; bloc.append(data[pos]); pos += 1
            if pos >= n:
                break
        out.append(drapeaux)
        out += bloc
    out = bytes(out)
    if decompresser(out, 0)[0] != bytes(data):
        raise RuntimeError('compression : relecture différente')
    return out


# ---------------------------------------------------------------- pointeurs / tuiles
def lire_ptr(rom, ptr):
    return (rom[ptr[1]] & 0x7F) * 0x8000 + ((rom[ptr[0]] | rom[ptr[0] + 1] << 8) & 0x7FFF)


def ecrire_ptr(rom, ptr, pc):
    adr = 0x8000 | (pc & 0x7FFF)
    rom[ptr[0]], rom[ptr[0] + 1] = adr & 0xFF, adr >> 8
    rom[ptr[1]] = pc // 0x8000


def vers_mots(planaire):
    """Les tilemaps sont stockees comme de la 2bpp (8 octets bas puis 8 hauts)."""
    mots = []
    for k in range(0, len(planaire), 16):
        b = planaire[k:k + 16]
        mots += [b[i] | b[i + 8] << 8 for i in range(8)]
    return mots


def vers_planaire(mots):
    out = bytearray()
    for k in range(0, len(mots), 8):
        g = mots[k:k + 8]
        out += bytes(m & 0xFF for m in g) + bytes(m >> 8 for m in g)
    return bytes(out)


def lire_tbl(chemin):
    """table_fr.tbl -> {texte: code} pour les codes a 1 octet."""
    t = {}
    for ligne in open(chemin, encoding='utf-8-sig').read().splitlines():
        if '=' not in ligne:
            continue
        cle, val = ligne.split('=', 1)
        if len(cle) != 2 or not val or val.startswith('[') or '\\n' in val:
            continue
        try:
            code = int(cle, 16)
        except ValueError:
            continue
        t.setdefault(val, code)
    return t


def table_intro_fr(tbl):
    """Texte -> tuile de l'intro, sans les tuiles protegees (ecran-titre)."""
    t = {' ': 0x00}
    for i in range(10):
        t[str(i)] = 0x80 + i
    for txt, code in tbl.items():
        if code not in PROTEGEES and txt not in t and txt != ' ':
            t[txt] = code
    if '!' not in t:
        t['!'] = CODE_EXCL         # le ! des dialogues (CC) est dans la zone protegee de l'ecran-titre
    return t


# ---------------------------------------------------------------- commandes
def extraire(args):
    rom = open(args.rom, 'rb').read()
    table = table_intro_jap()
    mots = vers_mots(decompresser(rom, lire_ptr(rom, PTR_TEXTE[0]))[0])
    lignes = []
    for carte in range(2):
        for r in range(1, 32, 2):
            base = carte * 0x400
            s = ''
            for c in range(32):
                t = mots[base + r * 32 + c] & 0x3FF
                haut = mots[base + (r - 1) * 32 + c] & 0x3FF
                car = table.get(t, '[%02X]' % t)
                if haut in (0x40, 0x41) and len(car) == 1:
                    car = unicodedata.normalize('NFC', car + ('゙' if haut == 0x40 else '゚'))
                s += car
            lignes.append(s.rstrip())
    while lignes and not lignes[-1]:
        lignes.pop()
    marge = min((len(l) - len(l.lstrip(' ')) for l in lignes if l.strip()), default=0)
    open(args.sortie, 'w', encoding='utf-8', newline='\r\n').write(
        '\n'.join(l[marge:] for l in lignes) + '\n')
    print('%d lignes écrites dans %s (marge d\'origine %d)' % (len(lignes), args.sortie, marge))
    if args.police_jap:
        open(args.police_jap, 'wb').write(decompresser(rom, PLACE_POLICE[0])[0])
        print('police de l\'intro (JAP, décompressée) écrite dans %s' % args.police_jap)


def police_cmd(args):
    """Ecrit la police FR de l'intro decompressee (a editer, puis reprise par build.py)."""
    rom = open(args.rom, 'rb').read()
    jap = decompresser(rom, PLACE_POLICE[0])[0]
    pol = generer_police(jap, table_intro_fr(lire_tbl(args.table)), open(args.police, 'rb').read())
    open(args.sortie, 'wb').write(pol)
    print('police de l\'intro FR (%d octets, décompressée) écrite dans %s' % (len(pol), args.sortie))


def encoder_ligne(ligne, table, n):
    cles = sorted(table, key=len, reverse=True)
    codes, i = [], 0
    while i < len(ligne):
        if ligne[i] == '[' and i + 3 < len(ligne) and ligne[i + 3] == ']':
            codes.append(int(ligne[i + 1:i + 3], 16)); i += 4; continue
        for k in cles:
            if ligne.startswith(k, i):
                codes.append(table[k]); i += len(k); break
        else:
            raise ValueError('ligne %d : caractère absent de la table de l\'intro : %r' % (n, ligne[i]))
    return codes


def lire_lignes(chemin):
    lignes = [l.rstrip() for l in open(chemin, encoding='utf-8-sig').read().splitlines()
              if not l.startswith(';')]
    while lignes and not lignes[-1]:
        lignes.pop()
    return lignes


def verifier(lignes, table, marge=MARGE, maxi=MAX_CAR):
    """Renvoie (mots de tilemap, erreurs)."""
    erreurs = []
    if len(lignes) > 32:
        erreurs.append('%d lignes, 32 au maximum' % len(lignes))
    mots = [0] * 0x800
    limite = min(maxi, 32 - marge)
    for n, ligne in enumerate(lignes[:32]):
        try:
            codes = encoder_ligne(ligne, table, n + 1)
        except ValueError as e:
            erreurs.append(str(e)); continue
        if len(codes) > limite:
            erreurs.append('ligne %d trop longue (%d caractères, max %d) : %s' % (n + 1, len(codes), limite, ligne))
            continue
        base = (n // 16) * 0x400 + ((n % 16) * 2 + 1) * 32 + marge
        mots[base:base + len(codes)] = codes
    return mots, erreurs


def generer_police(jap, table, police):
    """Police de l'intro (256 tuiles 2bpp) : celle du JAP ou l'on copie les lettres de la
    police FR des dialogues (couleur 3, fond transparent), sauf tuiles de l'ecran-titre."""
    pol = bytearray(jap)
    for txt, code in table.items():
        if code in PROTEGEES or txt == ' ':
            continue
        # le code CC (!) est une icone dans la police : son dessin est en tuile 0x151
        src = 0x151 * 16 if txt == '!' else code * 16
        p0, p1 = police[src:src + 8], police[src + 8:src + 16]
        encre = bytes(b | (~a & 0xFF) for a, b in zip(p0, p1))
        pol[code * 16:code * 16 + 16] = encre + encre
    return bytes(pol)


def appliquer(rom, lignes, chemin_tbl, police, marge=MARGE, maxi=MAX_CAR, police_intro=None):
    """Insere l'intro dans la ROM FR (2 Mo, bytearray modifie sur place).
    police = police FR des dialogues (sert a generer la police de l'intro si police_intro est None) ;
    police_intro = police de l'intro decompressee (4096 o, ex. blocs/police_intro_fr.bin) a inserer telle quelle.
    Renvoie (messages, verif) ; verif(rom_relue) -> True si la relecture est bonne.
    Leve ValueError en cas d'erreur (rien n'est alors ecrit)."""
    if len(rom) != 0x200000:
        raise ValueError('ROM de 2 Mo attendue')
    for ptr, place in ((PTR_TEXTE[0], PLACE_TEXTE[0]), (PTR_POLICE[0], PLACE_POLICE[0]),
                       (PTR_POLICE[1], PLACE_POLICE[0])):
        if lire_ptr(rom, ptr) != place:
            raise ValueError('pointeur 0x%X inattendu (intro déjà modifiée ?)' % ptr[0])
    table = table_intro_fr(lire_tbl(chemin_tbl))
    mots, erreurs = verifier(lignes, table, marge, maxi)
    if erreurs:
        raise ValueError('\n'.join(erreurs))

    jap = decompresser(rom, PLACE_POLICE[0])[0]
    avert = []
    if police_intro is None:
        pol = generer_police(jap, table, police)
        source = 'générée depuis la police FR'
    else:
        pol = bytes(police_intro)
        source = 'fichier'
        if len(pol) != len(jap):
            raise ValueError('police de l\'intro de %d octets, %d attendus' % (len(pol), len(jap)))
        touchees = [c for c in sorted(PROTEGEES) if pol[c * 16:c * 16 + 16] != jap[c * 16:c * 16 + 16]]
        if touchees:
            avert.append('Attention : tuiles de l\'écran-titre modifiées dans la police de l\'intro : '
                         + ' '.join('%02X' % c for c in touchees))

    ecritures, messages, fin = [], [], ZONE_LIBRE
    for data, (pc0, place), ptrs, nom in ((vers_planaire(mots), PLACE_TEXTE, PTR_TEXTE, 'texte'),
                                          (bytes(pol), PLACE_POLICE, PTR_POLICE, 'police')):
        comp = compresser(data)
        if len(comp) <= place:
            pc = pc0
        else:
            pc = fin
            if any(b != 0xFF for b in rom[pc:pc + len(comp)]):
                raise ValueError('la zone 0x%X n\'est pas libre' % pc)
            fin = (pc + len(comp) + 0xF) & ~0xF
        ecritures.append((pc, comp, ptrs, data))
        messages.append('%s %d octets en 0x%X (place d\'origine %d)' % (nom, len(comp), pc, place))
    for pc, comp, ptrs, _ in ecritures:
        rom[pc:pc + len(comp)] = comp
        for p in ptrs:
            ecrire_ptr(rom, p, pc)

    def verif(back):
        return all(decompresser(back, lire_ptr(back, p))[0] == data
                   for _, _, ptrs, data in ecritures for p in ptrs)
    return ['Intro : %d lignes (marge %d, %d caractères max) ; police %s ; ' % (
        len(lignes), marge, min(maxi, 32 - marge), source) + ' ; '.join(messages)] + avert, verif


def checksum(rom):
    s = (sum(rom) - sum(rom[0x7FDC:0x7FE0]) + 0x1FE) & 0xFFFF
    rom[0x7FDC:0x7FE0] = bytes([~s & 0xFF, (~s >> 8) & 0xFF, s & 0xFF, s >> 8])


def construire(args):
    """ROM de test seule (le build normal passe par build.py)."""
    rom = bytearray(open(args.rom, 'rb').read())
    try:
        pi = open(args.police_intro, 'rb').read() if args.police_intro else None
        msgs, verif = appliquer(rom, lire_lignes(args.texte), args.table,
                                open(args.police, 'rb').read(), args.marge, args.max, pi)
    except ValueError as e:
        sys.exit('ERREUR intro :\n' + str(e))
    checksum(rom)
    open(args.sortie, 'wb').write(rom)
    print('\n'.join(msgs))
    print('ROM écrite : %s (relecture %s)' % (args.sortie, 'OK' if verif(open(args.sortie, 'rb').read()) else 'ÉCHEC'))


def main():
    p = argparse.ArgumentParser(description="Intro de DBZ Super Saiya Densetsu (essai)")
    s = p.add_subparsers(dest='cmd', required=True)
    e = s.add_parser('extraire'); e.add_argument('rom'); e.add_argument('sortie')
    e.add_argument('--police-jap', help='écrit aussi la police JAP de l\'intro décompressée')
    q = s.add_parser('police', help='police FR de l\'intro décompressée (à éditer)')
    q.add_argument('rom'); q.add_argument('sortie')
    q.add_argument('--table', default='table_fr.tbl'); q.add_argument('--police', default='font_decompresse_fr_v2.bin')
    c = s.add_parser('construire'); c.add_argument('rom'); c.add_argument('texte'); c.add_argument('sortie')
    c.add_argument('--table', default='table_fr.tbl')
    c.add_argument('--police', default='font_decompresse_fr_v2.bin')
    c.add_argument('--police-intro', help='police de l\'intro décompressée à insérer telle quelle')
    c.add_argument('--marge', type=int, default=MARGE, help='colonnes vides à gauche')
    c.add_argument('--max', type=int, default=MAX_CAR, help='caractères max par ligne')
    a = p.parse_args()
    {'extraire': extraire, 'construire': construire, 'police': police_cmd}[a.cmd](a)


if __name__ == '__main__':
    main()
