#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""titre.py - Graphismes de l'ecran-titre : export en BMP editable et reinsertion.

Elements traites :
  jaune : 超サイヤ伝説 (BG1, 4bpp, palette BG 5). 101 tuiles compressees en PC 0x56400
          ($0A:E400) ; affichage = grille 20x5 tuiles (tuiles 0-99, ligne par ligne) => image
          160x40 ; la tuile 100 (vide) remplit le reste de l'ecran et n'est pas dans l'image.
          Pointeur : LDX #$E400 / LDA #$0A en 0x21ED (adresse 0x21EE-0x21EF, banque 0x21F1).
  roses : les boules roses en katakana (sprites 16x16, 4bpp, palette sprite 0).
          84 tuiles compressees en PC 0x674A ($00:E74A), avec les etincelles (tuiles 00-1F,
          non modifiees). Boule = tuiles t, t+1, t+16, t+17.
          JAP : 10 boules, t = 20 22 24 26 28 2A 2C 2E 40 42 => image 160x16.
          FR  : 12 boules (une de plus de chaque cote), t = 44, (les 10 d'origine), 46
                => image 192x16 ; le bloc passe a 88 tuiles (00-57). A l'extraction, les 2
                boules ajoutees sont des boules roses vides (sans inscription).
          Pointeur : LDX #$E74A / LDA #$00 en 0x225D (adresse 0x225E-0x225F, banque 0x2261).
          Placement (routine $00:ACCE, appelee a chaque image) : boucle sur une table de
          pointeurs en $00:FA13 (1 pointeur par boule vers "01 F8 tt 30 F8 80" = 1 sprite 16x16
          de tuile tt), centre x de depart $38 (+16 par boule), fin CPX #$0014 (10 boules).
          Pour 12 boules (image de 192 de large), le build : ecrit une nouvelle table de 12
          pointeurs + 2 descriptions en $00:FCF0 (PC 0x7CF0, zone vide), et patche
          0xACD9 LDY #$0038 -> #$0028, 0xACDC LDA $FA13,X -> $FCF0,X, 0xAD37 CPX #$0014 -> #$0018.
Compression : LZSS du jeu (lzss.py). Format des tuiles dans le bloc : 8 octets plan 0,
8 plan 1, 8 plan 2, 8 plan 3 (le jeu les reordonne avant l'envoi en VRAM).
Si un bloc recompresse ne tient pas a sa place d'origine, il est mis en ZONE_LIBRE
(0x1E0000 = $3C:8000) et le pointeur est modifie.

Fichiers (dossier blocs/) :
  titre_jaune_jap.bmp / titre_roses_jap.bmp : images d'origine (references)
  titre_jaune_jap.bin / titre_roses_jap.bin : blocs d'origine decompresses
  titre_jaune_fr.bmp  / titre_roses_fr.bmp  : versions a modifier (copies des _jap au depart)
  (ou titre_xxx_fr.bin : bloc decompresse modifie, utilise si le .bmp n'existe pas)
BMP : 8 bits avec la palette du jeu (16 couleurs). Couleur 0 = TRANSPARENT, montree en
magenta (255,0,255). Un BMP 24/32 bits est accepte : chaque couleur est remplacee par la
couleur la plus proche de la palette (le magenta redevient transparent).

Usage :
  py titre.py extraire DBZ-RPG1-JAP.sfc blocs      (ecrit les _jap et cree les _fr absents)
build.py appelle titre.appliquer() (etape 12).
"""
import os
import struct
import sys

from intro import decompresser
from lzss import compress

ZONE_LIBRE = 0x1E0000
MAGENTA = (255, 0, 255)


def _palette(rom, pc):
    pal = []
    for i in range(16):
        c = rom[pc + 2 * i] | rom[pc + 2 * i + 1] << 8
        pal.append(((c & 31) * 255 // 31, ((c >> 5) & 31) * 255 // 31, ((c >> 10) & 31) * 255 // 31))
    pal[0] = MAGENTA
    return pal


ELEMENTS = {
    'jaune': dict(place=0x56400, ptr=(0x21EE, 0x21F1), ldx=0x21ED, pal=0x2F45, largeur=160, hauteur=40,
                  nom="Super Saiya Densetsu (titre jaune)"),
    'roses': dict(place=0x674A, ptr=(0x225E, 0x2261), ldx=0x225D, pal=0x2F5F, largeur=160, hauteur=16,
                  nom="boules roses (katakana)"),
}
BOULES = [0x20, 0x22, 0x24, 0x26, 0x28, 0x2A, 0x2C, 0x2E, 0x40, 0x42]
BOULES12 = [0x44] + BOULES + [0x46]
TUILES12 = 0x58                      # le bloc des sprites passe a 88 tuiles (00-57)
# patch du code de placement pour 12 boules : (PC, octets d'origine, nouveaux octets)
PATCH12 = [(0x2CD9, bytes.fromhex('A03800'), bytes.fromhex('A02800')),    # LDY #$0038 -> #$0028
           (0x2CDC, bytes.fromhex('BD13FA'), bytes.fromhex('BDF0FC')),    # LDA $FA13,X -> $FCF0,X
           (0x2D37, bytes.fromhex('E01400'), bytes.fromhex('E01800'))]    # CPX #$0014 -> #$0018
TABLE12 = 0x7CF0                     # $00:FCF0, zone vide (FF) de la banque 0


def _table12():
    """12 pointeurs + les descriptions des 12 boules (1 sprite 16x16 chacune)."""
    defs = TABLE12 + 24
    out = bytearray()
    for i in range(12):
        out += (0x8000 | ((defs + 6 * i) & 0x7FFF)).to_bytes(2, 'little')
    for t in BOULES12:
        out += bytes([0x01, 0xF8, t, 0x30, 0xF8, 0x80])
    return bytes(out)


def _cases(nom, largeur=None):
    """Liste (n de tuile, x, y) des tuiles de l'image."""
    if nom == 'jaune':
        return [(n, (n % 20) * 8, (n // 20) * 8) for n in range(100)]
    out = []
    for b, t in enumerate(BOULES12 if largeur == 192 else BOULES):
        for dt, dx, dy in ((0, 0, 0), (1, 8, 0), (16, 0, 8), (17, 8, 8)):
            out.append((t + dt, b * 16 + dx, dy))
    return out


def _lire_ptr(rom, ptr):
    return (rom[ptr[1]] & 0x7F) * 0x8000 + ((rom[ptr[0]] | rom[ptr[0] + 1] << 8) & 0x7FFF)


def _ecrire_ptr(rom, ptr, pc):
    adr = 0x8000 | (pc & 0x7FFF)
    rom[ptr[0]], rom[ptr[0] + 1] = adr & 0xFF, adr >> 8
    rom[ptr[1]] = pc // 0x8000


# ---------------------------------------------------------------- tuiles <-> pixels
def bloc_vers_pixels(nom, bloc, largeur=None):
    e = ELEMENTS[nom]
    largeur = largeur or e['largeur']
    bloc = bloc + bytes(max(0, TUILES12 * 32 - len(bloc)))
    px = [[0] * largeur for _ in range(e['hauteur'])]
    for n, x0, y0 in _cases(nom, largeur):
        s = bloc[n * 32:n * 32 + 32]
        for y in range(8):
            for x in range(8):
                px[y0 + y][x0 + x] = sum(((s[8 * p + y] >> (7 - x)) & 1) << p for p in range(4))
    return px


def boule_vide(px):
    """Boule rose sans inscription : celle de 「ー」 (case 6 de l'image a 12 boules),
    dont les 2 lignes du trait (7 et 8) sont remplacees par la ligne 6 (contour + rose)."""
    b = [row[6 * 16:7 * 16] for row in px]
    b[7] = list(b[6])
    b[8] = list(b[6])
    return b


def pixels_vers_bloc(nom, px, bloc_jap):
    largeur = len(px[0])
    out = bytearray(bloc_jap)
    if nom == 'roses' and largeur == 192:
        out += bytes(max(0, TUILES12 * 32 - len(out)))
    for n, x0, y0 in _cases(nom, largeur):
        t = bytearray(32)
        for y in range(8):
            for x in range(8):
                c = px[y0 + y][x0 + x]
                for p in range(4):
                    if c >> p & 1:
                        t[8 * p + y] |= 0x80 >> x
        out[n * 32:n * 32 + 32] = t
    return bytes(out)


# ---------------------------------------------------------------- BMP (sans bibliotheque)
def ecrire_bmp(chemin, px, pal):
    h, w = len(px), len(px[0])
    ligne = (w + 3) & ~3
    taille_img = ligne * h
    entete = struct.pack('<2sIHHI', b'BM', 14 + 40 + 1024 + taille_img, 0, 0, 14 + 40 + 1024)
    info = struct.pack('<IiiHHIIiiII', 40, w, h, 1, 8, 0, taille_img, 2835, 2835, 256, 0)
    p = b''.join(bytes([b, g, r, 0]) for r, g, b in pal) + b'\0' * 4 * (256 - len(pal))
    data = b''.join(bytes(px[y]) + b'\0' * (ligne - w) for y in range(h - 1, -1, -1))
    open(chemin, 'wb').write(entete + info + p + data)


def lire_bmp(chemin, pal):
    """Renvoie (pixels en index de palette 0-15, avertissements)."""
    d = open(chemin, 'rb').read()
    if d[:2] != b'BM':
        raise ValueError('%s : pas un fichier BMP' % chemin)
    off = struct.unpack_from('<I', d, 10)[0]
    hsz, w, h, _, bpp, comp = struct.unpack_from('<IiiHHI', d, 14)
    if comp not in (0, 3):
        raise ValueError('%s : BMP compresse non gere (enregistrer sans compression)' % chemin)
    bas_en_haut = h > 0
    h = abs(h)
    avert = []
    if bpp == 8:
        ncol = struct.unpack_from('<I', d, 46)[0] or 256
        tab = d[14 + hsz:14 + hsz + 4 * ncol]
        couleurs = [(tab[4 * i + 2], tab[4 * i + 1], tab[4 * i]) for i in range(ncol)]
    elif bpp not in (24, 32):
        raise ValueError('%s : BMP %d bits non gere (8, 24 ou 32 bits)' % (chemin, bpp))
    ligne = ((w * bpp + 31) // 32) * 4
    cache, approx = {}, set()

    def index(rgb):
        if rgb not in cache:
            if rgb in pal:
                cache[rgb] = pal.index(rgb)
            else:
                cache[rgb] = min(range(16), key=lambda i: sum((a - b) ** 2 for a, b in zip(rgb, pal[i])))
                approx.add(rgb)
        return cache[rgb]

    px = []
    for y in range(h):
        ly = (h - 1 - y) if bas_en_haut else y
        base = off + ly * ligne
        row = []
        for x in range(w):
            if bpp == 8:
                i = d[base + x]
                # palette du fichier identique a celle du jeu : on garde l'index tel quel
                row.append(i if i < 16 and couleurs[i] == pal[i] else index(couleurs[i]))
            else:
                o = base + x * (bpp // 8)
                row.append(index((d[o + 2], d[o + 1], d[o])))
        px.append(row)
    if approx:
        avert.append('%s : %d couleur(s) hors palette remplacee(s) par la plus proche' % (chemin, len(approx)))
    return (w, h), px, avert


# ---------------------------------------------------------------- commandes
def extraire(rom, dossier):
    os.makedirs(dossier, exist_ok=True)
    for nom, e in ELEMENTS.items():
        bloc = decompresser(rom, _lire_ptr(rom, e['ptr']))[0]
        pal = _palette(rom, e['pal'])
        px = bloc_vers_pixels(nom, bloc)
        open(os.path.join(dossier, 'titre_%s_jap.bin' % nom), 'wb').write(bloc)
        ecrire_bmp(os.path.join(dossier, 'titre_%s_jap.bmp' % nom), px, pal)
        fr = os.path.join(dossier, 'titre_%s_fr.bmp' % nom)
        cree = not os.path.exists(fr)
        if cree:
            # FR : 12 boules pour les roses (une case vide de plus de chaque cote)
            if nom == 'roses':
                px = bloc_vers_pixels(nom, bloc, 192)
                vide = boule_vide(px)
                for case in (0, 11):
                    for y in range(16):
                        px[y][case * 16:case * 16 + 16] = vide[y]
            ecrire_bmp(fr, px, pal)
        print('%s : %dx%d, %d octets decompresses -> titre_%s_jap.bmp/.bin%s'
              % (e['nom'], e['largeur'], e['hauteur'], len(bloc), nom, ' + titre_%s_fr.bmp (a modifier)' % nom if cree else ''))


def appliquer(rom, dossier='blocs'):
    """Reinsere les elements modifies (blocs/titre_xxx_fr.bmp ou .bin) dans la ROM FR (2 Mo).
    Renvoie (messages, verif). Leve ValueError en cas d'erreur (rien n'est alors ecrit)."""
    ecritures, messages, fin = [], [], ZONE_LIBRE
    for nom, e in ELEMENTS.items():
        if rom[e['ldx']] != 0xA2 or rom[e['ptr'][1] - 1] != 0xA9:
            raise ValueError('ecran-titre %s : code inattendu en 0x%X' % (nom, e['ldx']))
        if _lire_ptr(rom, e['ptr']) != e['place']:
            raise ValueError('ecran-titre %s : pointeur deja modifie' % nom)
        jap, taille = decompresser(rom, e['place'])
        bmp = os.path.join(dossier, 'titre_%s_fr.bmp' % nom)
        binf = os.path.join(dossier, 'titre_%s_fr.bin' % nom)
        douze = False
        if os.path.exists(bmp):
            (w, h), px, avert = lire_bmp(bmp, _palette(rom, e['pal']))
            tailles = [(e['largeur'], e['hauteur'])] + ([(192, 16)] if nom == 'roses' else [])
            if (w, h) not in tailles:
                raise ValueError('%s : image %dx%d, attendu %s' % (bmp, w, h, ' ou '.join('%dx%d' % t for t in tailles)))
            douze = nom == 'roses' and w == 192
            bloc = pixels_vers_bloc(nom, px, jap)
            source = bmp + (' (12 boules)' if douze else '')
        elif os.path.exists(binf):
            bloc, avert, source = open(binf, 'rb').read(), [], binf
            douze = nom == 'roses' and len(bloc) == TUILES12 * 32
            if len(bloc) != len(jap) and not douze:
                raise ValueError('%s : %d octets, %d attendus' % (binf, len(bloc), len(jap)))
        else:
            messages.append('Ecran-titre %s : japonais d\'origine (pas de titre_%s_fr.bmp).' % (e['nom'], nom))
            continue
        messages += avert
        if douze:
            for pc, old, new in PATCH12:
                if bytes(rom[pc:pc + len(old)]) != old:
                    raise ValueError('ecran-titre : code inattendu en 0x%X (12 boules)' % pc)
            if any(b != 0xFF for b in rom[TABLE12:TABLE12 + len(_table12())]):
                raise ValueError('ecran-titre : la zone 0x%X (table des 12 boules) n\'est pas libre' % TABLE12)
        if bloc == jap:
            messages.append('Ecran-titre %s : %s identique au japonais, rien a changer.' % (e['nom'], source))
            continue
        comp = compress(bloc)
        if decompresser(comp, 0)[0] != bloc:
            raise ValueError('ecran-titre %s : relecture de la compression differente' % nom)
        if len(comp) <= taille:
            pc = e['place']
        else:
            pc = fin
            if any(b != 0xFF for b in rom[pc:pc + len(comp)]):
                raise ValueError('ecran-titre : la zone 0x%X n\'est pas libre' % pc)
            fin = (pc + len(comp) + 0xF) & ~0xF
        ecritures.append((e, pc, comp, bloc, douze))
        messages.append('Ecran-titre %s : %s, %d octets compresses en 0x%X (place d\'origine %d)'
                        % (e['nom'], source, len(comp), pc, taille))
    for e, pc, comp, _, douze in ecritures:
        rom[pc:pc + len(comp)] = comp
        _ecrire_ptr(rom, e['ptr'], pc)
        if douze:
            rom[TABLE12:TABLE12 + len(_table12())] = _table12()
            for p, _, new in PATCH12:
                rom[p:p + len(new)] = new
            messages.append('Ecran-titre : 12 boules (table en $00:FCF0, routine $00:ACCE patchee)')

    def verif(back):
        ok = all(decompresser(back, _lire_ptr(back, e['ptr']))[0] == bloc for e, _, _, bloc, _ in ecritures)
        for e, _, _, _, douze in ecritures:
            if douze:
                ok = ok and back[TABLE12:TABLE12 + len(_table12())] == _table12()
                ok = ok and all(back[p:p + len(n)] == n for p, _, n in PATCH12)
        return ok
    return messages, verif


def main():
    if len(sys.argv) != 4 or sys.argv[1] != 'extraire':
        sys.exit(__doc__)
    extraire(open(sys.argv[2], 'rb').read(), sys.argv[3])


if __name__ == '__main__':
    main()
